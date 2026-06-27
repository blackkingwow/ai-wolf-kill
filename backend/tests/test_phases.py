import pytest
from unittest.mock import MagicMock, patch
from werewolf.gm.phases import PhaseContext, WolfNightHandler, SeerNightHandler, DiscussionHandler, VoteHandler
from werewolf.gm.state_machine import GameState, Phase
from werewolf.memory.service import MemoryService
from werewolf.game.roles import Role, RoleType
from werewolf.agents.agent import Agent
from werewolf.agents.player_adapter import PlayerAdapter


def make_context(player_role_type=RoleType.VILLAGER, player_id=3):
    """创建测试用上下文"""
    state = GameState(player_count=6)
    state.role_assignments = {
        1: "WEREWOLF", 2: "WEREWOLF", 3: player_role_type.name,
        4: "VILLAGER", 5: "VILLAGER", 6: "VILLAGER"
    }
    memory = MemoryService(role_count=6)

    role = Role(role_id=player_id, role_type=player_role_type, is_player=True)
    player = PlayerAdapter(role=role)

    agents = {}
    for rid in [1, 2, 4, 5, 6]:
        if rid == player_id:
            continue
        rt = RoleType.__members__.get(state.role_assignments[rid], RoleType.VILLAGER)
        r = Role(role_id=rid, role_type=rt, is_player=False)
        agents[f"role_{rid}"] = Agent(role=r, api_key="test")

    return PhaseContext(
        state=state, memory=memory, agents=agents,
        player=player, claude_client=None,
        player_action_callback=None
    )


class TestWolfNightHandler:
    def test_no_wolves_returns_none(self):
        ctx = make_context()
        ctx.state.mark_dead(1)
        ctx.state.mark_dead(2)
        handler = WolfNightHandler()
        result = handler.handle(ctx)
        assert result is None

    def test_ai_wolves_with_callback(self):
        ctx = make_context(player_role_type=RoleType.VILLAGER)
        handler = WolfNightHandler()
        # 无Claude client，返回None
        result = handler.handle(ctx)
        assert result is None


class TestSeerNightHandler:
    def test_no_seer_returns_none(self):
        ctx = make_context()
        # 杀死预言家(3号如果是预言家)
        handler = SeerNightHandler()
        result = handler.handle(ctx)
        # 3号是平民时，没有预言家存活（因为AI预言家在其他id）
        # 实际看role_assignments
        # 这里role_assignments没有SEER，所以返回None
        assert result is None

    def test_with_seer_no_client(self):
        ctx = make_context(player_role_type=RoleType.SEER)
        ctx.state.role_assignments[3] = "SEER"
        handler = SeerNightHandler()
        result = handler.handle(ctx)
        # 无claude client且无callback，返回None
        assert result is None


class TestDiscussionHandler:
    def test_no_client_no_callback(self):
        ctx = make_context()
        handler = DiscussionHandler()
        speeches = handler.handle(ctx)
        # 无client无callback，应该返回空
        assert speeches == []


class TestVoteHandler:
    def test_no_client_no_callback(self):
        ctx = make_context()
        handler = VoteHandler()
        result = handler.handle(ctx)
        assert result["executed"] is None
        # AI agents get None votes (no client), player has no callback so not recorded
        assert all(v is None for v in result["votes"].values())
        assert len(result["votes"]) == 5  # 5 AI agents alive
