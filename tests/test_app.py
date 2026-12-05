"""Exercise Milestone 6 through Streamlit without making live provider calls."""

from contextlib import closing
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from google.genai import errors, types
from httpx2 import ConnectError
from streamlit.testing.v1 import AppTest

from brew_buddy import compare, llm_provider
from support_tool import config, database
from support_tool.replies import open_tickets_with_replies, suggest_reply


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


@pytest.fixture(autouse=True)
def gemini(tmp_path, monkeypatch):
    env_path = tmp_path / ".env"
    client = MagicMock()
    monkeypatch.setattr(llm_provider, "_ENV_FILE", env_path)
    monkeypatch.setattr(llm_provider.genai, "Client", client)
    return env_path, client, client.return_value.__enter__.return_value.models.generate_content


@pytest.fixture
def support_db(tmp_path, monkeypatch):
    path = tmp_path / "support.sqlite3"
    database.initialize_database(path)
    monkeypatch.setattr(config, "DATABASE_PATH", path)
    return path


@pytest.fixture
def app(support_db):
    test_app = AppTest.from_file(str(APP_PATH), default_timeout=20).run()
    assert not test_app.exception
    return test_app


def navigate(app, section):
    app.sidebar.radio(key="section").set_value(section).run()
    assert not app.exception
    assert app.main.title[0].value == section


def test_starts_offline_and_navigates(app, gemini):
    _, client, _ = gemini
    assert app.sidebar.title[0].value == "Daily Brew Ops"
    assert app.main.title[0].value == "Support Desk"
    assert any("2026-12-04 12:00:00 IST" in caption.value for caption in app.caption)
    assert {metric.label: metric.value for metric in app.metric} == {
        "Total orders": "1,000",
        "Open tickets": "56",
        "Confirmed delays": "18",
        "Repeat-ticket customers": "4",
    }
    navigate(app, "Benchmark Dashboard")
    navigate(app, "Brew Buddy")
    assert app.radio(key="brew_buddy_mode").value == "Optimized"
    navigate(app, "Support Desk")
    client.assert_not_called()


def test_search_returns_same_orders_for_all_identifiers(app):
    matches = []
    for query in ("9876500011", " +91 98765-00011 ", " db10231 ", " dl883201 "):
        app.text_input[0].set_value(query).run()
        assert not app.exception
        orders = app.dataframe[0].value
        assert orders["Order ID"].tolist() == ["DB10233", "DB10231"]
        assert orders["Status"].str[0].tolist() == ["Packed", "Shipped"]
        assert orders["AWB"].tolist() == ["Unavailable", "DL883201"]
        assert orders["Total (INR)"].tolist() == [747, 540]
        assert [warning.value for warning in app.warning] == ["Shipment age unknown — DB10231"]
        matches.append(orders)
    assert all(matching.equals(matches[0]) for matching in matches[1:])


def test_empty_invalid_and_unknown_search(app):
    for query in ("?@#", "DB99999", "  "):
        app.text_input[0].set_value(query).run()
        assert not app.exception
        assert len(app.dataframe) == 3  # Operational tables only
        assert any("No matching orders" in item.value for item in app.info) == bool(query.strip())


def test_flags_include_an_older_delay_with_a_packed_latest_order(app):
    assert "DB10301" in app.dataframe[0].value["Order ID"].tolist()
    assert "DB10231" not in app.dataframe[0].value["Order ID"].tolist()
    assert app.dataframe[1].value["Order ID"].tolist() == ["DB10231"]
    assert app.dataframe[2].value.set_index("Phone").loc["0000000001", "Open tickets"] == 2

    app.text_input[0].set_value("0000000001").run()
    assert list(app.dataframe[0].value.iloc[0]["Status"]) == ["Packed"]
    assert any("Confirmed delayed shipments" in item.value and "DB10301" in item.value for item in app.error)
    app.text_input[0].set_value("").run()
    app.selectbox[0].select("T503").run()
    assert list(app.dataframe[0].value.iloc[0]["Status"]) == ["Packed"]
    assert any("Confirmed delayed shipments" in item.value and "DB10301" in item.value for item in app.error)
    assert any("2 open tickets" in item.value for item in app.warning)


