import json

import pytest

from brew_buddy import compare


@pytest.fixture
def benchmark_rows():
    return [
        {"question": question, "answer": "Recorded answer", "input_tokens": 40, "output_tokens": 10, "latency_s": 2.5}
        for question in compare.QUESTIONS_PATH.read_text(encoding="utf-8").splitlines()
    ]


@pytest.fixture
def grading_lines():
    # The grades are deliberately reordered and separated by a reason column.
    return [
        "# Manual grades",
        "",
        "| Optimized | Reason | Question ID | Baseline |",
        "| --- | :--- | ---: | --- |",
        *[
            f"| {'Bad' if number == 2 else 'Good'} | Checked \\| approved | Q{number} | "
            f"{'Bad' if number in {3, 7} else 'Good'} |"
            for number in range(15, 0, -1)
        ],
        "",
        "Reasons were reviewed manually.",
    ]


def test_calculate_metrics():
    rows = [
        {"input_tokens": 100, "output_tokens": 10, "latency_s": 9},
        {"input_tokens": 200, "output_tokens": 30, "latency_s": 1},
        {"input_tokens": 400, "output_tokens": 60, "latency_s": 2},
    ]

    metrics = compare.calculate_metrics(rows)

    assert metrics.total_input_tokens == 700
    assert metrics.average_input_tokens == pytest.approx(700 / 3)
    assert metrics.total_output_tokens == 100
    assert metrics.average_output_tokens == pytest.approx(100 / 3)
    assert metrics.total_tokens == 800
    assert metrics.mean_latency_s == 4
    assert metrics.median_latency_s == 2
    assert metrics.cost_usd_per_1000 == pytest.approx(0.15333333333333333)
    assert metrics.cost_inr_per_1000 == pytest.approx(14.235466666666667)


def test_calculate_metrics_requires_measurements():
    with pytest.raises(ValueError, match="without measurements"):
        compare.calculate_metrics([])


@pytest.mark.parametrize(("input_tokens", "output_tokens", "usd", "inr"), [
    (1_000, 0, 0.30, 27.852),
    (0, 1_000, 2.50, 232.10),
    (750, 50, 0.35, 32.494),
    (0, 0, 0, 0),
])
def test_estimate_cost_per_1000(input_tokens, output_tokens, usd, inr):
    assert compare.estimate_cost_per_1000(input_tokens, output_tokens) == pytest.approx((usd, inr))


@pytest.mark.parametrize(("baseline", "optimized", "expected"), [
    (200, 150, -25),
    (100, 150, 50),
    (100, 100, 0),
    (100, 0, -100),
    (0, 1, None),
    (0, 0, None),
])
def test_percentage_change(baseline, optimized, expected):
    assert compare.percentage_change(baseline, optimized) == expected


def test_read_benchmarks_requires_same_questions_in_order(tmp_path, benchmark_rows):
    baseline = tmp_path / "baseline.json"
    optimized = tmp_path / "optimized.json"
    baseline.write_text(json.dumps(benchmark_rows), encoding="utf-8")
    optimized.write_text(json.dumps(benchmark_rows), encoding="utf-8")
    assert compare.read_benchmarks(baseline, optimized) == (benchmark_rows, benchmark_rows)

    benchmark_rows[1], benchmark_rows[2] = benchmark_rows[2], benchmark_rows[1]
    optimized.write_text(json.dumps(benchmark_rows), encoding="utf-8")
    with pytest.raises(ValueError, match=r"optimized\.json, Q2:.*questions\.txt"):
        compare.read_benchmarks(baseline, optimized)

    baseline.write_text(json.dumps(benchmark_rows), encoding="utf-8")
    with pytest.raises(ValueError, match=r"baseline\.json, Q2:.*questions\.txt"):
        compare.read_benchmarks(baseline, optimized)


def test_read_benchmark_requires_15_rows(tmp_path, benchmark_rows):
    path = tmp_path / "baseline.json"
    path.write_text(json.dumps(benchmark_rows[:-1]), encoding="utf-8")

    with pytest.raises(ValueError, match="exactly 15 question rows"):
        compare.read_benchmark(path)


