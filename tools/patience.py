"""Keeps the tools going through the free tier's limits and brief Gemini failures."""

import time
from collections.abc import Callable
from typing import TypeVar

from app.interfaces import ModelBusy, ModelNotConfigured, ModelUnavailable

Result = TypeVar("Result")

PAUSE_SECONDS = 4
FAILURE_PAUSE_SECONDS = 10
BUSY_PAUSE_SECONDS = 60
MAX_ATTEMPTS = 4


def patiently(call: Callable[[], Result]) -> Result:
    """Retrying is safe because the services record nothing when the AI fails."""
    time.sleep(PAUSE_SECONDS)
    for _ in range(MAX_ATTEMPTS - 1):
        try:
            return call()
        except ModelNotConfigured:
            raise  # waiting will not fix a bad key
        except ModelUnavailable as error:
            wait = BUSY_PAUSE_SECONDS if isinstance(error, ModelBusy) else FAILURE_PAUSE_SECONDS
            print(f"(Gemini did not answer. Trying again in {wait} seconds.)")
            time.sleep(wait)
    return call()
