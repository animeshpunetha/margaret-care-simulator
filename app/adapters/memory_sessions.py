"""Keeps sessions in memory only, so no conversation is written to disk."""

from collections.abc import Callable
from datetime import datetime, timedelta, timezone

from app.domain.session import Session
from app.interfaces import SessionNotFound

MAX_AGE = timedelta(hours=1)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class InMemorySessions:
    def __init__(self, now: Callable[[], datetime] = _utc_now) -> None:
        self._now = now
        self._sessions: dict[str, Session] = {}

    def add(self, session: Session) -> None:
        self._remove_expired()
        self._sessions[session.id] = session

    def get(self, session_id: str) -> Session:
        self._remove_expired()
        try:
            return self._sessions[session_id]
        except KeyError:
            raise SessionNotFound(session_id) from None

    def remove(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)

    def _remove_expired(self) -> None:
        oldest_allowed = self._now() - MAX_AGE
        self._sessions = {
            session_id: session
            for session_id, session in self._sessions.items()
            if session.started_at > oldest_allowed
        }
