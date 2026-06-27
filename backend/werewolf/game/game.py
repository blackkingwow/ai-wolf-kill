"""游戏主类"""

import random
from dataclasses import dataclass, field
from typing import Any, Callable
from werewolf.game.roles import Role, RoleType
from werewolf.memory.service import MemoryService, MemoryType
from werewolf.agents.agent import Agent
from werewolf.agents.player_adapter import PlayerAdapter
from werewolf.gm.state_machine import GameState, Phase
from werewolf.gm.phases import PhaseContext, WolfNightHandler, SeerNightHandler, DiscussionHandler, VoteHandler
from werewolf.api.client import ClaudeClient


@dataclass
class Game:
    player_count: int = 6
    state: GameState = None
    memory: MemoryService = None
    agents: dict[str, Agent] = field(default_factory=dict)
    player: PlayerAdapter = None
    role_assignments: dict[int, RoleType] = field(default_factory=dict)
    claude_client: ClaudeClient = None
    player_action_callback: Callable | None = None
    _game_log: list[dict] = field(default_factory=list)

    def __post_init__(self):
        self.state = GameState(player_count=self.player_count)
        self.memory = MemoryService(role_count=self.player_count)

    def initialize(self, player_role_id: int, player_role_type: RoleType, api_key: str) -> dict[str, Any]:
        roles = self._distribute_roles(player_role_id, player_role_type)

        # 找出所有狼人的编号（用于设置狼人同伴）
        wolf_ids = [rid for rid, rt in roles.items() if rt == RoleType.WEREWOLF]

        for role_id, role_type in roles.items():
            is_player = (role_id == player_role_id)
            role = Role(role_id=role_id, role_type=role_type, is_player=is_player)
            self.state.role_assignments[role_id] = role_type.name
            if is_player:
                self.player = PlayerAdapter(role=role)
            else:
                # 如果是狼人，设置同伴编号
                wolf_partner = None
                if role_type == RoleType.WEREWOLF:
                    # 找另一个狼人（排除自己）
                    for wid in wolf_ids:
                        if wid != role_id:
                            wolf_partner = wid
                            break
                agent = Agent(role=role, api_key=api_key, wolf_partner_id=wolf_partner)
                self.agents[f"role_{role_id}"] = agent
            self.memory.record_role_assigned(f"role_{role_id}", role_type.name)
        self.memory.record(MemoryType.PUBLIC, event="game_start", message="游戏开始")

        # 创建Claude客户端
        self.claude_client = ClaudeClient(api_key=api_key)

        return {"role_assignments": {k: v.name for k, v in roles.items()}, "player_role": player_role_type.name}

    def _distribute_roles(self, player_role_id: int, player_role_type: RoleType) -> dict[int, RoleType]:
        role_pool = [
            RoleType.WEREWOLF, RoleType.WEREWOLF,
            RoleType.SEER,
            RoleType.VILLAGER, RoleType.VILLAGER, RoleType.VILLAGER
        ]
        role_pool.remove(player_role_type)
        random.shuffle(role_pool)
        assignments = {player_role_id: player_role_type}
        remaining_ids = [i for i in range(1, 7) if i != player_role_id]
        for role_id, role_type in zip(remaining_ids, role_pool):
            assignments[role_id] = role_type
        self.role_assignments = assignments
        return assignments

    def get_player_role_number(self) -> int:
        if self.player:
            return self.player.role.role_id
        return None

    def is_player(self, role_id: int) -> bool:
        return self.player and self.player.role.role_id == role_id

    def check_player_alive(self) -> bool:
        if self.player:
            return self.player.is_alive
        return False

    # === 新增：游戏主循环 ===

    def run(self) -> dict[str, Any]:
        """运行游戏主循环，返回游戏结果"""
        ctx = PhaseContext(
            state=self.state,
            memory=self.memory,
            agents=self.agents,
            player=self.player,
            claude_client=self.claude_client,
            player_action_callback=self.player_action_callback
        )

        wolf_handler = WolfNightHandler()
        seer_handler = SeerNightHandler()
        discussion_handler = DiscussionHandler()
        vote_handler = VoteHandler()

        # 初始化阶段
        self.state.advance_phase()  # -> NIGHT_WOLF

        while True:
            phase = self.state.current_phase
            self._log_event("phase_start", {"phase": phase.name, "round": self.state.round_number})

            if phase == Phase.NIGHT_WOLF:
                kill_target = wolf_handler.handle(ctx)
                if kill_target:
                    self.state.pending_kill = kill_target
                    self._log_event("wolf_kill", {"target": kill_target})

            elif phase == Phase.NIGHT_WOLF_RESOLVE:
                self._resolve_wolf_kill(ctx)
                # 检查玩家是否被杀
                if self.player and not self.player.is_alive:
                    self._log_event("game_over", {"reason": "player_killed", "winner": "wolf"})
                    return {"winner": "wolf", "reason": "你在夜晚被狼人杀害", "log": self._game_log}

            elif phase == Phase.NIGHT_SEER:
                check_result = seer_handler.handle(ctx)
                if check_result:
                    self._log_event("seer_check", check_result)

            elif phase == Phase.DAWN:
                self._announce_dawn(ctx)

            elif phase == Phase.DISCUSSION:
                speeches = discussion_handler.handle(ctx)
                self._log_event("discussion", {"speeches": speeches})

            elif phase == Phase.VOTE:
                vote_result = vote_handler.handle(ctx)
                self._log_event("vote", vote_result)

            elif phase == Phase.VOTE_RESOLVE:
                executed = self._resolve_vote(ctx)
                if executed:
                    # 检查玩家是否被处决
                    if self.player and self.player.role.role_id == executed:
                        self._log_event("game_over", {"reason": "player_executed", "winner": "good"})
                        return {"winner": "good", "reason": "你被投票处决", "log": self._game_log}

            # 检查游戏结束
            game_over = self.state.check_game_over()
            if game_over["is_over"]:
                self.state.set_phase(Phase.GAME_OVER)
                self._log_event("game_over", game_over)

                # 判断玩家胜负
                player_is_wolf = self.player and self.player.role_type == RoleType.WEREWOLF
                if game_over["winner"] == "good":
                    player_wins = not player_is_wolf
                else:
                    player_wins = player_is_wolf

                return {
                    "winner": game_over["winner"],
                    "player_wins": player_wins,
                    "reason": game_over["reason"],
                    "log": self._game_log
                }

            # 推进到下一阶段
            self.state.advance_phase()

    def _resolve_wolf_kill(self, ctx: PhaseContext) -> None:
        """处理狼人击杀结果"""
        target = self.state.pending_kill
        if target and self.state.is_alive(target):
            self.state.mark_dead(target)
            self.memory.record_death(target, self.state.round_number)

            # 更新agent/player状态
            if self.player and self.player.role.role_id == target:
                self.player.die()
            agent = self.agents.get(f"role_{target}")
            if agent:
                agent.die()

            self._log_event("death", {"victim": target, "round": self.state.round_number})
        else:
            self.memory.record_safe_night(self.state.round_number)
            self._log_event("safe_night", {"round": self.state.round_number})

        self.state.pending_kill = None

    def _announce_dawn(self, ctx: PhaseContext) -> None:
        """天亮公告 - 已在resolve中写入公共记忆"""
        pass

    def _resolve_vote(self, ctx: PhaseContext) -> int | None:
        """处理投票结果，处决最高票"""
        vote_counts = self.state.calculate_votes(
            is_player=lambda rid: self.player and self.player.role.role_id == rid
        )

        if not vote_counts:
            return None

        executed = max(vote_counts, key=vote_counts.get)

        if executed and self.state.is_alive(executed):
            self.state.mark_dead(executed)
            role_type = self.state.role_assignments.get(executed, "UNKNOWN")
            self.memory.record_execution(executed, role_type)

            if self.player and self.player.role.role_id == executed:
                self.player.die()
            agent = self.agents.get(f"role_{executed}")
            if agent:
                agent.die()

            self._log_event("execution", {"executed": executed, "role_type": role_type})

        return executed

    def _log_event(self, event_type: str, data: dict) -> None:
        """记录游戏日志"""
        self._game_log.append({"type": event_type, **data})

    def get_game_log(self) -> list[dict]:
        """获取游戏日志"""
        return self._game_log.copy()
