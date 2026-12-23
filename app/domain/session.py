"""One practice conversation between a student and Margaret."""

from dataclasses import dataclass
from datetime import datetime

from app.domain.trust import STARTING_TRUST, BehaviourLabel

FAST_WORDS_PER_MINUTE = 190


@dataclass(frozen=True)
class StudentMessage:
    """What the student said, and how they said it."""

    text: str
    interrupted: bool = False
    words_per_minute: int | None = None  # unknown when typed or very short

    @property
    def spoken_fast(self) -> bool:
        return (self.words_per_minute or 0) >= FAST_WORDS_PER_MINUTE


@dataclass(frozen=True)
class Turn:
    """One thing the student said and Margaret's answer."""

    student_text: str
    margaret_text: str
    labels: tuple[BehaviourLabel, ...]
    trust_after: int
    reply_ms: int
    tokens_in: int
    tokens_out: int


class Session:
    def __init__(self, session_id: str, started_at: datetime) -> None:
        self.id = session_id
        self.started_at = started_at
        self._turns: list[Turn] = []

    @property
    def turns(self) -> tuple[Turn, ...]:
        return tuple(self._turns)

    @property
    def trust(self) -> int:
        return self._turns[-1].trust_after if self._turns else STARTING_TRUST

    def record_turn(self, turn: Turn) -> None:
        self._turns.append(turn)
