"""One practice conversation between a student and Margaret."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from app.domain.trust import STARTING_TRUST, BehaviourLabel
from app.domain.usage import Usage

FAST_WORDS_PER_MINUTE = 190


class SessionStatus(StrEnum):
    ACTIVE = "active"
    PAUSED = "paused"
    ENDED = "ended"


class InvalidSessionChange(Exception):
    """The session's status does not allow this."""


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


class Session:
    def __init__(self, session_id: str, started_at: datetime) -> None:
        self.id = session_id
        self.started_at = started_at
        self._status = SessionStatus.ACTIVE
        self._turns: list[Turn] = []
        self._usage = Usage()

    @property
    def status(self) -> SessionStatus:
        return self._status

    @property
    def turns(self) -> tuple[Turn, ...]:
        return tuple(self._turns)

    @property
    def trust(self) -> int:
        return self._turns[-1].trust_after if self._turns else STARTING_TRUST

    @property
    def usage(self) -> Usage:
        """Everything the AI used, including calls that ended in a step-out."""
        return self._usage

    def record_usage(self, usage: Usage) -> None:
        self._usage += usage

    def record_turn(self, turn: Turn) -> None:
        self.require(SessionStatus.ACTIVE)
        self._turns.append(turn)

    def pause(self) -> None:
        self.require(SessionStatus.ACTIVE)
        self._status = SessionStatus.PAUSED

    def resume(self) -> None:
        self.require(SessionStatus.PAUSED)
        self._status = SessionStatus.ACTIVE

    def end(self) -> None:
        self._status = SessionStatus.ENDED

    def require(self, status: SessionStatus) -> None:
        if self._status is not status:
            raise InvalidSessionChange(f"Session is {self._status}, not {status}")
