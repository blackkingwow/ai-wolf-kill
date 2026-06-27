"""各阶段处理器"""

import random
from dataclasses import dataclass
from typing import Any
from werewolf.gm.state_machine import GameState, Phase
from werewolf.memory.service import MemoryService, MemoryType
from werewolf.agents.agent import Agent
from werewolf.agents.player_adapter import PlayerAdapter
from werewolf.api.client import ClaudeClient


@dataclass
class PhaseContext:
    """阶段上下文"""
    state: GameState
    memory: MemoryService
    agents: dict[str, Agent]
    player: PlayerAdapter | None
    claude_client: ClaudeClient | None
    player_action_callback: Any = None  # 用于获取玩家输入的回调


class WolfNightHandler:
    """狼人夜处理器"""

    def handle(self, ctx: PhaseContext) -> int | None:
        """处理狼人夜，返回被杀目标"""
        alive_wolves = ctx.state.get_alive_werewolves()
        if not alive_wolves:
            return None

        player_is_wolf = ctx.player and ctx.player.role_type.name == "WEREWOLF" and ctx.player.is_alive

        if player_is_wolf:
            # 玩家是狼人：收集AI建议，玩家拍板
            return self._player_is_wolf(ctx, alive_wolves)
        else:
            # 双AI狼：随机主刀
            return self._ai_wolves_only(ctx, alive_wolves)

    def _player_is_wolf(self, ctx: PhaseContext, alive_wolves: list[int]) -> int | None:
        """玩家是狼人时的处理"""
        player_id = ctx.player.role.role_id

        # 收集AI狼人的suggest
        suggestions = []
        for wolf_id in alive_wolves:
            if wolf_id == player_id:
                continue
            agent = ctx.agents.get(f"role_{wolf_id}")
            if agent and agent.is_alive:
                suggestion = self._get_ai_suggestion(ctx, agent)
                if suggestion:
                    suggestions.append(suggestion)
                    # 写入所有狼人的私人记忆
                    for w in alive_wolves:
                        ctx.memory.record_wolf_suggestion(
                            f"role_{w}", suggestion["target"], suggestion["reason"]
                        )

        # 等待玩家决定（通过回调）
        if ctx.player_action_callback:
            target = ctx.player_action_callback("wolf_night", {"suggestions": suggestions})
            return target
        return None

    def _ai_wolves_only(self, ctx: PhaseContext, alive_wolves: list[int]) -> int | None:
        """双AI狼时的处理"""
        # 随机选主刀
        main_killer = random.choice(alive_wolves)

        for wolf_id in alive_wolves:
            agent = ctx.agents.get(f"role_{wolf_id}")
            if not agent or not agent.is_alive:
                continue

            if wolf_id == main_killer:
                # 主刀调用kill
                target = self._get_ai_kill_target(ctx, agent)
                if target:
                    ctx.state.pending_kill = target
                    ctx.memory.record(
                        MemoryType.PRIVATE,
                        role_id=f"role_{wolf_id}",
                        event="wolf_kill_decision",
                        target=target
                    )
                    # 记录到所有狼人私人记忆
                    for w in alive_wolves:
                        if w != wolf_id:
                            ctx.memory.record(
                                MemoryType.PRIVATE,
                                role_id=f"role_{w}",
                                event="wolf_kill_decision",
                                target=target,
                                killer=wolf_id
                            )
                    return target
        return None

    def _get_ai_suggestion(self, ctx: PhaseContext, agent: Agent) -> dict | None:
        """获取AI狼人的建议"""
        if not ctx.claude_client:
            return None

        context = ctx.memory.get_context(agent.role_id)
        system_prompt = agent.get_system_prompt()
        user_message = agent.build_message("night_wolf", ctx.state.round_number, context)

        tools = [{"name": "suggest", "description": "建议击杀目标", "input_schema": {
            "type": "object",
            "properties": {
                "target_id": {"type": "integer", "description": "目标角色编号"},
                "reason": {"type": "string", "description": "理由"}
            },
            "required": ["target_id", "reason"]
        }}]

        def handler(name, input_data):
            return {"success": True, "target": input_data.get("target_id"), "reason": input_data.get("reason", "")}

        result = ctx.claude_client.chat_with_tool_loop(
            system_prompt=system_prompt,
            messages=[{"role": "user", "content": user_message}],
            tools=tools,
            tool_handler=handler
        )

        if result["tool_results"]:
            return result["tool_results"][0]["result"]
        return None

    def _get_ai_kill_target(self, ctx: PhaseContext, agent: Agent) -> int | None:
        """获取AI主刀狼人的击杀目标"""
        if not ctx.claude_client:
            return None

        context = ctx.memory.get_context(agent.role_id)
        system_prompt = agent.get_system_prompt()
        user_message = agent.build_message("night_wolf", ctx.state.round_number, context)

        tools = [{"name": "kill", "description": "击杀一名角色", "input_schema": {
            "type": "object",
            "properties": {
                "target_id": {"type": "integer", "description": "目标角色编号"}
            },
            "required": ["target_id"]
        }}]

        def handler(name, input_data):
            target = input_data.get("target_id")
            if target and ctx.state.is_alive(target):
                return {"success": True, "target": target}
            return {"success": False, "error": "Invalid target"}

        result = ctx.claude_client.chat_with_tool_loop(
            system_prompt=system_prompt,
            messages=[{"role": "user", "content": user_message}],
            tools=tools,
            tool_handler=handler
        )

        if result["tool_results"]:
            r = result["tool_results"][0]["result"]
            if r.get("success"):
                return r.get("target")
        return None


