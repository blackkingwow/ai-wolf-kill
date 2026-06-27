"""Tool基类和数据结构"""

from dataclasses import dataclass, field
from typing import Any
from werewolf.game.roles import Permission


@dataclass
class ToolResult:
    success: bool
    data: dict[str, Any] = field(default_factory=dict)
    error: str = ""


@dataclass
class Tool:
    name: str
    description: str
    parameters: dict[str, dict[str, Any]]
    required_permissions: set[Permission] = field(default_factory=set)
    handler: Any = None

    def to_claude_schema(self) -> dict[str, Any]:
        properties = {}
        required = []
        for param_name, param_def in self.parameters.items():
            properties[param_name] = {
                "type": param_def.get("type", "string"),
                "description": param_def.get("description", "")
            }
            if param_def.get("required", False):
                required.append(param_name)
        schema = {
            "name": self.name,
            "description": self.description,
            "input_schema": {"type": "object", "properties": properties}
        }
        if required:
            schema["input_schema"]["required"] = required
        return schema
