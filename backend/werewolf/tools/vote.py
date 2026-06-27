"""Vote tool实现"""

from .base import Tool, ToolResult
from werewolf.game.roles import Permission
from typing import Any


def vote_handler(args: dict[str, Any], game_state: dict[str, Any], voter_id: int = None) -> ToolResult:
    target_id = args.get("target_id")
    votes = game_state.get("votes", {})
    votes[voter_id] = target_id
    game_state["votes"] = votes
    return ToolResult(success=True, data={"voter": voter_id, "target": target_id})


def create_vote_tool() -> Tool:
    return Tool(
        name="vote",
        description="投票给一名角色，或弃权(不投任何人)",
        parameters={"target_id": {"type": "integer", "description": "要投票的角色编号，设为null表示弃权", "required": True}},
        required_permissions={Permission.VOTE},
        handler=vote_handler
    )
