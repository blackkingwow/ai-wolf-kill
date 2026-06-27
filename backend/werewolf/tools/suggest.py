"""Suggest tool实现"""

from .base import Tool, ToolResult
from werewolf.game.roles import Permission
from typing import Any


def suggest_handler(args: dict[str, Any], game_state: dict[str, Any], wolf_id: str = None) -> ToolResult:
    target_id = args.get("target_id")
    reason = args.get("reason", "")
    suggestions = game_state.get("suggestions", [])
    suggestions.append({"wolf_id": wolf_id, "target": target_id, "reason": reason})
    game_state["suggestions"] = suggestions
    return ToolResult(success=True, data={"wolf_id": wolf_id, "target": target_id, "reason": reason})


def create_suggest_tool() -> Tool:
    return Tool(
        name="suggest",
        description="向主刀狼人建议击杀目标及理由",
        parameters={
            "target_id": {"type": "integer", "description": "建议击杀的目标角色编号", "required": True},
            "reason": {"type": "string", "description": "建议理由", "required": True}
        },
        required_permissions={Permission.SUGGEST_KILL},
        handler=suggest_handler
    )
