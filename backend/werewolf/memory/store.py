"""记忆存储实现"""

from dataclasses import dataclass, field
from typing import Any
import copy


@dataclass
class MemoryStore:
    """内存记忆存储"""

    _private: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    _public: list[dict[str, Any]] = field(default_factory=list)

    def create_private(self, role_id: str) -> None:
        if role_id not in self._private:
            self._private[role_id] = []

    def has_private(self, role_id: str) -> bool:
        return role_id in self._private

    def write_private(self, role_id: str, record: dict[str, Any]) -> None:
        if role_id not in self._private:
            raise KeyError(f"Private memory for {role_id} not found")
        self._private[role_id].append(copy.deepcopy(record))

    def read_private(self, role_id: str) -> list[dict[str, Any]]:
        if role_id not in self._private:
            raise KeyError(f"Private memory for {role_id} not found")
        return copy.deepcopy(self._private[role_id])

    def write_public(self, record: dict[str, Any]) -> None:
        self._public.append(copy.deepcopy(record))

    def read_public(self) -> list[dict[str, Any]]:
        return copy.deepcopy(self._public)

    def get_all_for_role(self, role_id: str) -> list[dict[str, Any]]:
        result = []
        if role_id in self._private:
            result.extend(copy.deepcopy(self._private[role_id]))
        result.extend(copy.deepcopy(self._public))
        return result

    def clear(self) -> None:
        self._private.clear()
        self._public.clear()
