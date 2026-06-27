import pytest
from werewolf.tools.base import Tool, ToolResult
from werewolf.tools.registry import ToolRegistry
from werewolf.game.roles import RoleType, Permission
from werewolf.tools.kill import create_kill_tool
from werewolf.tools.check import create_check_tool
from werewolf.tools.vote import create_vote_tool
from werewolf.tools.suggest import create_suggest_tool


class TestTool:
    def test_tool_definition(self):
        tool = Tool(name="kill", description="Kill a target", parameters={"target_id": {"type": "integer"}})
        assert tool.name == "kill"
        schema = tool.to_claude_schema()
        assert schema["name"] == "kill"

    def test_tool_result_success(self):
        result = ToolResult(success=True, data={"killed": 3})
        assert result.success
        assert result.data["killed"] == 3

    def test_tool_result_failure(self):
        result = ToolResult(success=False, error="Invalid target")
        assert not result.success
        assert result.error == "Invalid target"


class TestToolRegistry:
    def test_register_tool(self):
        registry = ToolRegistry()
        tool = Tool(name="kill", description="Kill", parameters={"target_id": {"type": "integer"}})
        registry.register("kill", tool)
        assert registry.has("kill")

    def test_get_tools_for_phase(self):
        registry = ToolRegistry()
        kill_tool = Tool(name="kill", description="Kill", parameters={"target_id": {"type": "integer"}}, required_permissions={Permission.NIGHT_KILL})
        registry.register("kill", kill_tool)
        tools = registry.get_tools_for_phase(role_type=RoleType.WEREWOLF, phase="night_wolf")
        assert len(tools) == 1
        assert tools[0].name == "kill"
        tools = registry.get_tools_for_phase(role_type=RoleType.VILLAGER, phase="night_wolf")
        assert len(tools) == 0

    def test_get_vote_tool_for_all_roles(self):
        registry = ToolRegistry()
        vote_tool = Tool(name="vote", description="Vote", parameters={"target_id": {"type": "integer"}}, required_permissions={Permission.VOTE})
        registry.register("vote", vote_tool)
        for role_type in RoleType:
            tools = registry.get_tools_for_phase(role_type=role_type, phase="vote")
            assert len(tools) == 1


class TestKillTool:
    def test_create_kill_tool(self):
        tool = create_kill_tool()
        assert tool.name == "kill"
        assert "target_id" in tool.parameters

    def test_kill_handler(self):
        tool = create_kill_tool()
        game_state = {"alive_roles": {1, 2, 3, 4, 5, 6}, "pending_kill": None}
        result = tool.handler({"target_id": 3}, game_state)
        assert result.success
        assert game_state["pending_kill"] == 3


class TestCheckTool:
    def test_create_check_tool(self):
        tool = create_check_tool()
        assert tool.name == "check"

    def test_check_handler(self):
        tool = create_check_tool()
        game_state = {"role_assignments": {1: "WEREWOLF", 2: "VILLAGER", 3: "SEER"}}
        result = tool.handler({"target_id": 1}, game_state)
        assert result.success
        assert result.data["result"] == "WEREWOLF"


class TestVoteTool:
    def test_create_vote_tool(self):
        tool = create_vote_tool()
        assert tool.name == "vote"

    def test_vote_handler_with_target(self):
        tool = create_vote_tool()
        game_state = {"votes": {}}
        result = tool.handler({"target_id": 2}, game_state, voter_id=1)
        assert result.success
        assert game_state["votes"][1] == 2

    def test_vote_handler_abstain(self):
        tool = create_vote_tool()
        game_state = {"votes": {}}
        result = tool.handler({"target_id": None}, game_state, voter_id=1)
        assert result.success
        assert game_state["votes"][1] is None


class TestSuggestTool:
    def test_create_suggest_tool(self):
        tool = create_suggest_tool()
        assert tool.name == "suggest"

    def test_suggest_handler(self):
        tool = create_suggest_tool()
        game_state = {"suggestions": []}
        result = tool.handler({"target_id": 2, "reason": "发言可疑"}, game_state, wolf_id="role_1")
        assert result.success
        assert len(game_state["suggestions"]) == 1
