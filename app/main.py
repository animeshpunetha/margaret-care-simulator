"""Creates the parts of the app and connects them. Nothing else does this."""

import logging
from dataclasses import dataclass

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.adapters.gemini_client import GeminiClient
from app.adapters.gemini_coach import GeminiCoach
from app.adapters.gemini_resident import GeminiResident
from app.adapters.memory_sessions import InMemorySessions
from app.config import PROJECT_ROOT, load_settings
from app.prompts.margaret import OPENING_LINE
from app.routes import create_router, register_error_handlers
from app.services.conversation import ConversationService
from app.services.review import ReviewService

REPLY_TIMEOUT_MS = 10_000  # a spoken conversation cannot wait long
FEEDBACK_TIMEOUT_MS = 40_000


@dataclass(frozen=True)
class Services:
    conversation: ConversationService
    review: ReviewService


def create_app() -> FastAPI:
    logging.basicConfig(format="%(message)s")
    logging.getLogger("app").setLevel(logging.INFO)
    return build_app(create_services())


def create_services() -> Services:
    settings = load_settings()
    sessions = InMemorySessions()
    resident = GeminiResident(
        GeminiClient(settings.gemini_api_key, REPLY_TIMEOUT_MS), settings.resident_model
    )
    coach = GeminiCoach(
        GeminiClient(settings.gemini_api_key, FEEDBACK_TIMEOUT_MS), settings.feedback_model
    )
    return Services(ConversationService(resident, sessions), ReviewService(coach, sessions))


def build_app(services: Services) -> FastAPI:
    app = FastAPI(title="Margaret Care Simulator")
    app.include_router(create_router(services.conversation, services.review, OPENING_LINE))
    register_error_handlers(app)
    app.mount("/", StaticFiles(directory=PROJECT_ROOT / "static", html=True))
    return app
