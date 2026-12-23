"""Web routes. They translate between HTTP and the services, and hold no other logic."""

import logging
from typing import Annotated

from fastapi import APIRouter, FastAPI, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, StringConstraints

from app.domain.distress import STEP_OUT_MESSAGES
from app.domain.feedback import FeedbackArea
from app.domain.session import InvalidSessionChange, SessionStatus, StudentMessage
from app.domain.trust import Mood, mood_for
from app.interfaces import (
    ModelBusy,
    ModelNotConfigured,
    ModelUnavailable,
    SessionNotFound,
    Voice,
    VoiceUnavailable,
)
from app.services.conversation import ConversationService, StepOut
from app.services.review import ReviewService, SessionReport

logger = logging.getLogger(__name__)

ShortText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)
]


class SessionStarted(BaseModel):
    session_id: str
    reply: str
    mood: Mood


class SessionRequest(BaseModel):
    session_id: str


class TurnRequest(SessionRequest):
    text: ShortText
    interrupted: bool = False
    words_per_minute: int | None = Field(default=None, ge=1, le=1000)


class TurnResponse(BaseModel):
    """`reply` is Margaret's while the session is active. Otherwise the practice tool is speaking."""

    reply: str
    status: SessionStatus
    mood: Mood | None = None  # None when Margaret is not the one speaking


class SpeechRequest(BaseModel):
    text: ShortText


class AreaResponse(BaseModel):
    area: FeedbackArea
    strength: str | None
    improve: str | None
    quote: str | None


class ReviewResponse(BaseModel):
    feedback: list[AreaResponse] | None  # None when the conversation was too short to judge
    reply_times_ms: list[int]
    cost_usd: float | None


def create_router(
    conversation: ConversationService, review: ReviewService, voice: Voice, opening_line: str
) -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.post("/session")
    def start_session() -> SessionStarted:
        session = conversation.start()
        return SessionStarted(
            session_id=session.id, reply=opening_line, mood=mood_for(session.trust)
        )

    @router.post("/turn")
    def take_turn(request: TurnRequest) -> TurnResponse:
        message = StudentMessage(request.text, request.interrupted, request.words_per_minute)
        outcome = conversation.take_turn(request.session_id, message)
        if isinstance(outcome, StepOut):
            return TurnResponse(
                reply=STEP_OUT_MESSAGES[outcome.level], status=outcome.session_status
            )
        return TurnResponse(
            reply=outcome.margaret_text,
            status=SessionStatus.ACTIVE,
            mood=mood_for(outcome.trust_after),
        )

    @router.post("/resume", status_code=204)
    def resume_session(request: SessionRequest) -> None:
        conversation.resume(request.session_id)

    @router.post("/end", status_code=204)
    def end_session(request: SessionRequest) -> None:
        conversation.end(request.session_id)

    @router.post("/review")
    def finish_with_feedback(request: SessionRequest) -> ReviewResponse:
        return _to_review_response(review.finish(request.session_id))

    @router.post("/speech")
    def speak(request: SpeechRequest) -> Response:
        return Response(voice.speak(request.text), media_type="audio/wav")

    return router


def _to_review_response(report: SessionReport) -> ReviewResponse:
    feedback = report.feedback and [
        AreaResponse(
            area=area, strength=notes.strength, improve=notes.improve, quote=notes.quote
        )
        for area, notes in report.feedback.items()
    ]
    return ReviewResponse(
        feedback=feedback,
        reply_times_ms=list(report.reply_times_ms),
        cost_usd=report.usage.cost_usd,
    )


# FastAPI picks the most specific error type, so subclasses keep their own message.
_ERROR_RESPONSES: dict[type[Exception], tuple[int, str]] = {
    SessionNotFound: (404, "This session has ended. Please start a new one."),
    InvalidSessionChange: (409, "That isn't possible right now. Please start a new session."),
    ModelBusy: (429, "The practice tool is busy. Please wait a minute and try again."),
    ModelNotConfigured: (503, "The Gemini API key is missing or not accepted. Check the .env file."),
    VoiceUnavailable: (503, "Margaret's voice is not set up."),
    ModelUnavailable: (502, "Margaret didn't catch that. Please try again."),
}


def register_error_handlers(app: FastAPI) -> None:
    for error_type, (status_code, message) in _ERROR_RESPONSES.items():
        app.add_exception_handler(error_type, _error_handler(status_code, message))


def _error_handler(status_code: int, message: str):
    def handle(_request: Request, error: Exception) -> JSONResponse:
        logger.warning("%s: %s", type(error).__name__, error)
        return JSONResponse(status_code=status_code, content={"message": message})

    return handle
