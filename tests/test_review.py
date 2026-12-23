import pytest

from app.adapters.memory_sessions import InMemorySessions
from app.domain.distress import DistressLevel
from app.domain.session import InvalidSessionChange, StudentMessage
from app.domain.usage import Usage
from app.interfaces import ModelUnavailable, SessionNotFound
from app.services.conversation import ConversationService
from app.services.review import ReviewService
from tests.fakes import FailingCoach, FakeCoach, FakeResident


def practise(sessions, turns: int, resident=None) -> str:
    conversation = ConversationService(resident or FakeResident(), sessions)
    session = conversation.start()
    for _ in range(turns):
        conversation.take_turn(session.id, StudentMessage("How are you?"))
    return session.id


def test_report_adds_up_the_whole_session_and_then_forgets_it():
    sessions = InMemorySessions()
    session_id = practise(sessions, turns=2)

    report = ReviewService(FakeCoach(), sessions).finish(session_id)

    assert report.usage.tokens_in == 700
    assert report.usage.cost_usd == pytest.approx(0.012)
    with pytest.raises(SessionNotFound):
        sessions.get(session_id)


@pytest.mark.parametrize("turns", [0, 1])
def test_a_very_short_session_is_not_judged(turns):
    sessions, coach = InMemorySessions(), FakeCoach()
    report = ReviewService(coach, sessions).finish(practise(sessions, turns))
    assert report.feedback is None
    assert coach.calls == 0


def test_session_is_kept_if_the_coach_fails():
    sessions = InMemorySessions()
    session_id = practise(sessions, turns=2)
    with pytest.raises(ModelUnavailable):
        ReviewService(FailingCoach(ModelUnavailable()), sessions).finish(session_id)
    assert len(sessions.get(session_id).turns) == 2


def test_a_distressed_student_is_not_given_feedback():
    sessions = InMemorySessions()
    session_id = practise(sessions, turns=1, resident=FakeResident(distress=DistressLevel.DISTRESS))
    with pytest.raises(InvalidSessionChange):
        ReviewService(FakeCoach(), sessions).finish(session_id)


def test_unknown_price_makes_the_total_unknown():
    assert (Usage(1, 1, 0.5) + Usage(1, 1, None)).cost_usd is None
