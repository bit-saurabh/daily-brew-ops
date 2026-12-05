"""Compare saved Brew Buddy benchmarks without contacting Gemini."""

import json
import re
from dataclasses import dataclass
from math import isfinite
from pathlib import Path
from statistics import mean, median
import sys


MODEL = "gemini-3.5-flash-lite"
INPUT_PRICE_USD_PER_MILLION = 0.30
OUTPUT_PRICE_USD_PER_MILLION = 2.50
USD_TO_INR = 92.84
PRICING_VERIFICATION_DATE = "December 4, 2026"
EXCHANGE_RATE_REFERENCE_DATE = "December 4, 2026 (early trading)"
PRICING_SOURCE = "https://ai.google.dev/gemini-api/docs/pricing"
EXCHANGE_RATE_SOURCE = (
    "https://www.business-standard.com/finance/news/"
    "rupee-climbs-13-paise-to-92-84-against-us-dollar-ahead-of-rbi-policy-126120400164_1.html"
)
QUESTION_COUNT = 15

_BASE_DIR = Path(__file__).resolve().parent
BASELINE_PATH = _BASE_DIR / "results_baseline.json"
OPTIMIZED_PATH = _BASE_DIR / "results_optimized.json"
GRADING_PATH = _BASE_DIR / "eval" / "grading.md"
QUESTIONS_PATH = _BASE_DIR / "eval" / "questions.txt"


@dataclass(frozen=True)
class BenchmarkMetrics:
    total_input_tokens: int
    average_input_tokens: float
    total_output_tokens: int
    average_output_tokens: float
    total_tokens: int
    mean_latency_s: float
    median_latency_s: float
    cost_usd_per_1000: float
    cost_inr_per_1000: float


def read_benchmark(path: Path) -> list[dict]:
    """Read and validate the recorded questions and measurements."""
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"{path.name}: invalid benchmark JSON ({exc}).") from exc

    if not isinstance(rows, list) or len(rows) != QUESTION_COUNT:
        raise ValueError(f"{path.name}: expected exactly {QUESTION_COUNT} question rows.")

    questions = set()
    for number, row in enumerate(rows, start=1):
        location = f"{path.name}, Q{number}"
        if not isinstance(row, dict):
            raise ValueError(f"{location}: expected a JSON object.")
        question = row.get("question")
        if not isinstance(question, str) or not question.strip():
            raise ValueError(f"{location}: question must be a nonempty string.")
        if question in questions:
            raise ValueError(f"{location}: duplicate question.")
        questions.add(question)
        answer = row.get("answer")
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError(f"{location}: answer must be a nonblank string.")

        for field in ("input_tokens", "output_tokens"):
            tokens = row.get(field)
            # A JSON boolean is a Python int subclass, but is not a token count.
            if type(tokens) is not int or tokens < 0:
                raise ValueError(f"{location}: {field} must be a non-negative integer.")

        latency = row.get("latency_s")
        if (
            type(latency) not in (int, float)
            or latency < 0
            or (isinstance(latency, float) and not isfinite(latency))
        ):
            raise ValueError(f"{location}: latency_s must be a finite, non-negative number.")
    return rows


