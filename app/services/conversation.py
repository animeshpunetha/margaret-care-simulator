"""Runs a practice conversation, one turn at a time."""

import logging
import time
from datetime import datetime, timezone
from uuid import uuid4

from app.domain.session import Session, StudentMessage, Turn
from app.domain.trust import BehaviourLabel, next_trust
from app.interfaces import ResidentModel, SessionRepository

logger = logging.getLogger(__name__)


class ConversationService:
    def __init__(self, resident: ResidentModel, sessions: SessionRepository) -> None:
        self._resident = resident
        self._sessions = sessions

    def start(self) -> Session:
        session = Session(session_id=uuid4().hex, started_at=datetime.now(timezone.utc))
        self._sessions.add(session)
        return session

    def take_turn(self, session_id: str, message: StudentMessage) -> Turn:
        """Get Margaret's answer. If the AI fails, the turn is not recorded."""
        session = self._sessions.get(session_id)

        started = time.perf_counter()
        reply = self._resident.reply(session.turns, message, session.trust)
        reply_ms = round((time.perf_counter() - started) * 1000)

        labels = reply.labels
        if message.interrupted:
            labels += (BehaviourLabel.INTERRUPTED,)
        turn = Turn(
            student_text=message.text,
            margaret_text=reply.text,
            labels=labels,
            trust_after=next_trust(session.trust, labels),
            reply_ms=reply_ms,
            tokens_in=reply.tokens_in,
            tokens_out=reply.tokens_out,
        )
        _log_turn(session.trust, turn)
        session.record_turn(turn)
        return turn


def _log_turn(trust_before: int, turn: Turn) -> None:
    """Logs behaviour only. What was said is never logged."""
    labels = ", ".join(turn.labels) or "no labels"
    logger.info("trust %d -> %d | %s | %d ms", trust_before, turn.trust_after, labels, turn.reply_ms)
