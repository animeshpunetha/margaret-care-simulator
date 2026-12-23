"""Reads settings from the environment or the .env file."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODEL_FOLDER = PROJECT_ROOT / "models"


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str = field(repr=False)  # keeps the key out of logs
    resident_model: str
    feedback_model: str


def load_settings() -> Settings:
    load_dotenv(PROJECT_ROOT / ".env")
    return Settings(
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        resident_model=os.getenv("RESIDENT_MODEL", "").strip() or "gemini-3.1-flash-lite",
        feedback_model=os.getenv("FEEDBACK_MODEL", "").strip() or "gemini-3.6-flash",
    )
