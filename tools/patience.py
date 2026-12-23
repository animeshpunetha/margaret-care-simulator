"""Keeps the tools going through the free tier's limits and brief Gemini failures."""

import time

from app.domain.session import StudentMessage
from app.interfaces import ModelBusy, ModelNotConfigured, ModelUnavailable
from app.services.conversation import ConversationService, Outcome

PAUSE_SECONDS = 4
FAILURE_PAUSE_SECONDS = 10
BUSY_PAUSE_SECONDS = 60
MAX_ATTEMPTS = 4


def take_turn_patiently(
    conversation: ConversationService, session_id: str, line: str
) -> Outcome:
    """Retrying is safe because a failed turn is never recorded."""
    time.sleep(PAUSE_SECONDS)
    for _ in range(MAX_ATTEMPTS - 1):
        try:
            return conversation.take_turn(session_id, StudentMessage(line))
        except ModelNotConfigured:
            raise  # waiting will not fix a bad key
        except ModelUnavailable as error:
            wait = BUSY_PAUSE_SECONDS if isinstance(error, ModelBusy) else FAILURE_PAUSE_SECONDS
            print(f"(Gemini did not answer. Trying again in {wait} seconds.)")
            time.sleep(wait)
    return conversation.take_turn(session_id, StudentMessage(line))
