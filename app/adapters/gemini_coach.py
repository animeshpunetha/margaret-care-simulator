"""The feedback coach, played by Gemini."""

from collections.abc import Sequence

from pydantic import BaseModel

from app.adapters.gemini_client import GeminiClient, Message
from app.domain.feedback import AreaFeedback, FeedbackArea
from app.domain.session import Turn
from app.interfaces import CoachReview
from app.prompts.coach import INSTRUCTIONS


class AreaNotes(BaseModel):
    """The quote comes first, so the advice is about something the student really said."""

    quote: str
    strength: str
    improve: str


class CoachAnswer(BaseModel):
    """One field for each FeedbackArea."""

    communication: AreaNotes
    consent: AreaNotes
    dignity: AreaNotes


class GeminiCoach:
    def __init__(self, client: GeminiClient, model: str) -> None:
        self._client = client
        self._model = model

    def review(self, turns: Sequence[Turn]) -> CoachReview:
        completion = self._client.complete(
            model=self._model,
            instructions=INSTRUCTIONS,
            messages=[Message("user", _transcript(turns))],
            answer_type=CoachAnswer,
        )
        return CoachReview(
            feedback={
                area: _to_feedback(getattr(completion.answer, area)) for area in FeedbackArea
            },
            usage=completion.usage,
        )


def _to_feedback(notes: AreaNotes) -> AreaFeedback:
    return AreaFeedback(
        strength=notes.strength.strip() or None,
        improve=notes.improve.strip() or None,
        quote=notes.quote.strip().strip('"\u201c\u201d') or None,
    )


def _transcript(turns: Sequence[Turn]) -> str:
    lines = []
    for turn in turns:
        noticed = f" [{', '.join(turn.labels)}]" if turn.labels else ""
        lines.append(f"Student: {turn.student_text}{noticed}")
        lines.append(f"Margaret: {turn.margaret_text}")
    return "\n".join(lines)
