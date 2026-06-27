"""Agent主类"""

from dataclasses import dataclass, field
from typing import Any
from werewolf.game.roles import Role, RoleType
from werewolf.agents.prompt_builder import PromptBuilder
from werewolf.tools.registry import ToolRegistry
from werewolf.tools.kill import create_kill_tool
from werewolf.tools.check import create_check_tool
from werewolf.tools.vote import create_vote_tool
from werewolf.tools.suggest import create_suggest_tool


@dataclass
class Agent:
    """AI Agent"""

    role: Role
    api_key: str
    wolf_partner_id: int | None = None  # 狼人同伴编号
    _prompt_builder: PromptBuilder = field(default=None, repr=False)
    _tool_registry: ToolRegistry = field(default=None, repr=False)
    _conversation_history: list[dict] = field(default=None, repr=False)

    def __post_init__(self):
        if self._prompt_builder is None:
            self._prompt_builder = PromptBuilder()
        if self._tool_registry is None:
            self._tool_registry = ToolRegistry()
            self._tool_registry.register("kill", create_kill_tool())
            self._tool_registry.register("check", create_check_tool())
            self._tool_registry.register("vote", create_vote_tool())
            self._tool_registry.register("suggest", create_suggest_tool())
        if self._conversation_history is None:
            self._conversation_history = []

    @property
    def role_id(self) -> str:
        return f"role_{self.role.role_id}"

    @property
    def role_type(self) -> RoleType:
        return self.role.role_type

    @property
    def is_alive(self) -> bool:
        return self.role.is_alive

    def get_system_prompt(self) -> str:
        return self._prompt_builder.build_system_prompt(
            role_id=self.role_id,
            role_number=self.role.role_id,
            role_type=self.role.role_type,
            partner_id=self.wolf_partner_id
        )

    def get_tools_for_phase(self, phase: str) -> list[dict[str, Any]]:
        return self._tool_registry.get_claude_tools_for_phase(self.role.role_type, phase)

    def build_message(self, phase: str, round_number: int, context: dict) -> str:
        return self._prompt_builder.build_user_message(phase=phase, round_number=round_number, context=context)

    def add_to_history(self, role: str, content: str) -> None:
        self._conversation_history.append({"role": role, "content": content})

    def get_history(self) -> list[dict]:
        return self._conversation_history.copy()

    def die(self) -> None:
        self.role.die()