def test_ticket_drafts_are_independent_and_resettable(app):
    app.selectbox[0].select("T501").run()
    packed = app.text_area[0].value
    assert "DB10233 is packed" in packed
    assert app.dataframe[0].value["Order ID"].tolist() == ["DB10233"]
    assert app.text[0].value == "where is my order??"
    assert app.warning[0].value == "Shipment age unknown — DB10231"

    app.text_area[0].set_value("Edited reply for Asha").run()
    assert app.get("code")[0].proto.code_text == "Edited reply for Asha"
    app.selectbox[0].select("T502").run()
    assert app.dataframe[0].value["Order ID"].tolist() == ["DB10234"]
    assert "DB10234 is marked returned" in app.text_area[0].value
    app.text_area[0].set_value("Edited reply for Meera").run()

    navigate(app, "Benchmark Dashboard")
    navigate(app, "Support Desk")
    app.selectbox[0].select("T501").run()
    assert app.text_area[0].value == "Edited reply for Asha"
    app.button(key="reply_reset_T501").click().run()
    assert app.text_area[0].value == packed
    app.selectbox[0].select("T502").run()
    assert app.text_area[0].value == "Edited reply for Meera"
    assert not app.exception


def test_ticket_without_order_uses_fallback(app, support_db):
    with closing(database.connect(support_db)) as connection:
        tickets = open_tickets_with_replies(connection, as_of=config.DEMO_AS_OF)
    ticket = next(ticket for ticket in tickets if ticket["latest_order"] is None)
    app.selectbox[0].select(ticket["ticket_id"]).run()
    assert app.info[0].value == "No order found for this customer."
    assert app.text_area[0].value == suggest_reply(None, as_of=config.DEMO_AS_OF)


