"""The only file that talks to Google's library.

It turns Google's responses and errors into our own types.
"""

from dataclasses import dataclass
from typing import Generic, TypeVar

import httpx2
from google import genai
from google.genai import errors, types
from pydantic import BaseModel, ValidationError

from app.interfaces import ModelBusy, ModelNotConfigured, ModelUnavailable

# A slow or failed call gets one more try, so the student is not left waiting or asked to repeat.
TIMEOUT_MS = 10_000
RETRY = types.HttpRetryOptions(
    attempts=2, initial_delay=0.5, http_status_codes=[500, 502, 503, 504]
)

Answer = TypeVar("Answer", bound=BaseModel)


@dataclass(frozen=True)
class Message:
    role: str  # "user" or "model"
    text: str


@dataclass(frozen=True)
class Completion(Generic[Answer]):
    answer: Answer
    tokens_in: int
    tokens_out: int


class GeminiClient:
    def __init__(self, api_key: str) -> None:
        # Without a key the app still starts, so it can explain what is missing.
        self._client = (
            genai.Client(
                api_key=api_key,
                http_options=types.HttpOptions(timeout=TIMEOUT_MS, retry_options=RETRY),
            )
            if api_key
            else None
        )

    def complete(
        self, model: str, instructions: str, messages: list[Message], answer_type: type[Answer]
    ) -> Completion[Answer]:
        """Ask Gemini for an answer in the shape of `answer_type`."""
        if self._client is None:
            raise ModelNotConfigured("GEMINI_API_KEY is not set")
        try:
            response = self._client.models.generate_content(
                model=model,
                contents=[
                    types.Content(role=message.role, parts=[types.Part(text=message.text)])
                    for message in messages
                ],
                config=types.GenerateContentConfig(
                    system_instruction=instructions,
                    response_mime_type="application/json",
                    response_schema=answer_type,
                ),
            )
        except errors.APIError as error:
            raise _translate(error) from error
        except httpx2.HTTPError as error:
            raise ModelUnavailable("Could not reach Gemini") from error
        return _to_completion(response, answer_type)


def _translate(error: errors.APIError) -> ModelUnavailable:
    message = f"Gemini error {error.code}: {error.message}"
    if error.code == 429:
        return ModelBusy(message)
    if error.code in (401, 403) or "api key" in str(error.message).lower():
        return ModelNotConfigured(message)
    return ModelUnavailable(message)


def _to_completion(
    response: types.GenerateContentResponse, answer_type: type[Answer]
) -> Completion[Answer]:
    try:
        answer = answer_type.model_validate_json(response.text or "")
    except ValidationError as error:
        raise ModelUnavailable("Gemini's answer was empty or in the wrong shape") from error
    usage = response.usage_metadata or types.GenerateContentResponseUsageMetadata()
    return Completion(
        answer=answer,
        tokens_in=usage.prompt_token_count or 0,
        # Thinking tokens are billed as output.
        tokens_out=(usage.candidates_token_count or 0) + (usage.thoughts_token_count or 0),
    )
