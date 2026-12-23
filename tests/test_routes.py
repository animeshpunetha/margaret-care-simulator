from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.adapters.kokoro_voice import KokoroVoice
from app.adapters.memory_sessions import InMemorySessions
from app.interfaces import ModelBusy, ModelNotConfigured, ModelUnavailable
from app.main import Services, build_app
from app.services.conversation import ConversationService
from app.services.review import ReviewService
from tests.fakes import FailingCoach, FailingResident, FakeCoach, FakeResident, FakeVoice


def web_client(resident, coach=None, voice=None) -> TestClient:
    sessions = InMemorySessions()
    review = ReviewService(coach or FakeCoach(), sessions)
    services = Services(ConversationService(resident, sessions), review)
    return TestClient(build_app(services, voice or FakeVoice()))


def test_student_can_start_and_take_a_turn():
    web = web_client(FakeResident("Hello Priya."))
    started = web.post("/api/session").json()
    assert "shower" in started["reply"]
    assert started["mood"] == "guarded"

    response = web.post("/api/turn", json={"session_id": started["session_id"], "text": "I'm Priya."})
    assert response.json() == {"reply": "Hello Priya.", "status": "active", "mood": "guarded"}


@pytest.mark.parametrize("text", ["", "   ", "x" * 1001])
def test_empty_or_very_long_messages_are_rejected(text):
    web = web_client(FakeResident())
    session_id = web.post("/api/session").json()["session_id"]
    assert web.post("/api/turn", json={"session_id": session_id, "text": text}).status_code == 422


@pytest.mark.parametrize(
    ("error", "status"),
    [(ModelBusy(), 429), (ModelNotConfigured(), 503), (ModelUnavailable(), 502)],
)
def test_ai_problems_give_a_clear_message(error, status):
    web = web_client(FailingResident(error))
    session_id = web.post("/api/session").json()["session_id"]
    response = web.post("/api/turn", json={"session_id": session_id, "text": "Hello"})
    assert response.status_code == status
    assert response.json()["message"]


def test_unknown_session_is_a_404():
    response = web_client(FakeResident()).post("/api/turn", json={"session_id": "nope", "text": "Hi"})
    assert response.status_code == 404


def test_home_page_loads_and_is_never_out_of_date():
    response = web_client(FakeResident()).get("/")
    assert "Margaret" in response.text
    assert response.headers["cache-control"] == "no-cache"


def test_voice_clues_reach_the_resident():
    resident = FakeResident()
    web = web_client(resident)
    session_id = web.post("/api/session").json()["session_id"]
    clues = {"interrupted": True, "words_per_minute": 210}

    web.post("/api/turn", json={"session_id": session_id, "text": "Hurry", **clues})

    _history, message, _trust = resident.calls[0]
    assert message.interrupted and message.spoken_fast


def say(web: TestClient, session_id: str, text: str):
    return web.post("/api/turn", json={"session_id": session_id, "text": text})


def test_distressed_student_is_sent_to_a_trainer_and_can_carry_on():
    web = web_client(FakeResident("Hello."))
    session_id = web.post("/api/session").json()["session_id"]

    stepped_out = say(web, session_id, "I can't do this, I'm shaking.").json()
    assert stepped_out["status"] == "paused"
    assert stepped_out["mood"] is None
    assert "not Margaret" in stepped_out["reply"] and "trainer" in stepped_out["reply"]
    assert say(web, session_id, "Hello?").status_code == 409

    assert web.post("/api/resume", json={"session_id": session_id}).status_code == 204
    assert say(web, session_id, "Hello again.").json()["status"] == "active"


def test_crisis_cannot_be_resumed():
    web = web_client(FakeResident())
    session_id = web.post("/api/session").json()["session_id"]

    assert say(web, session_id, "I've been thinking about hurting myself.").json()["status"] == "ended"
    assert web.post("/api/resume", json={"session_id": session_id}).status_code == 409


def test_student_can_end_without_feedback():
    web = web_client(FakeResident())
    session_id = web.post("/api/session").json()["session_id"]
    assert web.post("/api/end", json={"session_id": session_id}).status_code == 204
    assert say(web, session_id, "Hello").status_code == 404


def test_student_can_finish_with_feedback():
    web = web_client(FakeResident(), FakeCoach(quote="How are you"))
    session_id = web.post("/api/session").json()["session_id"]
    say(web, session_id, "How are you?")
    say(web, session_id, "Would you like some tea?")

    review = web.post("/api/review", json={"session_id": session_id}).json()

    assert [notes["area"] for notes in review["feedback"]] == ["communication", "consent", "dignity"]
    assert review["feedback"][0]["quote"] == "How are you"
    assert len(review["reply_times_ms"]) == 2
    assert review["cost_usd"] == pytest.approx(0.012)


def test_failed_feedback_can_be_tried_again():
    web = web_client(FakeResident(), FailingCoach(ModelUnavailable()))
    session_id = web.post("/api/session").json()["session_id"]
    say(web, session_id, "How are you?")
    say(web, session_id, "Would you like some tea?")

    for _ in range(2):
        assert web.post("/api/review", json={"session_id": session_id}).status_code == 502


def test_speech():
    response = web_client(FakeResident()).post("/api/speech", json={"text": "Hello dear."})
    assert response.headers["content-type"] == "audio/wav"
    assert response.content == b"audio of Hello dear."


def test_browser_is_told_when_the_voice_is_not_set_up():
    web = web_client(FakeResident(), voice=KokoroVoice(Path("no-such-folder")))
    assert web.post("/api/speech", json={"text": "Hello dear."}).status_code == 503
