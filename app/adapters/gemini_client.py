"""The only file that talks to Google's library.

It turns Google's responses and errors into our own types.
"""

from dataclasses import dataclass
from typing import Generic, TypeVar

import httpx2
from google import genai
from google.genai import errors, types
from pydantic import BaseModel, ValidationError

from app.adapters.gemini_prices import cost_usd
from app.domain.usage import Usage
from app.interfaces import ModelBusy, ModelNotConfigured, ModelUnavailable

RETRY_STATUS_CODES = [500, 502, 503, 504]
# We may give up sooner than this, but we never ask Google to, in case it rejects a short limit.
MIN_SERVER_TIMEOUT_SECONDS = 10

Answer = TypeVar("Answer", bound=BaseModel)


@dataclass(frozen=True)
class Message:
    role: str  # "user" or "model"
    text: str


@dataclass(frozen=True)
class Completion(Generic[Answer]):
    answer: Answer
    usage: Usage


class GeminiClient:
    def __init__(self, api_key: str, timeout_ms: int, attempts: int) -> None:
        """Slow or failed calls are repeated, up to `attempts` calls in all."""
        # Without a key the app still starts, so it can explain what is missing.
        self._client = (
            genai.Client(
                api_key=api_key,
                http_options=_http_options(timeout_ms, attempts),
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
        return Completion(_parse(response, answer_type), _usage(response, model))


def _http_options(timeout_ms: int, attempts: int) -> types.HttpOptions:
    server_timeout = max(MIN_SERVER_TIMEOUT_SECONDS, timeout_ms // 1000)
    return types.HttpOptions(
        timeout=timeout_ms,
        headers={"X-Server-Timeout": str(server_timeout)},
        retry_options=types.HttpRetryOptions(
            attempts=attempts, initial_delay=0.3, http_status_codes=RETRY_STATUS_CODES
        ),
    )


def _translate(error: errors.APIError) -> ModelUnavailable:
    message = f"Gemini error {error.code}: {error.message}"
    if error.code == 429:
        return ModelBusy(message)
    if error.code in (401, 403) or "api key" in str(error.message).lower():
        return ModelNotConfigured(message)
    return ModelUnavailable(message)


def _parse(response: types.GenerateContentResponse, answer_type: type[Answer]) -> Answer:
    try:
        return answer_type.model_validate_json(response.text or "")
    except ValidationError as error:
        raise ModelUnavailable("Gemini's answer was empty or in the wrong shape") from error


def _usage(response: types.GenerateContentResponse, model: str) -> Usage:
    counts = response.usage_metadata or types.GenerateContentResponseUsageMetadata()
    tokens_in = counts.prompt_token_count or 0
    # Thinking tokens are billed as output.
    tokens_out = (counts.candidates_token_count or 0) + (counts.thoughts_token_count or 0)
    return Usage(tokens_in, tokens_out, cost_usd(model, tokens_in, tokens_out))