def test_benchmark_loads_saved_measurements_grades_and_answers(app, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    navigate(app, "Benchmark Dashboard")
    before_rows, after_rows = compare.read_benchmarks()
    before, after = compare.calculate_metrics(before_rows), compare.calculate_metrics(after_rows)
    grades = compare.parse_grading_table(compare.GRADING_PATH.read_text(encoding="utf-8"))
    token_reduction = -compare.percentage_change(before.average_input_tokens, after.average_input_tokens)
    cost_reduction = -compare.percentage_change(before.cost_usd_per_1000, after.cost_usd_per_1000)
    latency_change = compare.percentage_change(before.mean_latency_s, after.mean_latency_s)
    assert {metric.label: metric.value for metric in app.metric} == {
        "Input token reduction": f"{token_reduction:.2f}%",
        "Est. paid-tier cost reduction": f"{cost_reduction:.2f}%",
        "Answer quality": f"{grades[1]}/{len(after_rows)}",
        "Mean latency change": f"{latency_change:+.2f}%",
    }
    assert next(metric.delta for metric in app.metric if metric.label == "Answer quality") == (
        f"Baseline {grades[0]}/{len(before_rows)}"
    )
    assert "higher mean and median end-to-end latency" in app.warning[0].value

    results = app.dataframe[0].value.set_index("Metric")
    assert results.loc["Average input tokens per query", "Baseline"] == f"{before.average_input_tokens:,.2f}"
    assert results.loc["Mean end-to-end latency (s)", "Optimized"] == f"{after.mean_latency_s:.3f}"
    assert results.loc["Manual answer quality (Good answers)", "Optimized"] == f"{grades[1]}/{len(after_rows)}"
    assert len(app.get("vega_lite_chart")) == 2
    assert any(after_rows[0]["answer"].strip() == item.value for item in app.markdown)


def test_invalid_evidence_suppresses_cli_and_dashboard_grades(app, tmp_path, monkeypatch, capsys):
    path = tmp_path / "questions.txt"
    questions = compare.QUESTIONS_PATH.read_text(encoding="utf-8").splitlines()
    questions.reverse()
    path.write_text("\n".join(questions), encoding="utf-8")
    monkeypatch.setattr(compare, "QUESTIONS_PATH", path)
    assert compare.main() == 1
    output = capsys.readouterr()
    assert "does not match questions.txt" in output.err
    assert not output.out
    navigate(app, "Benchmark Dashboard")
    assert "does not match questions.txt" in app.error[0].value
    assert not app.metric and not app.dataframe


@pytest.mark.parametrize("missing_csv", [False, True])
def test_missing_database_does_not_create_one_or_block_other_sections(tmp_path, monkeypatch, missing_csv):
    missing = tmp_path / "missing.sqlite3"
    monkeypatch.setattr(config, "DATABASE_PATH", missing)
    if missing_csv:
        monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    app = AppTest.from_file(str(APP_PATH)).run()
    assert not app.exception
    assert "support database is missing" in app.warning[0].value
    assert app.get("code")[0].proto.code_text == "python -m support_tool.database"
    assert any("restore orders.csv and tickets.csv" in info.value for info in app.info) == missing_csv
    navigate(app, "Benchmark Dashboard")
    navigate(app, "Brew Buddy")
    assert not missing.exists()


def test_brew_buddy_missing_credentials(app, gemini):
    _, client, _ = gemini
    navigate(app, "Brew Buddy")
    app.text_area[0].set_value("How do I make cold brew?")
    app.button[0].click().run()
    assert not app.exception
    assert "GEMINI_API_KEY and GEMINI_MODEL" in app.error[0].value
    assert not app.metric
    client.assert_not_called()


@pytest.mark.parametrize("mode", ["Optimized", "Baseline"])
def test_brew_buddy_submits_once_and_preserves_last_answer(app, gemini, mode):
    env_path, client, generate = gemini
    env_path.write_text("GEMINI_API_KEY=fake-key\nGEMINI_MODEL=test-model\n", encoding="utf-8")
    generate.return_value = types.GenerateContentResponse(
        candidates=[types.Candidate(
            content=types.Content(parts=[types.Part(text="Mocked coffee answer.")]),
            finish_reason=types.FinishReason.STOP,
        )],
        usage_metadata=types.GenerateContentResponseUsageMetadata(
            prompt_token_count=20, candidates_token_count=4, thoughts_token_count=7,
        ),
    )
    navigate(app, "Brew Buddy")
    app.radio(key="brew_buddy_mode").set_value(mode).run()
    app.text_area[0].set_value("  ")
    app.button[0].click().run()
    assert "Enter a question" in app.warning[0].value
    question = "How do I make cold brew?"
    app.text_area[0].set_value(question).run()
    client.assert_not_called()
    # A real form submits the current widget values and the button event together.
    app.radio(key="brew_buddy_mode").set_value(mode)
    app.text_area[0].set_value(question)
    app.button[0].click().run()

    assert not app.exception
    assert not app.error and not app.warning
    generate.assert_called_once()
    assert any(item.value == "Mocked coffee answer." for item in app.markdown)
    usd, _ = compare.estimate_cost_per_1000(20, 11)
    assert [metric.value for metric in app.metric[:2]] == ["20", "11"]
    assert app.metric[3].value == f"${usd / 1000:.6f}"
    request = generate.call_args.kwargs
    assert request["contents"] == question
    assert "kb-002" in request["config"].system_instruction
    assert ("kb-020" in request["config"].system_instruction) == (mode == "Baseline")
    assert client.call_args.kwargs["http_options"].retry_options.attempts == 1

    app.radio(key="brew_buddy_mode").set_value("Baseline" if mode == "Optimized" else "Optimized").run()
    navigate(app, "Support Desk")
    navigate(app, "Brew Buddy")
    app.run()
    assert any(item.value == "Mocked coffee answer." for item in app.markdown)
    assert any(item.value == question for item in app.subheader)
    assert any(item.value == f"**Answer mode** · {mode}" for item in app.markdown)
    generate.assert_called_once()


@pytest.mark.parametrize("failure", [
    ConnectError("fake-key request details"),
    errors.ClientError(403, {"error": {"message": "fake-key response details", "status": "PERMISSION_DENIED"}}),
    ValueError("fake-key invalid configuration"),
])
def test_brew_buddy_handles_failed_submissions_without_disclosing_details(app, gemini, failure):
    env_path, _, generate = gemini
    env_path.write_text("GEMINI_API_KEY=fake-key\nGEMINI_MODEL=test-model\n", encoding="utf-8")
    generate.side_effect = failure
    navigate(app, "Brew Buddy")
    app.text_area[0].set_value("How should I store coffee beans?")
    app.button[0].click().run()
    assert not app.exception
    assert "could not generate an answer" in app.error[0].value
    assert "fake-key" not in app.error[0].value
    assert not app.metric
    generate.assert_called_once()
