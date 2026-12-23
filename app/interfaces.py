"""What the services need from the outside world.

Services depend on these, never on Gemini or on a storage technology.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from app.domain.distress import DistressLevel
from app.domain.feedback import Feedback
from app.domain.session import Session, StudentMessage, Turn
from app.domain.trust import BehaviourLabel
from app.domain.usage import Usage


class ModelUnavailable(Exception):
    """The AI could not answer. ResidentModel and FeedbackCoach raise this, or a subclass."""


class ModelBusy(ModelUnavailable):
    """The AI's usage limit has been reached for now."""


class ModelNotConfigured(ModelUnavailable):
    """The API key is missing or was rejected."""


class VoiceUnavailable(Exception):
    """The voice is not set up. The browser can speak instead."""


class SessionNotFound(Exception):
    """The session never existed or has expired."""


@dataclass(frozen=True)
class ResidentReply:
    text: str
    labels: tuple[BehaviourLabel, ...]
    distress: DistressLevel  # about the student, never about the resident
    usage: Usage


@dataclass(frozen=True)
class CoachReview:
    feedback: Feedback
    usage: Usage


class ResidentModel(Protocol):
    """Plays the resident, names what the student did, and notices if they are distressed."""

    def reply(
        self, history: Sequence[Turn], message: StudentMessage, trust: int
    ) -> ResidentReply: ...


class FeedbackCoach(Protocol):
    """Looks back over a finished conversation."""

    def review(self, turns: Sequence[Turn]) -> CoachReview: ...


class Voice(Protocol):
    def speak(self, text: str) -> bytes:
        """Return the text as WAV audio, or raise VoiceUnavailable."""
        ...


class SessionRepository(Protocol):
    def add(self, session: Session) -> None: ...

    def get(self, session_id: str) -> Session:
        """Return the session, or raise SessionNotFound."""
        ...

    def remove(self, session_id: str) -> None:
        """Forget the session. Does nothing if it is already gone."""
        ...
