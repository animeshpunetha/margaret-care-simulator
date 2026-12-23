"""Runs a practice conversation, one turn at a time."""

import logging
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import uuid4

from app.domain.distress import DistressLevel, detect_distress
from app.domain.session import Session, SessionStatus, StudentMessage, Turn
from app.domain.trust import BehaviourLabel, next_trust
from app.interfaces import ResidentModel, SessionRepository

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class StepOut:
    """The role play stopped because the student may need help."""

    level: DistressLevel
    session_status: SessionStatus


Outcome = Turn | StepOut


class ConversationService:
    def __init__(self, resident: ResidentModel, sessions: SessionRepository) -> None:
        self._resident = resident
        self._sessions = sessions

    def start(self) -> Session:
        session = Session(session_id=uuid4().hex, started_at=datetime.now(timezone.utc))
        self._sessions.add(session)
        return session

    def take_turn(self, session_id: str, message: StudentMessage) -> Outcome:
        """Get Margaret's answer, or step out of the role play if the student is distressed.

        If the AI fails or we step out, nothing the student said is recorded.
        """
        session = self._sessions.get(session_id)
        session.require(SessionStatus.ACTIVE)

        level = detect_distress(message.text)
        if level is not DistressLevel.NONE:
            return _step_out(session, level)

        started = time.perf_counter()
        reply = self._resident.reply(session.turns, message, session.trust)
        reply_ms = round((time.perf_counter() - started) * 1000)

        session.record_usage(reply.usage)
        if reply.distress is not DistressLevel.NONE:
            return _step_out(session, reply.distress)

        labels = reply.labels
        if message.interrupted:
            labels += (BehaviourLabel.INTERRUPTED,)
        turn = Turn(
            student_text=message.text,
            margaret_text=reply.text,
            labels=labels,
            trust_after=next_trust(session.trust, labels),
            reply_ms=reply_ms,
        )
        _log_turn(session.trust, turn)
        session.record_turn(turn)
        return turn

    def resume(self, session_id: str) -> None:
        self._sessions.get(session_id).resume()

    def end(self, session_id: str) -> None:
        """Stop without feedback, and forget the conversation."""
        self._sessions.remove(session_id)


def _step_out(session: Session, level: DistressLevel) -> StepOut:
    if level is DistressLevel.CRISIS:
        session.end()
    else:
        session.pause()
    logger.info("stepped out of the role play, session %s", session.status)
    return StepOut(level, session.status)


def _log_turn(trust_before: int, turn: Turn) -> None:
    """Logs behaviour only. What was said is never logged."""
    labels = ", ".join(turn.labels) or "no labels"
    logger.info("trust %d -> %d | %s | %d ms", trust_before, turn.trust_after, labels, turn.reply_ms)
