from unittest.mock import Mock

import pytest

from brew_buddy import smoke_test
from brew_buddy.llm_provider import GeminiResult


@pytest.mark.parametrize("thinking_tokens, expected", [(None, "Not reported"), (0, "0"), (3, "3")])
def test_smoke_always_reports_thinking_tokens(monkeypatch, capsys, thinking_tokens, expected):
    provider = Mock(return_value=GeminiResult("test-model", "Hello!", 10, 5, thinking_tokens, 0.321))
    monkeypatch.setattr(smoke_test, "call_llm_with_details", provider)

    smoke_test.main()

    provider.assert_called_once_with("Reply in one short sentence.", "Say hello")
    assert f"Thinking tokens: {expected}" in capsys.readouterr().out.splitlines()
