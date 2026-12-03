import json
from unittest.mock import Mock, call

import pytest

from brew_buddy import baseline


@pytest.mark.parametrize("from_root", [True, False])
def test_baseline_paths_and_end_to_end_latency(tmp_path, monkeypatch, capsys, from_root):
    base_dir = tmp_path / "brew_buddy"
    kb_dir = base_dir / "kb"
    kb_dir.mkdir(parents=True)
    (kb_dir / "b.txt").write_text("B", encoding="utf-8")
    (kb_dir / "a.txt").write_text("A", encoding="utf-8")
    (kb_dir / ".gitkeep").touch()
    eval_dir = base_dir / "eval"
    eval_dir.mkdir()
    (eval_dir / "questions.txt").write_text("  A question?\n\n", encoding="utf-8")

    monkeypatch.chdir(tmp_path if from_root else base_dir)
    monkeypatch.setattr(baseline, "_BASE_DIR", base_dir)
    calls = Mock()
    calls.time.perf_counter.side_effect = [10.0, 10.456]
    calls.load_kb.side_effect = baseline.load_kb
    calls.provider.return_value = ("Café", 10, 2)
    monkeypatch.setattr(baseline, "time", calls.time)
    monkeypatch.setattr(baseline, "load_kb", calls.load_kb)
    monkeypatch.setattr(baseline, "gemini_call_llm", calls.provider)

    baseline.main()

    assert calls.mock_calls == [
        call.time.perf_counter(),
        call.load_kb(),
        call.provider(baseline.SYSTEM_PROMPT.format(kb="A\nB\n"), "A question?"),
        call.time.perf_counter(),
    ]
    assert json.loads((base_dir / "results_baseline.json").read_text(encoding="utf-8")) == [
        {"question": "A question?", "answer": "Café", "input_tokens": 10,
         "output_tokens": 2, "latency_s": 0.46}
    ]
    assert not (tmp_path / "results_baseline.json").exists()
    assert capsys.readouterr().out == "done: 1 questions\n"
