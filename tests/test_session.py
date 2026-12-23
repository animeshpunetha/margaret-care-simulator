from datetime import datetime, timezone

import pytest

from app.domain.session import InvalidSessionChange, Session, SessionStatus


@pytest.fixture
def session() -> Session:
    return Session("abc", started_at=datetime(2026, 1, 1, tzinfo=timezone.utc))


def test_pause_and_resume(session):
    session.pause()
    assert session.status is SessionStatus.PAUSED
    session.resume()
    assert session.status is SessionStatus.ACTIVE


def test_paused_session_cannot_be_paused_again(session):
    session.pause()
    with pytest.raises(InvalidSessionChange):
        session.pause()


def test_active_session_cannot_be_resumed(session):
    with pytest.raises(InvalidSessionChange):
        session.resume()
