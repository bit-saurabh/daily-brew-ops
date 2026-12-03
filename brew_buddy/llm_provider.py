from dataclasses import dataclass
from pathlib import Path
from time import perf_counter

from dotenv import dotenv_values
from google import genai
from google.genai import errors, types
from httpx2 import RequestError


_ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


class GeminiError(RuntimeError):
    """A Gemini request could not produce a measurable answer."""


@dataclass(frozen=True)
class GeminiResult:
    model: str
    answer: str
    input_tokens: int
    output_tokens: int
    thinking_tokens: int | None
    latency_seconds: float


def call_llm(system: str, user: str) -> tuple[str, int, int]:
    """Return the answer, input tokens, and total billable output tokens."""
    result = call_llm_with_details(system, user)
    return result.answer, result.input_tokens, result.output_tokens


def call_llm_with_details(system: str, user: str) -> GeminiResult:
    """Return usage and request latency measured inside the SDK generation call."""
    try:
        settings = dotenv_values(_ENV_FILE, interpolate=False)
    except (OSError, UnicodeError):
        raise GeminiError("Could not read the repository root .env file.") from None

    api_key = (settings.get("GEMINI_API_KEY") or "").strip()
    model = (settings.get("GEMINI_MODEL") or "").strip()
    if not api_key or not model:
        raise GeminiError("Set GEMINI_API_KEY and GEMINI_MODEL in the repository root .env file.")

    config = types.GenerateContentConfig(
        system_instruction=system,
        candidate_count=1,
    )
    http_options = types.HttpOptions(retry_options=types.HttpRetryOptions(attempts=1))
    try:
        with genai.Client(api_key=api_key, vertexai=False, http_options=http_options) as client:
            start = perf_counter()
            response = client.models.generate_content(model=model, contents=user, config=config)
            latency = perf_counter() - start
    except errors.APIError as exc:
        raise GeminiError(f"Gemini API request failed (HTTP {exc.code}).") from None
    except RequestError:
        raise GeminiError("Could not complete the Gemini request due to a network error.") from None

    if not response.candidates:
        raise GeminiError("Gemini returned no response candidate.")

    finish_reason = response.candidates[0].finish_reason
    if finish_reason != types.FinishReason.STOP:
        reason = finish_reason.value if finish_reason is not None else "not reported"
        raise GeminiError(f"Gemini response did not complete successfully (finish reason: {reason}).")

    answer = response.text
    if not answer or not answer.strip():
        raise GeminiError("Gemini returned no answer text.")

    usage = response.usage_metadata
    if usage is None or usage.prompt_token_count is None or usage.candidates_token_count is None:
        raise GeminiError("Gemini response is missing input or candidate token counts.")

    thinking_tokens = usage.thoughts_token_count
    return GeminiResult(
        model=model,
        answer=answer,
        input_tokens=usage.prompt_token_count,
        output_tokens=usage.candidates_token_count + (thinking_tokens or 0),
        thinking_tokens=thinking_tokens,
        latency_seconds=latency,
    )
