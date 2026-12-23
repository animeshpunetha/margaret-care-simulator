import pytest
from google.genai import errors, types

from app.adapters.gemini_client import Completion, GeminiClient, Message
from app.adapters.gemini_coach import AreaNotes, CoachAnswer, GeminiCoach
from app.adapters.gemini_prices import cost_usd
from app.adapters.gemini_resident import GeminiResident, MargaretAnswer
from app.domain.feedback import AreaFeedback, FeedbackArea
from app.domain.session import StudentMessage, Turn
from app.domain.trust import BehaviourLabel
from app.domain.usage import Usage
from app.interfaces import ModelBusy, ModelNotConfigured, ModelUnavailable

LIMITS = {"timeout_ms": 5_000, "attempts": 1}
HELLO = [Message("user", "Hello")]


def client_where_gemini(monkeypatch, result) -> GeminiClient:
    """A real GeminiClient whose network call returns or raises `result`."""
    client = GeminiClient("test-key", **LIMITS)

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
        GeminiClient("test-key", **LIMITS).complete("model", "instructions", HELLO, MargaretAnswer)


def test_missing_key_is_reported():
    with pytest.raises(ModelNotConfigured):
        GeminiClient("", **LIMITS).complete("model", "instructions", HELLO, MargaretAnswer)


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
        return Completion(answer, Usage(50, 5))


def test_resident_sends_the_conversation_in_order():
    client = RecordingClient()
    history = [Turn("I'm Priya.", "Hello Priya.", (), 4, 1)]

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


def test_coach_gets_the_transcript_and_returns_every_area():
    class CoachClient:
        def complete(self, model, instructions, messages, answer_type):
            self.sent = messages[0].text
            notes = AreaNotes(strength="You asked first.", improve=" ", quote="\u201cMay I?\u201d")
            answer = CoachAnswer(communication=notes, consent=notes, dignity=notes)
            return Completion(answer, Usage(50, 5))

    client = CoachClient()
    turns = [Turn("May I?", "You may.", (BehaviourLabel.ASKED_PERMISSION,), 5, 1)]

    review = GeminiCoach(client, "model").review(turns)

    assert client.sent == "Student: May I? [asked_permission]\nMargaret: You may."
    assert review.feedback == {
        area: AreaFeedback("You asked first.", None, "May I?") for area in FeedbackArea
    }


def test_cost():
    assert cost_usd("gemini-3.1-flash-lite", 1_000_000, 1_000_000) == 1.75
    assert cost_usd("some-new-model", 100, 100) is None
