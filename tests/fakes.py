"""Stand-ins for the AI, so tests are free and need no internet."""

from collections.abc import Sequence

from app.domain.distress import DistressLevel
from app.domain.feedback import AreaFeedback, FeedbackArea
from app.domain.session import StudentMessage, Turn
from app.domain.trust import BehaviourLabel
from app.domain.usage import Usage
from app.interfaces import CoachReview, ResidentReply


class FakeResident:
    """Gives a fixed answer and remembers what it was asked."""

    def __init__(
        self,
        text: str = "I'm quite comfy here, thank you.",
        labels: tuple[BehaviourLabel, ...] = (),
        distress: DistressLevel = DistressLevel.NONE,
    ) -> None:
        self._text = text
        self._labels = labels
        self._distress = distress
        self.calls: list[tuple[tuple[Turn, ...], StudentMessage, int]] = []

    def reply(
        self, history: Sequence[Turn], message: StudentMessage, trust: int
    ) -> ResidentReply:
        self.calls.append((tuple(history), message, trust))
        return ResidentReply(
            self._text, self._labels, self._distress, Usage(100, 10, 0.001)
        )


class FakeVoice:
    def speak(self, text: str) -> bytes:
        return f"audio of {text}".encode()


class FakeCoach:
    """Gives the same feedback for every area."""

    def __init__(self, quote: str | None = None) -> None:
        self._notes = AreaFeedback("You listened.", "Offer a choice.", quote)
        self.calls = 0

    def review(self, turns: Sequence[Turn]) -> CoachReview:
        self.calls += 1
        return CoachReview({area: self._notes for area in FeedbackArea}, Usage(500, 50, 0.01))


class FailingCoach:
    def __init__(self, error: Exception) -> None:
        self._error = error

    def review(self, turns: Sequence[Turn]) -> CoachReview:
        raise self._error


class FailingResident:
    def __init__(self, error: Exception) -> None:
        self._error = error

    def reply(
        self, history: Sequence[Turn], message: StudentMessage, trust: int
    ) -> ResidentReply:
        raise self._error
