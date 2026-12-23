"""What the services need from the outside world.

Services depend on these, never on Gemini or on a storage technology.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from app.domain.session import Session, StudentMessage, Turn
from app.domain.trust import BehaviourLabel


class ModelUnavailable(Exception):
    """The AI could not answer. Every ResidentModel raises this, or a subclass."""


class ModelBusy(ModelUnavailable):
    """The AI's usage limit has been reached for now."""


class ModelNotConfigured(ModelUnavailable):
    """The API key is missing or was rejected."""


class SessionNotFound(Exception):
    """The session never existed or has expired."""


@dataclass(frozen=True)
class ResidentReply:
    text: str
    labels: tuple[BehaviourLabel, ...]
    tokens_in: int
    tokens_out: int


class ResidentModel(Protocol):
    """Plays the resident, and names what the student did."""

    def reply(
        self, history: Sequence[Turn], message: StudentMessage, trust: int
    ) -> ResidentReply: ...


class SessionRepository(Protocol):
    def add(self, session: Session) -> None: ...

    def get(self, session_id: str) -> Session:
        """Return the session, or raise SessionNotFound."""
        ...
