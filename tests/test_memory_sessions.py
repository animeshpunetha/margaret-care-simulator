from datetime import datetime, timedelta, timezone

import pytest

from app.adapters.memory_sessions import MAX_AGE, InMemorySessions
from app.domain.session import Session
from app.interfaces import SessionNotFound

START = datetime(2026, 1, 1, tzinfo=timezone.utc)


def test_session_is_kept_until_it_expires():
    now = START
    sessions = InMemorySessions(now=lambda: now)
    session = Session("abc", started_at=START)
    sessions.add(session)

    now = START + MAX_AGE - timedelta(seconds=1)
    assert sessions.get("abc") is session

    now = START + MAX_AGE
    with pytest.raises(SessionNotFound):
        sessions.get("abc")