@pytest.mark.parametrize(("field", "value"), [
    ("answer", None),
    ("answer", " \t"),
    ("answer", 12),
    ("input_tokens", -1),
    ("input_tokens", True),
    ("input_tokens", None),
    ("output_tokens", 3.5),
    ("output_tokens", "10"),
    ("output_tokens", None),
    ("latency_s", -0.1),
    ("latency_s", float("inf")),
    ("latency_s", float("nan")),
    ("latency_s", False),
    ("latency_s", None),
])
def test_read_benchmark_rejects_invalid_or_missing_measurements(tmp_path, benchmark_rows, field, value):
    path = tmp_path / "baseline.json"
    if value is None:
        del benchmark_rows[0][field]
    else:
        benchmark_rows[0][field] = value
    path.write_text(json.dumps(benchmark_rows), encoding="utf-8")

    with pytest.raises(ValueError, match=rf"baseline\.json, Q1: {field}"):
        compare.read_benchmark(path)


def test_parse_grades_from_named_columns(grading_lines):
    assert compare.parse_grading_table("\n".join(grading_lines)) == (13, 14)


def test_parse_grades_accepts_numeric_ids(grading_lines):
    grading_lines[2] = grading_lines[2].replace("Question ID", "Q")
    for index in range(4, 19):
        grading_lines[index] = grading_lines[index].replace("| Q", "| ")

    assert compare.parse_grading_table("\n".join(grading_lines)) == (13, 14)


@pytest.mark.parametrize(("grade", "reported_value"), [
    ("Pending", "'Pending'"),
    ("", "a blank cell"),
    ("Pass", "'Pass'"),
])
def test_parse_grades_rejects_incomplete_or_invalid_cells(grading_lines, grade, reported_value):
    grading_lines[4] = grading_lines[4].replace("| Good |", f"| {grade} |", 1)

    with pytest.raises(ValueError, match=f"Q15 Optimized grade.*{reported_value}"):
        compare.parse_grading_table("\n".join(grading_lines))


def test_parse_grades_requires_every_question(grading_lines):
    del grading_lines[4]

    with pytest.raises(ValueError, match="Missing grading rows: Q15"):
        compare.parse_grading_table("\n".join(grading_lines))


def test_parse_grades_rejects_duplicate_questions(grading_lines):
    grading_lines[4] = grading_lines[4].replace("Q15", "Q14")

    with pytest.raises(ValueError, match="Duplicate grading row for Q14"):
        compare.parse_grading_table("\n".join(grading_lines))


def test_parse_grades_rejects_unexpected_question_id(grading_lines):
    grading_lines[4] = grading_lines[4].replace("Q15", "Q16")

    with pytest.raises(ValueError, match="Invalid grading question ID 'Q16'"):
        compare.parse_grading_table("\n".join(grading_lines))


@pytest.mark.parametrize("pending", [False, True])
def test_main_reports_comparison_and_rejects_pending_grades(
    tmp_path, monkeypatch, capsys, benchmark_rows, grading_lines, pending
):
    grading_path = tmp_path / "grading.md"
    if pending:
        grading_lines[4] = grading_lines[4].replace("| Good |", "| Pending |", 1)
    grading_path.write_text("\n".join(grading_lines), encoding="utf-8")
    monkeypatch.setattr(compare, "GRADING_PATH", grading_path)
    monkeypatch.setattr(compare, "read_benchmarks", lambda: (benchmark_rows, benchmark_rows))

    assert compare.main() == int(pending)
    output = capsys.readouterr()
    assert "Brew Buddy benchmark comparison" in output.out
    if pending:
        assert "Unavailable" in output.out
        assert "Q15 Optimized grade must be Good or Bad (found 'Pending')" in output.err
    else:
        assert "13/15" in output.out and "14/15" in output.out
        assert output.err == ""
