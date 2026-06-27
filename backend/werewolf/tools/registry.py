"""Tool注册中心"""

from dataclasses import dataclass, field
from typing import Any
from .base import Tool
from werewolf.game.roles import RoleType, Permission, ROLE_PERMISSIONS


@dataclass
class ToolRegistry:
    _tools: dict[str, Tool] = field(default_factory=dict)

    def register(self, name: str, tool: Tool) -> None:
        self._tools[name] = tool

    def has(self, name: str) -> bool:
        return name in self._tools

    def get(self, name: str) -> Tool:
        if name not in self._tools:
            raise KeyError(f"Tool '{name}' not registered")
        return self._tools[name]

    def get_tools_for_phase(self, role_type: RoleType, phase: str) -> list[Tool]:
        permissions = ROLE_PERMISSIONS.get(role_type, set())
        available = []
        for tool in self._tools.values():
            if tool.required_permissions.issubset(permissions):
                if self._matches_phase(tool.name, phase):
                    available.append(tool)
        return available

    def _matches_phase(self, tool_name: str, phase: str) -> bool:
        phase_tool_mapping = {
            "night_wolf": ["kill", "suggest"],
            "night_seer": ["check"],
            "vote": ["vote"],
        }
        allowed_tools = phase_tool_mapping.get(phase, [])
        return tool_name in allowed_tools

    def get_claude_tools_for_phase(self, role_type: RoleType, phase: str) -> list[dict[str, Any]]:
        tools = self.get_tools_for_phase(role_type, phase)
        return [tool.to_claude_schema() for tool in tools]
