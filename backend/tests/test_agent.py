import pytest
from werewolf.agents.agent import Agent
from werewolf.agents.player_adapter import PlayerAdapter
from werewolf.game.roles import Role, RoleType


class TestAgent:
    def test_create_agent(self):
        role = Role(role_id=1, role_type=RoleType.WEREWOLF, is_player=False)
        agent = Agent(role=role, api_key="test-key")
        assert agent.role_id == "role_1"
        assert agent.role_type == RoleType.WEREWOLF

    def test_agent_builds_prompt(self):
        role = Role(role_id=2, role_type=RoleType.SEER, is_player=False)
        agent = Agent(role=role, api_key="test-key")
        system_prompt = agent.get_system_prompt()
        assert "预言家" in system_prompt

    def test_agent_get_tools_for_phase(self):
        role = Role(role_id=1, role_type=RoleType.WEREWOLF, is_player=False)
        agent = Agent(role=role, api_key="test-key")
        tools = agent.get_tools_for_phase("night_wolf")
        tool_names = [t["name"] for t in tools]
        assert "kill" in tool_names

    def test_villager_no_night_tools(self):
        role = Role(role_id=4, role_type=RoleType.VILLAGER, is_player=False)
        agent = Agent(role=role, api_key="test-key")
        tools = agent.get_tools_for_phase("night_wolf")
        assert len(tools) == 0

    def test_all_roles_can_vote(self):
        role = Role(role_id=4, role_type=RoleType.VILLAGER, is_player=False)
        agent = Agent(role=role, api_key="test-key")
        tools = agent.get_tools_for_phase("vote")
        tool_names = [t["name"] for t in tools]
        assert "vote" in tool_names


class TestPlayerAdapter:
    def test_player_adapter_creation(self):
        role = Role(role_id=3, role_type=RoleType.SEER, is_player=True)
        adapter = PlayerAdapter(role=role)
        assert adapter.is_player is True

    def test_player_gets_same_tools(self):
        role = Role(role_id=3, role_type=RoleType.SEER, is_player=True)
        adapter = PlayerAdapter(role=role)
        tools = adapter.get_tools_for_phase("night_seer")
        tool_names = [t["name"] for t in tools]
        assert "check" in tool_names
