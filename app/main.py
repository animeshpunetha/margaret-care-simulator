"""Creates the parts of the app and connects them. Nothing else does this."""

import logging

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.adapters.gemini_client import GeminiClient
from app.adapters.gemini_resident import GeminiResident
from app.adapters.memory_sessions import InMemorySessions
from app.config import PROJECT_ROOT, load_settings
from app.prompts.margaret import OPENING_LINE
from app.routes import create_router, register_error_handlers
from app.services.conversation import ConversationService


def create_app() -> FastAPI:
    logging.basicConfig(format="%(message)s")
    logging.getLogger("app").setLevel(logging.INFO)
    return build_app(create_conversation())


def create_conversation() -> ConversationService:
    settings = load_settings()
    resident = GeminiResident(GeminiClient(settings.gemini_api_key), settings.resident_model)
    return ConversationService(resident, InMemorySessions())


def build_app(conversation: ConversationService) -> FastAPI:
    app = FastAPI(title="Margaret Care Simulator")
    app.include_router(create_router(conversation, OPENING_LINE))
    register_error_handlers(app)
    app.mount("/", StaticFiles(directory=PROJECT_ROOT / "static", html=True))
    return app
