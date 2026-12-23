"""Stand-ins for the AI, so tests are free and need no internet."""

from collections.abc import Sequence

from app.domain.distress import DistressLevel
from app.domain.session import StudentMessage, Turn
from app.domain.trust import BehaviourLabel
from app.interfaces import ResidentReply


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
            self._text, self._labels, self._distress, tokens_in=100, tokens_out=10
        )


class FailingResident:
    def __init__(self, error: Exception) -> None:
        self._error = error

    def reply(
        self, history: Sequence[Turn], message: StudentMessage, trust: int
    ) -> ResidentReply:
        raise self._error
