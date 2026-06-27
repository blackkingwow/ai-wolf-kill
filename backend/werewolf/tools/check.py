"""Check tool实现"""

from .base import Tool, ToolResult
from werewolf.game.roles import Permission
from typing import Any


def check_handler(args: dict[str, Any], game_state: dict[str, Any]) -> ToolResult:
    target_id = args.get("target_id")
    if target_id is None:
        return ToolResult(success=False, error="target_id required")
    assignments = game_state.get("role_assignments", {})
    if target_id not in assignments:
        return ToolResult(success=False, error=f"Role {target_id} not found")
    result = assignments[target_id]
    return ToolResult(success=True, data={"target": target_id, "result": result})


def create_check_tool() -> Tool:
    return Tool(
        name="check",
        description="在预言家夜查验一名角色的真实职业",
        parameters={"target_id": {"type": "integer", "description": "要查验的角色编号", "required": True}},
        required_permissions={Permission.NIGHT_CHECK},
        handler=check_handler
    )