def read_benchmarks(
    baseline_path: Path = BASELINE_PATH, optimized_path: Path = OPTIMIZED_PATH
) -> tuple[list[dict], list[dict]]:
    baseline = read_benchmark(baseline_path)
    optimized = read_benchmark(optimized_path)
    questions = [line.strip() for line in QUESTIONS_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(questions) != QUESTION_COUNT:
        raise ValueError(f"questions.txt: expected exactly {QUESTION_COUNT} questions.")
    for path, rows in ((baseline_path, baseline), (optimized_path, optimized)):
        for number, (row, expected) in enumerate(zip(rows, questions), start=1):
            if row["question"] != expected:
                raise ValueError(f"{path.name}, Q{number}: question does not match questions.txt in benchmark order.")
    return baseline, optimized


def estimate_cost_per_1000(
    average_input_tokens: float, average_output_tokens: float
) -> tuple[float, float]:
    """Return estimated standard paid-tier token charges in USD and INR."""
    usd_per_million_queries = (
        average_input_tokens * INPUT_PRICE_USD_PER_MILLION
        + average_output_tokens * OUTPUT_PRICE_USD_PER_MILLION
    )
    usd = usd_per_million_queries / 1_000
    return usd, usd * USD_TO_INR


def calculate_metrics(rows: list[dict]) -> BenchmarkMetrics:
    """Summarize one set of validated measurements."""
    if not rows:
        raise ValueError("Cannot calculate benchmark metrics without measurements.")
    input_tokens = sum(row["input_tokens"] for row in rows)
    output_tokens = sum(row["output_tokens"] for row in rows)
    latencies = [row["latency_s"] for row in rows]
    average_input = input_tokens / len(rows)
    average_output = output_tokens / len(rows)
    cost_usd, cost_inr = estimate_cost_per_1000(average_input, average_output)
    return BenchmarkMetrics(
        total_input_tokens=input_tokens,
        average_input_tokens=average_input,
        total_output_tokens=output_tokens,
        average_output_tokens=average_output,
        total_tokens=input_tokens + output_tokens,
        mean_latency_s=mean(latencies),
        median_latency_s=median(latencies),
        cost_usd_per_1000=cost_usd,
        cost_inr_per_1000=cost_inr,
    )


def percentage_change(baseline: float, optimized: float) -> float | None:
    """Return the signed relative change, or None for a zero baseline."""
    if baseline == 0:
        return None
    return 100 * ((optimized - baseline) / baseline)


def _table_cells(line: str) -> list[str]:
    row = line.strip().removeprefix("|").removesuffix("|")
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", row)]


def parse_grading_table(markdown: str) -> tuple[int, int]:
    """Return the baseline and optimized counts of Good after validating all grades."""
    lines = markdown.splitlines()
    for index, line in enumerate(lines[:-1]):
        headers = [cell.casefold() for cell in _table_cells(line)]
        question_headers = [i for i, name in enumerate(headers) if name in {"q", "question", "question id"}]
        if not question_headers or "baseline" not in headers or "optimized" not in headers:
            continue
        separator = _table_cells(lines[index + 1])
        if len(separator) != len(headers) or not all(re.fullmatch(r":?-{3,}:?", cell) for cell in separator):
            continue
        if len(question_headers) != 1 or headers.count("baseline") != 1 or headers.count("optimized") != 1:
            raise ValueError("Grading table has duplicate question or grade columns.")
        question_index = question_headers[0]
        grade_indexes = [(name, headers.index(name.casefold())) for name in ("Baseline", "Optimized")]
        break
    else:
        raise ValueError("Expected a grading table with Question (or Q), Baseline and Optimized headers.")

    grades = {}
    for line in lines[index + 2:]:
        if "|" not in line:
            break
        cells = _table_cells(line)
        if len(cells) != len(headers):
            raise ValueError(f"Grading row has a missing or extra cell: {line.strip()}")
        question_id = cells[question_index]
        match = re.fullmatch(r"Q?([1-9]|1[0-5])", question_id, flags=re.IGNORECASE)
        if not match:
            raise ValueError(f"Invalid grading question ID {question_id!r}. Expected Q1 through Q15.")
        number = int(match[1])
        if number in grades:
            raise ValueError(f"Duplicate grading row for Q{number}.")
        row_grades = []
        for name, col in grade_indexes:
            grade = cells[col]
            if grade not in {"Good", "Bad"}:
                value = repr(grade) if grade else "a blank cell"
                raise ValueError(f"Q{number} {name} grade must be Good or Bad (found {value}).")
            row_grades.append(grade)
        grades[number] = row_grades

    missing = [f"Q{number}" for number in range(1, QUESTION_COUNT + 1) if number not in grades]
    if missing:
        raise ValueError(f"Missing grading rows: {', '.join(missing)}.")
    return (
        sum(baseline == "Good" for baseline, _ in grades.values()),
        sum(optimized == "Good" for _, optimized in grades.values()),
    )


def format_comparison(
    baseline: BenchmarkMetrics, optimized: BenchmarkMetrics, grades: tuple[int, int] | None
) -> str:
    attributes = (
        ("Total input tokens", "total_input_tokens", ",d"),
        ("Average input tokens / query", "average_input_tokens", ",.2f"),
        ("Total billable output tokens", "total_output_tokens", ",d"),
        ("Average billable output / query", "average_output_tokens", ",.2f"),
        ("Total tokens (input + output)", "total_tokens", ",d"),
        ("Mean latency (s)", "mean_latency_s", ".3f"),
        ("Median latency (s)", "median_latency_s", ".3f"),
        ("Est. paid cost / 1,000 (USD)", "cost_usd_per_1000", ".4f"),
        ("Est. paid cost / 1,000 (INR)", "cost_inr_per_1000", ".2f"),
    )
    columns = "{:<34} {:>12} {:>12} {:>12}"
    lines = [
        f"Brew Buddy benchmark comparison ({QUESTION_COUNT} questions per implementation)",
        f"Model: {MODEL}",
        f"Standard input: USD {INPUT_PRICE_USD_PER_MILLION:.2f} per million tokens",
        f"Standard output (including thinking): USD {OUTPUT_PRICE_USD_PER_MILLION:.2f} per million tokens",
        f"Pricing verified: {PRICING_VERIFICATION_DATE} | {PRICING_SOURCE}",
        f"USD/INR: {USD_TO_INR:.2f} | {EXCHANGE_RATE_REFERENCE_DATE} | {EXCHANGE_RATE_SOURCE}",
        "",
        columns.format("Metric", "Baseline", "Optimized", "Change"),
        "-" * 73,
    ]
    for label, attribute, spec in attributes:
        before, after = getattr(baseline, attribute), getattr(optimized, attribute)
        change = percentage_change(before, after)
        change_text = "N/A" if change is None else f"{change:+.2f}%"
        lines.append(columns.format(label, format(before, spec), format(after, spec), change_text))

    if grades is None:
        lines.append(columns.format("Manual quality (Good answers)", "Unavailable", "Unavailable", "N/A"))
    else:
        before, after = grades
        change = percentage_change(before, after)
        change_text = "N/A" if change is None else f"{change:+.2f}%"
        lines.append(columns.format(
            "Manual quality (Good answers)", f"{before}/{QUESTION_COUNT}", f"{after}/{QUESTION_COUNT}", change_text
        ))

    cost_change = percentage_change(baseline.cost_usd_per_1000, optimized.cost_usd_per_1000)
    reduction = "N/A" if cost_change is None else f"{-cost_change:.2f}%"
    lines.extend([
        "",
        f"Estimated paid-tier cost reduction: {reduction}",
        "Change is relative to baseline. N/A indicates a zero baseline or unavailable grades.",
        "Paid-tier estimates exclude taxes and infrastructure. Free-tier token charges are zero.",
    ])
    return "\n".join(lines)


def main() -> int:
    try:
        baseline, optimized = read_benchmarks()
        baseline_metrics = calculate_metrics(baseline)
        optimized_metrics = calculate_metrics(optimized)
    except (OSError, ValueError, OverflowError) as exc:
        print(f"Benchmark comparison failed: {exc}", file=sys.stderr)
        return 1

    try:
        grades = parse_grading_table(GRADING_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(format_comparison(baseline_metrics, optimized_metrics, None), flush=True)
        print(f"Benchmark comparison incomplete ({GRADING_PATH.name}): {exc}", file=sys.stderr)
        return 1

    print(format_comparison(baseline_metrics, optimized_metrics, grades))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
