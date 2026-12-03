from unittest.mock import MagicMock

import pytest
from google.genai import errors, types
from httpx2 import ConnectError

from brew_buddy import llm_provider


@pytest.fixture
def env_file(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text("GEMINI_API_KEY=fake-key\nGEMINI_MODEL=test-model\n", encoding="utf-8")
    monkeypatch.setattr(llm_provider, "_ENV_FILE", env_file)
    return env_file


@pytest.fixture
def client_factory(monkeypatch):
    factory = MagicMock()
    monkeypatch.setattr(llm_provider.genai, "Client", factory)
    return factory


@pytest.fixture
def generate(client_factory):
    return client_factory.return_value.__enter__.return_value.models.generate_content


def response_with_usage(usage, answer="Hello!", finish_reason=types.FinishReason.STOP):
    return types.GenerateContentResponse(
        candidates=[types.Candidate(
            content=types.Content(parts=[types.Part(text=answer)]),
            finish_reason=finish_reason,
        )],
        usage_metadata=usage,
    )


@pytest.mark.parametrize("thinking, total_output", [(7, 11), (None, 4), (0, 4)])
def test_call_llm_returns_billable_tokens(env_file, generate, thinking, total_output):
    generate.return_value = response_with_usage(
        types.GenerateContentResponseUsageMetadata(
            prompt_token_count=20,
            candidates_token_count=4,
            thoughts_token_count=thinking,
        )
    )

    assert llm_provider.call_llm("System", "User") == ("Hello!", 20, total_output)
    generate.assert_called_once()


def test_request_details_use_one_call(env_file, client_factory, generate, monkeypatch):
    other_directory = env_file.parent / "other"
    other_directory.mkdir()
    (other_directory / ".env").write_text("GEMINI_MODEL=wrong-model\n", encoding="utf-8")
    monkeypatch.chdir(other_directory)
    clock = iter([10.0, 10.5])
    monkeypatch.setattr(llm_provider, "perf_counter", lambda: next(clock))
    generate.return_value = response_with_usage(
        types.GenerateContentResponseUsageMetadata(
            prompt_token_count=20, candidates_token_count=4, thoughts_token_count=7
        )
    )

    result = llm_provider.call_llm_with_details("System", "User")

    assert result == llm_provider.GeminiResult("test-model", "Hello!", 20, 11, 7, 0.5)
    assert client_factory.call_args.kwargs["api_key"] == "fake-key"
    assert client_factory.call_args.kwargs["http_options"].retry_options.attempts == 1
    generate.assert_called_once_with(
        model="test-model",
        contents="User",
        config=types.GenerateContentConfig(system_instruction="System", candidate_count=1),
    )


@pytest.mark.parametrize("contents", [None, "GEMINI_MODEL=test-model\n", "GEMINI_API_KEY=fake-key\n"])
def test_missing_configuration(env_file, client_factory, contents):
    if contents is None:
        env_file.unlink()
    else:
        env_file.write_text(contents, encoding="utf-8")

    with pytest.raises(llm_provider.GeminiError, match="GEMINI_API_KEY and GEMINI_MODEL"):
        llm_provider.call_llm("System", "User")
    client_factory.assert_not_called()


@pytest.mark.parametrize(
    "usage",
    [
        None,
        types.GenerateContentResponseUsageMetadata(prompt_token_count=20),
        types.GenerateContentResponseUsageMetadata(candidates_token_count=4),
    ],
)
def test_missing_usage_is_an_error(env_file, generate, usage):
    generate.return_value = response_with_usage(usage)

    with pytest.raises(llm_provider.GeminiError, match="missing input or candidate token counts"):
        llm_provider.call_llm("System", "User")


def test_missing_answer_is_an_error(env_file, generate):
    generate.return_value = response_with_usage(None, answer=" ")

    with pytest.raises(llm_provider.GeminiError, match="no answer text"):
        llm_provider.call_llm("System", "User")


def test_missing_candidate_is_an_error(env_file, generate):
    generate.return_value = types.GenerateContentResponse()

    with pytest.raises(llm_provider.GeminiError, match="no response candidate"):
        llm_provider.call_llm("System", "User")


@pytest.mark.parametrize(
    "finish_reason, expected",
    [(types.FinishReason.MAX_TOKENS, "MAX_TOKENS"), (types.FinishReason.SAFETY, "SAFETY"),
     (None, "not reported")],
)
def test_unsuccessful_finish_is_an_error_even_with_text(env_file, generate, finish_reason, expected):
    usage = types.GenerateContentResponseUsageMetadata(prompt_token_count=20, candidates_token_count=4)
    generate.return_value = response_with_usage(usage, finish_reason=finish_reason)

    with pytest.raises(llm_provider.GeminiError, match=f"finish reason: {expected}"):
        llm_provider.call_llm("System", "User")
    generate.assert_called_once()


def test_api_error_hides_response_details(env_file, generate):
    generate.side_effect = errors.ClientError(
        403, {"error": {"message": "response details", "status": "PERMISSION_DENIED"}}
    )

    with pytest.raises(llm_provider.GeminiError, match=r"^Gemini API request failed \(HTTP 403\)\.$") as exc:
        llm_provider.call_llm("System", "User")
    assert exc.value.__suppress_context__
    generate.assert_called_once()


def test_network_error_hides_request_details(env_file, generate):
    generate.side_effect = ConnectError("request details")

    with pytest.raises(llm_provider.GeminiError, match=r"^Could not complete the Gemini request due to a network error\.$"):
        llm_provider.call_llm("System", "User")
    generate.assert_called_once()
