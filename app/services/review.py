"""Ends a practice session and looks back over it."""

from dataclasses import dataclass

from app.domain.feedback import Feedback, without_invented_quotes
from app.domain.session import Session, SessionStatus
from app.domain.usage import Usage
from app.interfaces import FeedbackCoach, SessionRepository

MIN_TURNS_FOR_FEEDBACK = 2


@dataclass(frozen=True)
class SessionReport:
    feedback: Feedback | None  # None when the conversation was too short to judge
    reply_times_ms: tuple[int, ...]
    usage: Usage


class ReviewService:
    def __init__(self, coach: FeedbackCoach, sessions: SessionRepository) -> None:
        self._coach = coach
        self._sessions = sessions

    def finish(self, session_id: str) -> SessionReport:
        """Give feedback, then delete the session.

        If the coach fails, the session is kept so the student can try again.
        """
        session = self._sessions.get(session_id)
        session.require(SessionStatus.ACTIVE)
        feedback = self._get_feedback(session)
        self._sessions.remove(session_id)
        return SessionReport(
            feedback=feedback,
            reply_times_ms=tuple(turn.reply_ms for turn in session.turns),
            usage=session.usage,
        )

    def _get_feedback(self, session: Session) -> Feedback | None:
        if len(session.turns) < MIN_TURNS_FOR_FEEDBACK:
            return None
        review = self._coach.review(session.turns)
        session.record_usage(review.usage)
        return without_invented_quotes(
            review.feedback, (turn.student_text for turn in session.turns)
        )