class SeerNightHandler:
    """预言家夜处理器"""

    def handle(self, ctx: PhaseContext) -> dict | None:
        """处理预言家夜，返回查验结果 {target, result}"""
        # 找存活的预言家
        seer_id = None
        for rid in ctx.state.alive_role_ids:
            if ctx.state.role_assignments.get(rid) == "SEER":
                seer_id = rid
                break

        if seer_id is None:
            return None

        player_is_seer = ctx.player and ctx.player.role.role_id == seer_id

        if player_is_seer:
            # 玩家是预言家：等待玩家选择
            if ctx.player_action_callback:
                target = ctx.player_action_callback("seer_night", {})
                if target and ctx.state.is_alive(target):
                    result = ctx.state.role_assignments.get(target, "UNKNOWN")
                    ctx.memory.record_check_result(f"role_{seer_id}", target, result)
                    return {"target": target, "result": result}
            return None
        else:
            # AI预言家
            agent = ctx.agents.get(f"role_{seer_id}")
            if not agent or not agent.is_alive:
                return None
            return self._ai_seer_check(ctx, agent)

    def _ai_seer_check(self, ctx: PhaseContext, agent: Agent) -> dict | None:
        """AI预言家查验"""
        if not ctx.claude_client:
            return None

        context = ctx.memory.get_context(agent.role_id)
        system_prompt = agent.get_system_prompt()
        user_message = agent.build_message("night_seer", ctx.state.round_number, context)

        tools = [{"name": "check", "description": "查验一名角色", "input_schema": {
            "type": "object",
            "properties": {
                "target_id": {"type": "integer", "description": "目标角色编号"}
            },
            "required": ["target_id"]
        }}]

        def handler(name, input_data):
            target = input_data.get("target_id")
            if target and ctx.state.is_alive(target) and target != agent.role.role_id:
                result = ctx.state.role_assignments.get(target, "UNKNOWN")
                return {"success": True, "target": target, "result": result}
            return {"success": False, "error": "Invalid target"}

        result = ctx.claude_client.chat_with_tool_loop(
            system_prompt=system_prompt,
            messages=[{"role": "user", "content": user_message}],
            tools=tools,
            tool_handler=handler
        )

        if result["tool_results"]:
            r = result["tool_results"][0]["result"]
            if r.get("success"):
                ctx.memory.record_check_result(agent.role_id, r["target"], r["result"])
                return {"target": r["target"], "result": r["result"]}
        return None


