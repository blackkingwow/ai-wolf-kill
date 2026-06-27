"""游戏状态机"""

from enum import Enum, auto
from dataclasses import dataclass, field


class Phase(Enum):
    INIT = auto()
    NIGHT_WOLF = auto()
    NIGHT_WOLF_RESOLVE = auto()
    NIGHT_SEER = auto()
    DAWN = auto()
    DISCUSSION = auto()
    VOTE = auto()
    VOTE_RESOLVE = auto()
    GAME_OVER = auto()


PHASE_ORDER = [
    Phase.INIT,
    Phase.NIGHT_WOLF,
    Phase.NIGHT_WOLF_RESOLVE,
    Phase.NIGHT_SEER,
    Phase.DAWN,
    Phase.DISCUSSION,
    Phase.VOTE,
    Phase.VOTE_RESOLVE,
]


@dataclass
class GameState:
    player_count: int
    current_phase: Phase = Phase.INIT
    phase_index: int = 0
    round_number: int = 0
    alive_role_ids: set[int] = field(default_factory=set)
    role_assignments: dict[int, str] = field(default_factory=dict)
    pending_kill: int | None = None
    votes: dict[int, int | None] = field(default_factory=dict)

    def __post_init__(self):
        self.alive_role_ids = set(range(1, self.player_count + 1))

    def advance_phase(self) -> Phase:
        if self.current_phase == Phase.GAME_OVER:
            return self.current_phase
        self.phase_index += 1
        if self.phase_index >= len(PHASE_ORDER):
            self.phase_index = 1
            self.round_number += 1
        self.current_phase = PHASE_ORDER[self.phase_index]
        return self.current_phase

    def set_phase(self, phase: Phase) -> None:
        self.current_phase = phase
        if phase in PHASE_ORDER:
            self.phase_index = PHASE_ORDER.index(phase)

    def mark_dead(self, role_id: int) -> None:
        self.alive_role_ids.discard(role_id)

    def is_alive(self, role_id: int) -> bool:
        return role_id in self.alive_role_ids

    def get_alive_werewolves(self) -> list[int]:
        return [rid for rid in self.alive_role_ids if self.role_assignments.get(rid) == "WEREWOLF"]

    def get_alive_good_roles(self) -> list[int]:
        return [rid for rid in self.alive_role_ids if self.role_assignments.get(rid) in ("SEER", "VILLAGER")]

    def check_game_over(self) -> dict:
        alive_wolves = len(self.get_alive_werewolves())
        alive_good = len(self.get_alive_good_roles())
        if alive_wolves == 0:
            return {"is_over": True, "winner": "good", "reason": "所有狼人被消灭"}
        if alive_wolves >= alive_good:
            return {"is_over": True, "winner": "wolf", "reason": "狼人数量 >= 好人数量"}
        return {"is_over": False, "winner": None, "reason": None}

    def calculate_votes(self, is_player: callable) -> dict[int, float]:
        results = {}
        for voter_id, target_id in self.votes.items():
            if target_id is None:
                continue
            weight = 1.5 if is_player(voter_id) else 1.0
            results[target_id] = results.get(target_id, 0) + weight
        return results
