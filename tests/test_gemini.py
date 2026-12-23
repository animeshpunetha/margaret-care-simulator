import pytest
from google.genai import errors, types

from app.adapters.gemini_client import Completion, GeminiClient, Message
from app.adapters.gemini_resident import GeminiResident, MargaretAnswer
from app.domain.session import StudentMessage, Turn
from app.domain.trust import BehaviourLabel
from app.interfaces import ModelBusy, ModelNotConfigured, ModelUnavailable

HELLO = [Message("user", "Hello")]


def client_where_gemini(monkeypatch, result) -> GeminiClient:
    """A real GeminiClient whose network call returns or raises `result`."""
    client = GeminiClient("test-key")

    def generate_content(**_kwargs):
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(client._client.models, "generate_content", generate_content)
    return client


def api_error(code: int, message: str) -> errors.APIError:
    return errors.APIError(code, {"error": {"code": code, "message": message}})


@pytest.mark.parametrize(
    ("gemini_error", "expected"),
    [
        (api_error(429, "Quota exceeded"), ModelBusy),
        (api_error(400, "API key not valid"), ModelNotConfigured),
        (api_error(403, "Forbidden"), ModelNotConfigured),
        (api_error(500, "Internal"), ModelUnavailable),
    ],
)
def test_gemini_errors_become_our_errors(monkeypatch, gemini_error, expected):
    client = client_where_gemini(monkeypatch, gemini_error)
    with pytest.raises(ModelUnavailable) as caught:
        client.complete("model", "instructions", HELLO, MargaretAnswer)
    assert type(caught.value) is expected


def test_no_connection_is_reported(monkeypatch):
    # A real failed connection: nothing listens on port 1.
    monkeypatch.setenv("GOOGLE_GEMINI_BASE_URL", "http://127.0.0.1:1")
    with pytest.raises(ModelUnavailable):
        GeminiClient("test-key").complete("model", "instructions", HELLO, MargaretAnswer)


def test_missing_key_is_reported():
    with pytest.raises(ModelNotConfigured):
        GeminiClient("").complete("model", "instructions", HELLO, MargaretAnswer)


def gemini_response(text: str) -> types.GenerateContentResponse:
    content = types.Content(role="model", parts=[types.Part(text=text)])
    return types.GenerateContentResponse(candidates=[types.Candidate(content=content)])


@pytest.mark.parametrize(
    "text",
    ["", "Hello dear.", '{"labels": [], "reply": "Hi"}', '{"student_distress": "none", "labels": [], "reply": " "}', '{"student_distress": "none", "labels": ["made_up"], "reply": "Hi"}'],
)
def test_unusable_answers_are_errors(monkeypatch, text):
    client = client_where_gemini(monkeypatch, gemini_response(text))
    with pytest.raises(ModelUnavailable):
        client.complete("model", "instructions", HELLO, MargaretAnswer)


class RecordingClient:
    """Stands in for GeminiClient and keeps the messages it was sent."""

    def complete(self, model, instructions, messages, answer_type):
        self.messages = messages
        answer = answer_type(student_distress="none", labels=["explained", "interrupted"], reply=" Yes, Priya. ")
        return Completion(answer, tokens_in=50, tokens_out=5)


def test_resident_sends_the_conversation_in_order():
    client = RecordingClient()
    history = [Turn("I'm Priya.", "Hello Priya.", (), 4, 1, 1, 1)]

    reply = GeminiResident(client, "model").reply(
        history, StudentMessage("Do you know my name?"), trust=4
    )

    assert reply.text == "Yes, Priya."
    assert reply.labels == (BehaviourLabel.EXPLAINED,)  # only the browser reports interruptions
    assert [m.role for m in client.messages] == ["user", "model", "user", "model", "user"]
    assert [m.text for m in client.messages[2:]] == [
        "I'm Priya.", "Hello Priya.", "Do you know my name?",
    ]


def test_resident_is_told_how_the_student_spoke():
    client = RecordingClient()
    message = StudentMessage("Quick, up you get", interrupted=True, words_per_minute=230)

    GeminiResident(client, "model").reply([], message, trust=4)

    sent = client.messages[-1].text
    assert "talked over you" in sent
    assert "spoke very fast" in sent
    assert sent.endswith("Quick, up you get")
