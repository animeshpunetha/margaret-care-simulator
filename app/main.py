"""Creates the parts of the app and connects them. Nothing else does this."""

import logging
from dataclasses import dataclass

from fastapi import FastAPI, Response
from fastapi.staticfiles import StaticFiles

from app.adapters.gemini_client import GeminiClient
from app.adapters.gemini_coach import GeminiCoach
from app.adapters.gemini_resident import GeminiResident
from app.adapters.kokoro_voice import KokoroVoice
from app.adapters.memory_sessions import InMemorySessions
from app.config import MODEL_FOLDER, PROJECT_ROOT, load_settings
from app.interfaces import Voice
from app.prompts.margaret import OPENING_LINE
from app.routes import create_router, register_error_handlers
from app.services.conversation import ConversationService
from app.services.fallback_coach import FallbackCoach
from app.services.review import ReviewService

# Margaret usually answers in 1 to 2 seconds, so a slow call is dropped early and tried again.
REPLY_TIMEOUT_MS = 4_500
REPLY_ATTEMPTS = 3
FEEDBACK_TIMEOUT_MS = 20_000
FEEDBACK_ATTEMPTS = 2


@dataclass(frozen=True)
class Services:
    conversation: ConversationService
    review: ReviewService


class FreshStaticFiles(StaticFiles):
    """Makes the browser check for changes, so an old file is never mixed with new ones."""

    def file_response(self, *args, **kwargs) -> Response:
        response = super().file_response(*args, **kwargs)
        response.headers["Cache-Control"] = "no-cache"
        return response


def create_app() -> FastAPI:
    logging.basicConfig(format="%(message)s")
    logging.getLogger("app").setLevel(logging.INFO)
    return build_app(create_services(), KokoroVoice(MODEL_FOLDER))


def create_services() -> Services:
    settings = load_settings()
    sessions = InMemorySessions()
    key = settings.gemini_api_key
    reply_client = GeminiClient(key, REPLY_TIMEOUT_MS, REPLY_ATTEMPTS)
    feedback_client = GeminiClient(key, FEEDBACK_TIMEOUT_MS, FEEDBACK_ATTEMPTS)
    resident = GeminiResident(reply_client, settings.resident_model)
    coach = FallbackCoach(
        preferred=GeminiCoach(feedback_client, settings.feedback_model),
        backup=GeminiCoach(feedback_client, settings.resident_model),
    )
    return Services(ConversationService(resident, sessions), ReviewService(coach, sessions))


def build_app(services: Services, voice: Voice) -> FastAPI:
    app = FastAPI(title="Margaret Care Simulator")
    app.include_router(create_router(services.conversation, services.review, voice, OPENING_LINE))
    register_error_handlers(app)
    app.mount("/", FreshStaticFiles(directory=PROJECT_ROOT / "static", html=True))
    return app
