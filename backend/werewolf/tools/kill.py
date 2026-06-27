"""Kill tool实现"""

from .base import Tool, ToolResult
from werewolf.game.roles import Permission
from typing import Any


def kill_handler(args: dict[str, Any], game_state: dict[str, Any]) -> ToolResult:
    target_id = args.get("target_id")
    if target_id is None:
        return ToolResult(success=False, error="target_id required")
    alive = game_state.get("alive_roles", set())
    if target_id not in alive:
        return ToolResult(success=False, error=f"Role {target_id} is not alive")
    game_state["pending_kill"] = target_id
    return ToolResult(success=True, data={"killed": target_id})


def create_kill_tool() -> Tool:
    return Tool(
        name="kill",
        description="在狼人夜杀死一名角色",
        parameters={"target_id": {"type": "integer", "description": "要杀死的目标角色编号", "required": True}},
        required_permissions={Permission.NIGHT_KILL},
        handler=kill_handler
    )
