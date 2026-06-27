"""记忆服务主类"""

from enum import Enum, auto
from dataclasses import dataclass
from typing import Any
from .store import MemoryStore


class MemoryType(Enum):
    PRIVATE = auto()
    PUBLIC = auto()


@dataclass
class MemoryService:
    """记忆服务 - 统一管理私人和公共记忆"""

    role_count: int
    store: MemoryStore = None

    def __post_init__(self):
        if self.store is None:
            self.store = MemoryStore()
        for i in range(1, self.role_count + 1):
            self.store.create_private(f"role_{i}")

    def record(self, memory_type: MemoryType, role_id: str | None = None, event: str = "", **kwargs: Any) -> None:
        record = {"event": event, **kwargs}
        if memory_type == MemoryType.PRIVATE:
            if role_id is None:
                raise ValueError("role_id required for private memory")
            self.store.write_private(role_id, record)
        else:
            self.store.write_public(record)

    def get_context(self, role_id: str) -> dict[str, list[dict[str, Any]]]:
        if not self.store.has_private(role_id):
            raise KeyError(f"Role {role_id} not found")
        return {
            "private": self.store.read_private(role_id),
            "public": self.store.read_public()
        }

    def record_role_assigned(self, role_id: str, role_type: str) -> None:
        self.record(MemoryType.PRIVATE, role_id=role_id, event="role_assigned", role_type=role_type)

    def record_wolf_suggestion(self, wolf_id: str, target_id: int, reason: str) -> None:
        self.record(MemoryType.PRIVATE, role_id=wolf_id, event="wolf_suggestion", target=target_id, reason=reason)

    def record_check_result(self, seer_id: str, target_id: int, result: str) -> None:
        self.record(MemoryType.PRIVATE, role_id=seer_id, event="check_result", target=target_id, result=result)

    def record_death(self, victim_id: int, round_number: int) -> None:
        self.record(MemoryType.PUBLIC, event="death", victim=victim_id, round=round_number)

    def record_safe_night(self, round_number: int) -> None:
        self.record(MemoryType.PUBLIC, event="safe_night", round=round_number)

    def record_speech(self, speaker_id: int, content: str) -> None:
        self.record(MemoryType.PUBLIC, event="speech", speaker=speaker_id, content=content)

    def record_vote(self, voter_id: int, target_id: int | None, is_player: bool) -> None:
        weight = 1.5 if is_player else 1.0
        self.record(MemoryType.PUBLIC, event="vote", voter=voter_id, target=target_id, weight=weight)

    def record_execution(self, executed_id: int, role_type: str) -> None:
        self.record(MemoryType.PUBLIC, event="execution", executed=executed_id, role_type=role_type)
