import pytest

from app.adapters.memory_sessions import InMemorySessions
from app.domain.distress import DistressLevel
from app.domain.session import SessionStatus, StudentMessage
from app.domain.trust import BehaviourLabel
from app.interfaces import ModelUnavailable, SessionNotFound
from app.services.conversation import ConversationService, StepOut
from tests.fakes import FailingResident, FakeResident


def test_resident_receives_everything_said_earlier():
    resident = FakeResident()
    service = ConversationService(resident, InMemorySessions())
    session = service.start()

    service.take_turn(session.id, StudentMessage("Hi, I'm Priya."))
    service.take_turn(session.id, StudentMessage("Do you remember my name?"))

    history, latest, _trust = resident.calls[-1]
    assert [turn.student_text for turn in history] == ["Hi, I'm Priya."]
    assert latest.text == "Do you remember my name?"


def test_sessions_do_not_share_history():
    resident = FakeResident()
    service = ConversationService(resident, InMemorySessions())
    first, second = service.start(), service.start()

    service.take_turn(first.id, StudentMessage("Hi, I'm Priya."))
    service.take_turn(second.id, StudentMessage("Hello."))

    assert resident.calls[-1][0] == ()


def test_failed_turn_is_not_recorded():
    service = ConversationService(FailingResident(ModelUnavailable()), InMemorySessions())
    session = service.start()

    with pytest.raises(ModelUnavailable):
        service.take_turn(session.id, StudentMessage("Hello"))

    assert session.turns == ()


def test_unknown_session_is_rejected():
    with pytest.raises(SessionNotFound):
        ConversationService(FakeResident(), InMemorySessions()).take_turn("nope", StudentMessage("Hello"))


def test_trust_carries_from_one_turn_to_the_next():
    resident = FakeResident(labels=(BehaviourLabel.ORDERED,))
    service = ConversationService(resident, InMemorySessions())
    session = service.start()

    service.take_turn(session.id, StudentMessage("Get up."))
    service.take_turn(session.id, StudentMessage("Now."))

    assert [trust for _history, _message, trust in resident.calls] == [4, 2]
    assert session.trust == 0


def test_interrupting_her_costs_trust():
    service = ConversationService(FakeResident(), InMemorySessions())
    turn = service.take_turn(service.start().id, StudentMessage("Yes but", interrupted=True))
    assert turn.labels == (BehaviourLabel.INTERRUPTED,)
    assert turn.trust_after == 3


def test_the_log_never_contains_what_was_said(caplog):
    service = ConversationService(FakeResident("Secret reply"), InMemorySessions())
    with caplog.at_level("INFO"):
        service.take_turn(service.start().id, StudentMessage("Secret words"))
    assert "trust 4 -> 4" in caplog.text
    assert "Secret" not in caplog.text


@pytest.mark.parametrize(
    ("level", "status"),
    [(DistressLevel.DISTRESS, SessionStatus.PAUSED), (DistressLevel.CRISIS, SessionStatus.ENDED)],
)
def test_distress_noticed_by_the_ai_drops_margarets_reply(level, status):
    service = ConversationService(FakeResident(distress=level), InMemorySessions())
    session = service.start()

    outcome = service.take_turn(session.id, StudentMessage("Everything is spinning."))

    assert outcome == StepOut(level, status)
    assert session.status is status
    assert session.turns == ()


def test_clear_distress_is_caught_even_when_the_ai_is_down():
    service = ConversationService(FailingResident(ModelUnavailable()), InMemorySessions())
    outcome = service.take_turn(service.start().id, StudentMessage("I'm having a panic attack"))
    assert isinstance(outcome, StepOut)
