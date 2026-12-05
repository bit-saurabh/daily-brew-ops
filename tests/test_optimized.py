import json
from unittest.mock import MagicMock, Mock, call

import pytest
from google.genai import types

from brew_buddy import baseline, llm_provider, optimized, retrieval


@pytest.mark.parametrize("implementation", [baseline, optimized], ids=["baseline", "optimized"])
@pytest.mark.parametrize("kb_state", ["missing", "empty", "blank-entry"])
def test_invalid_knowledge_base_skips_provider(tmp_path, monkeypatch, implementation, kb_state):
    kb = tmp_path / "kb"
    if kb_state != "missing":
        kb.mkdir()
        (kb / ".gitkeep").touch()
    if kb_state == "blank-entry":
        (kb / "kb-001.txt").write_text(" \n", encoding="utf-8")
    monkeypatch.setattr(baseline, "_BASE_DIR", tmp_path)
    monkeypatch.setattr(retrieval, "_KB_DIR", kb)
    provider = Mock()
    monkeypatch.setattr(baseline, "gemini_call_llm", provider)

    # Even a question made entirely of stop words requires a configured KB.
    with pytest.raises(FileNotFoundError, match="knowledge base entries"):
        implementation.answer("What is it?")
    provider.assert_not_called()


def test_answer_sends_only_matching_content_and_measures_end_to_end(monkeypatch):
    question = "What is the MRP?"
    content = (retrieval._KB_DIR / "kb-011.txt").read_bytes().decode("utf-8")
    calls = Mock()
    calls.time.perf_counter.side_effect = [10.0, 10.456]
    calls.retrieve.side_effect = optimized.retrieve
    calls.provider.return_value = ("The MRP is ₹600.", 30, 6)
    monkeypatch.setattr(optimized, "time", calls.time)
    monkeypatch.setattr(optimized, "retrieve", calls.retrieve)
    monkeypatch.setattr(baseline, "gemini_call_llm", calls.provider)

    assert optimized.answer(question) == {
        "question": question,
        "answer": "The MRP is ₹600.",
        "input_tokens": 30,
        "output_tokens": 6,
        "latency_s": 0.46,
    }
    assert calls.mock_calls == [
        call.time.perf_counter(),
        call.retrieve(question),
        call.provider(baseline.SYSTEM_PROMPT.format(kb=content), question),
        call.time.perf_counter(),
    ]


@pytest.fixture
def generate(monkeypatch):
    settings = {"GEMINI_API_KEY": "fake-key", "GEMINI_MODEL": "test-model"}
    monkeypatch.setattr(llm_provider, "dotenv_values", Mock(return_value=settings))
    client = MagicMock()
    monkeypatch.setattr(llm_provider.genai, "Client", client)
    return client.return_value.__enter__.return_value.models.generate_content


@pytest.mark.parametrize("question, medical", [
    ("I'm pregnant. Can I have Classic Cold Brew from the bottle?", True),
    ("Who painted Guernica?", False),
])
def test_answer_uses_baseline_settings_for_medical_and_unknown_queries(
    question, medical, generate
):
    generate.return_value = types.GenerateContentResponse(
        candidates=[types.Candidate(
            content=types.Content(parts=[types.Part(text="Please contact support.")]),
            finish_reason=types.FinishReason.STOP,
        )],
        usage_metadata=types.GenerateContentResponseUsageMetadata(
            prompt_token_count=50,
            candidates_token_count=6,
            thoughts_token_count=2,
        ),
    )

    result = optimized.answer(question)

    assert result["input_tokens"] == 50
    assert result["output_tokens"] == 8
    request = generate.call_args.kwargs
    assert request["model"] == "test-model"
    assert request["contents"] == question
    assert request["config"].candidate_count == 1
    assert request["config"].temperature is None
    prompt = request["config"].system_instruction
    if medical:
        assert "Never give medical advice." in prompt
        assert "id: kb-003" in prompt
        assert "consult their doctor" in prompt
    else:
        assert prompt == baseline.SYSTEM_PROMPT.format(kb="")
    generate.assert_called_once()


def test_order_status_expansion_keeps_the_original_question(monkeypatch):
    question = "  My coffee should have arrived yesterday.  "
    provider = Mock(return_value=("Please share your order number.", 30, 7))
    monkeypatch.setattr(baseline, "gemini_call_llm", provider)

    optimized.answer(question)

    provider.assert_called_once()
    system, user = provider.call_args.args
    assert "id: kb-004" in system
    assert user == question


def test_answer_propagates_provider_validation_error(generate):
    generate.return_value = types.GenerateContentResponse()

    with pytest.raises(llm_provider.GeminiError, match="no response candidate"):
        optimized.answer("What is the MRP?")


@pytest.mark.parametrize("from_root", [True, False])
def test_main_uses_existing_questions_and_writes_optimized_json(
    from_root, tmp_path, monkeypatch, capsys
):
    base_dir = tmp_path / "brew_buddy"
    eval_dir = base_dir / "eval"
    eval_dir.mkdir(parents=True)
    (eval_dir / "questions.txt").write_text("  Price?\n\nShipping?\n", encoding="utf-8")
    answers = [
        {"question": "Price?", "answer": "₹600", "input_tokens": 30,
         "output_tokens": 4, "latency_s": 0.45},
        {"question": "Shipping?", "answer": "₹49", "input_tokens": 40,
         "output_tokens": 4, "latency_s": 0.40},
    ]
    answer = Mock(side_effect=answers)
    monkeypatch.chdir(tmp_path if from_root else base_dir)
    monkeypatch.setattr(optimized, "_BASE_DIR", base_dir)
    monkeypatch.setattr(optimized, "answer", answer)

    optimized.main()

    assert answer.call_args_list == [call("Price?"), call("Shipping?")]
    assert json.loads((base_dir / "results_optimized.json").read_text(encoding="utf-8")) == answers
    assert capsys.readouterr().out == "done: 2 questions\n"
