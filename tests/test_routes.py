import pytest
from fastapi.testclient import TestClient

from app.adapters.memory_sessions import InMemorySessions
from app.interfaces import ModelBusy, ModelNotConfigured, ModelUnavailable
from app.main import build_app
from app.services.conversation import ConversationService
from tests.fakes import FailingResident, FakeResident


def web_client(resident) -> TestClient:
    return TestClient(build_app(ConversationService(resident, InMemorySessions())))


def test_student_can_start_and_take_a_turn():
    web = web_client(FakeResident("Hello Priya."))
    started = web.post("/api/session").json()
    assert "shower" in started["reply"]

    response = web.post("/api/turn", json={"session_id": started["session_id"], "text": "I'm Priya."})
    assert response.json() == {"reply": "Hello Priya."}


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


def test_home_page_loads():
    assert "Margaret" in web_client(FakeResident()).get("/").text


def test_voice_clues_reach_the_resident():
    resident = FakeResident()
    web = web_client(resident)
    session_id = web.post("/api/session").json()["session_id"]
    clues = {"interrupted": True, "words_per_minute": 210}

    web.post("/api/turn", json={"session_id": session_id, "text": "Hurry", **clues})

    _history, message, _trust = resident.calls[0]
    assert message.interrupted and message.spoken_fast