class DiscussionHandler:
    """讨论阶段处理器"""

    def handle(self, ctx: PhaseContext) -> list[dict]:
        """处理讨论阶段，按编号顺序收集发言"""
        speeches = []

        print(f"[Discussion] Alive roles: {sorted(ctx.state.alive_role_ids)}")
        print(f"[Discussion] Agents available: {list(ctx.agents.keys())}")

        for role_id in sorted(ctx.state.alive_role_ids):
            player_is_this = ctx.player and ctx.player.role.role_id == role_id
            role_type = ctx.state.role_assignments.get(role_id, "UNKNOWN")

            if player_is_this:
                print(f"[Discussion] Role {role_id} ({role_type}): PLAYER turn")
                if ctx.player_action_callback:
                    content = ctx.player_action_callback("discussion", {"role_id": role_id})
                    if content:
                        ctx.memory.record_speech(role_id, content)
                        speeches.append({"speaker": role_id, "content": content})
            else:
                agent = ctx.agents.get(f"role_{role_id}")
                print(f"[Discussion] Role {role_id} ({role_type}): agent={'found' if agent else 'MISSING'}, alive={agent.is_alive if agent else 'N/A'}")
                if agent and agent.is_alive:
                    speech = self._ai_speech(ctx, agent)
                    print(f"[Discussion] Role {role_id} ({role_type}): speech={speech is not None}, len={len(speech) if speech else 0}")
                    if speech:
                        ctx.memory.record_speech(role_id, speech)
                        speeches.append({"speaker": role_id, "content": speech})

        return speeches

    def _ai_speech(self, ctx: PhaseContext, agent: Agent) -> str | None:
        """获取AI发言，失败时重试一次"""
        if not ctx.claude_client:
            return None

        context = ctx.memory.get_context(agent.role_id)
        system_prompt = agent.get_system_prompt()
        user_message = agent.build_message("discussion", ctx.state.round_number, context)

        import re

        for attempt in range(2):
            try:
                response = ctx.claude_client.chat(
                    system_prompt=system_prompt,
                    messages=[{"role": "user", "content": user_message}],
                    max_tokens=300
                )
                content = response["content"]
            except Exception as e:
                print(f"[Discussion] Role {agent.role.role_id} API error attempt {attempt+1}: {e}")
                continue

            if not content:
                print(f"[Discussion] Role {agent.role.role_id} empty response, attempt {attempt+1}")
                continue

            content = re.sub(r'^\d+号(玩家)?(发言)?[：:]\s*', '', content)
            content = re.sub(r'^我是\d+号[，,]\s*', '', content)
            content = content.strip()

            if content:
                return content[:200]

        # 两次都失败了，给兜底发言
        fallbacks = [
            "我觉得大家说的都有道理，我再看看",
            "目前还看不出来，先听听后面的发言",
            "这轮先弃权，下轮再看吧",
        ]
        return fallbacks[agent.role.role_id % len(fallbacks)]


class VoteHandler:
    """投票阶段处理器"""

    def handle(self, ctx: PhaseContext) -> dict:
        """处理投票阶段，返回投票结果"""
        votes = {}

        for role_id in sorted(ctx.state.alive_role_ids):
            player_is_this = ctx.player and ctx.player.role.role_id == role_id

            if player_is_this:
                if ctx.player_action_callback:
                    target = ctx.player_action_callback("vote", {"role_id": role_id})
                    votes[role_id] = target
                    ctx.memory.record_vote(role_id, target, is_player=True)
            else:
                agent = ctx.agents.get(f"role_{role_id}")
                if agent and agent.is_alive:
                    target = self._ai_vote(ctx, agent)
                    votes[role_id] = target
                    ctx.memory.record_vote(role_id, target, is_player=False)

        # 计算结果
        ctx.state.votes = votes
        vote_counts = ctx.state.calculate_votes(
            is_player=lambda rid: ctx.player and ctx.player.role.role_id == rid
        )

        # 找最高票
        executed = None
        max_votes = 0
        for target, count in vote_counts.items():
            if count > max_votes:
                max_votes = count
                executed = target

        return {"votes": votes, "counts": vote_counts, "executed": executed}

    def _ai_vote(self, ctx: PhaseContext, agent: Agent) -> int | None:
        """AI投票"""
        if not ctx.claude_client:
            return None

        context = ctx.memory.get_context(agent.role_id)
        system_prompt = agent.get_system_prompt()
        user_message = agent.build_message("vote", ctx.state.round_number, context)

        tools = [{"name": "vote", "description": "投票", "input_schema": {
            "type": "object",
            "properties": {
                "target_id": {"type": "integer", "description": "目标角色编号，null表示弃权"}
            },
            "required": ["target_id"]
        }}]

        def handler(name, input_data):
            target = input_data.get("target_id")
            if target is None:
                return {"success": True, "target": None}
            if ctx.state.is_alive(target) and target != agent.role.role_id:
                return {"success": True, "target": target}
            return {"success": False, "error": "Invalid target"}

        result = ctx.claude_client.chat_with_tool_loop(
            system_prompt=system_prompt,
            messages=[{"role": "user", "content": user_message}],
            tools=tools,
            tool_handler=handler
        )

        if result["tool_results"]:
            r = result["tool_results"][0]["result"]
            if r.get("success"):
                return r.get("target")
        return None
