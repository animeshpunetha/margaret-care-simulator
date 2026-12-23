"""Web routes. They translate between HTTP and the services, and hold no other logic."""

import logging
from typing import Annotated

from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, StringConstraints

from app.domain.session import StudentMessage
from app.interfaces import ModelBusy, ModelNotConfigured, ModelUnavailable, SessionNotFound
from app.services.conversation import ConversationService

logger = logging.getLogger(__name__)

StudentText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)
]


class SessionStarted(BaseModel):
    session_id: str
    reply: str


class TurnRequest(BaseModel):
    session_id: str
    text: StudentText
    interrupted: bool = False
    words_per_minute: int | None = Field(default=None, ge=1, le=1000)


class TurnResponse(BaseModel):
    reply: str


def create_router(conversation: ConversationService, opening_line: str) -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.post("/session")
    def start_session() -> SessionStarted:
        return SessionStarted(session_id=conversation.start().id, reply=opening_line)

    @router.post("/turn")
    def take_turn(request: TurnRequest) -> TurnResponse:
        message = StudentMessage(request.text, request.interrupted, request.words_per_minute)
        turn = conversation.take_turn(request.session_id, message)
        return TurnResponse(reply=turn.margaret_text)

    return router


# FastAPI picks the most specific error type, so subclasses keep their own message.
_ERROR_RESPONSES: dict[type[Exception], tuple[int, str]] = {
    SessionNotFound: (404, "This session has ended. Please start a new one."),
    ModelBusy: (429, "The practice tool is busy. Please wait a minute and try again."),
    ModelNotConfigured: (503, "The Gemini API key is missing or not accepted. Check the .env file."),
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
