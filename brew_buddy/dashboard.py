"""Streamlit dashboard for saved benchmark measurements and manual grades."""

import streamlit as st

from . import compare


METRICS = (
    ("Average input tokens per query", "average_input_tokens", ",.2f"),
    ("Average billable output tokens per query", "average_output_tokens", ",.2f"),
    ("Total tokens (input + output)", "total_tokens", ",d"),
    ("Mean end-to-end latency (s)", "mean_latency_s", ".3f"),
    ("Median end-to-end latency (s)", "median_latency_s", ".3f"),
    ("Estimated paid-tier cost per 1,000 queries (USD)", "cost_usd_per_1000", ".4f"),
    ("Estimated paid-tier cost per 1,000 queries (INR)", "cost_inr_per_1000", ".2f"),
)


def comparison_table(baseline, optimized, grades, question_count):
    rows = []
    for label, attribute, spec in METRICS:
        before, after = getattr(baseline, attribute), getattr(optimized, attribute)
        change = compare.percentage_change(before, after)
        rows.append({
            "Metric": label,
            "Baseline": format(before, spec),
            "Optimized": format(after, spec),
            "Change vs. baseline": f"{change:+.2f}%" if change is not None else "Unavailable",
        })
    if grades is not None:
        change = compare.percentage_change(*grades)
        rows.append({
            "Metric": "Manual answer quality (Good answers)",
            "Baseline": f"{grades[0]}/{question_count}",
            "Optimized": f"{grades[1]}/{question_count}",
            "Change vs. baseline": f"{change:+.2f}%" if change is not None else "Unavailable",
        })
    st.dataframe(rows, hide_index=True, width="stretch", column_config={
        "Metric": st.column_config.TextColumn(width=300, pinned=True),
        "Baseline": st.column_config.TextColumn(width=90, alignment="right"),
        "Optimized": st.column_config.TextColumn(width=95, alignment="right"),
        "Change vs. baseline": st.column_config.TextColumn(width=135, alignment="right"),
    })


def comparison_chart(title, unit, baseline, optimized, metrics):
    st.subheader(title, anchor=False)
    runs = ["Baseline", "Optimized"]
    rows = [
        {"Metric": label, "Run": run, unit: getattr(result, attribute)}
        for label, attribute in metrics
        for run, result in zip(runs, (baseline, optimized))
    ]
    # A floating Vega tooltip can survive navigation and appear in Chrome's printed output.
    # The detailed results table provides the exact values for every bar.
    st.vega_lite_chart(rows, {
        "autosize": {"type": "fit-x", "contains": "padding"},
        "height": 112,
        "mark": {"type": "bar", "tooltip": False},
        "encoding": {
            "x": {
                "field": unit, "type": "quantitative", "stack": None,
                "axis": {"tickCount": 5, "labelFontSize": 12, "titleFontSize": 13},
                "scale": {"zero": True},
            },
            "y": {
                "field": "Metric", "type": "nominal", "title": None,
                "sort": [label for label, _ in metrics], "axis": {"labelFontSize": 13},
            },
            "yOffset": {"field": "Run", "type": "nominal", "sort": runs},
            "color": {
                "field": "Run", "type": "nominal", "scale": {"domain": runs},
                "legend": {"title": None, "orient": "bottom", "offset": 8, "labelFontSize": 13},
            },
        },
    }, width="stretch")


def show_saved_answers(baseline_rows, optimized_rows):
    with st.expander("Saved answers by question"):
        index = st.selectbox(
            "Benchmark question", range(len(baseline_rows)),
            format_func=lambda i: f"Q{i + 1} · {baseline_rows[i]['question']}",
        )
        for column, label, row in zip(
            st.columns(2), ("Baseline", "Optimized"), (baseline_rows[index], optimized_rows[index]),
        ):
            with column:
                st.markdown(f"**{label}**")
                st.caption(
                    f"{row['input_tokens']:,} input tokens · {row['output_tokens']:,} billable output tokens"
                    f" · {row['latency_s']:.3f} s end to end"
                )
                st.write(row.get("answer") or "Saved answer unavailable.")


def show_evaluation_context():
    with st.expander("Pricing assumptions"):
        st.markdown(
            f"Standard paid-tier estimates for `{compare.MODEL}` use "
            f"USD {compare.INPUT_PRICE_USD_PER_MILLION:.2f} per million input tokens and "
            f"USD {compare.OUTPUT_PRICE_USD_PER_MILLION:.2f} per million billable output tokens, "
            f"including thinking tokens. Rates were verified on {compare.PRICING_VERIFICATION_DATE}. "
            f"[Gemini API pricing]({compare.PRICING_SOURCE})"
        )
        st.markdown(
            f"INR estimates use INR {compare.USD_TO_INR:.2f} per USD, checked on "
            f"{compare.EXCHANGE_RATE_REFERENCE_DATE}. [Exchange-rate report]({compare.EXCHANGE_RATE_SOURCE})"
        )
        st.write(
            "Paid-tier estimates exclude taxes and infrastructure. "
            "Both saved runs used the free tier, with zero token charges."
        )
    with st.expander("Evaluation limitations"):
        st.markdown(
            "- **Live evaluation.** Each implementation ran once. The latency comparison describes those two runs.\n"
            "- **Development-set retrieval.** The README records complete evidence for 12/13 questions initially "
            "and 13/13 after tuning. These questions informed tuning and provide no independent validation.\n"
            "- **Supplementary retrieval.** `brew_buddy/eval/heldout.md` records first-pass complete evidence "
            "for 5/9 questions. This set stayed separate from tuning and was evaluated for retrieval only."
        )


def show_summary(baseline, optimized, grades, question_count):
    tokens, cost, quality, latency = st.columns(4)
    for column, label, attribute, direction in (
        (tokens, "Input token reduction", "average_input_tokens", -1),
        (cost, "Est. paid-tier cost reduction", "cost_usd_per_1000", -1),
        (latency, "Mean latency change", "mean_latency_s", 1),
    ):
        change = compare.percentage_change(getattr(baseline, attribute), getattr(optimized, attribute))
        spec = "+.2f" if direction == 1 else ".2f"
        column.metric(label, f"{direction * change:{spec}}%" if change is not None else "Unavailable")

    if grades is None:
        quality.metric("Answer quality", "Unavailable")
    else:
        quality.metric(
            "Answer quality", f"{grades[1]}/{question_count}",
            delta=f"Baseline {grades[0]}/{question_count}", delta_color="off", delta_arrow="off",
            help="Good answers for Optimized and Baseline, using the saved manual grades.",
        )


def show_benchmark_dashboard():
    st.title("Benchmark Dashboard", anchor=False)
    try:
        baseline_rows, optimized_rows = compare.read_benchmarks()
        baseline = compare.calculate_metrics(baseline_rows)
        optimized = compare.calculate_metrics(optimized_rows)
    except (OSError, ValueError, OverflowError) as exc:
        st.error(f"Could not load the saved benchmark results. {exc}")
        return

    question_count = len(baseline_rows)
    st.caption(f"Saved runs · {question_count} questions per implementation · {compare.MODEL}")
    try:
        grades = compare.parse_grading_table(compare.GRADING_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        st.warning(f"Manual answer-quality scores are unavailable. {exc}")
        grades = None

    show_summary(baseline, optimized, grades, question_count)
    slower = [label for label, attribute in (("mean", "mean_latency_s"), ("median", "median_latency_s"))
              if getattr(optimized, attribute) > getattr(baseline, attribute)]
    if slower:
        st.warning(f"The optimized run had higher {' and '.join(slower)} end-to-end latency.")
    output_change = compare.percentage_change(baseline.average_output_tokens, optimized.average_output_tokens)
    if output_change is not None and output_change > 0:
        st.write(f"Average billable output tokens increased by {output_change:.2f}%.")

    tokens, latency = st.columns(2, gap="medium")
    with tokens:
        comparison_chart("Token usage per query", "Tokens", baseline, optimized, (
            ("Input", "average_input_tokens"), ("Billable output", "average_output_tokens"),
        ))
    with latency:
        comparison_chart("End-to-end latency", "Seconds", baseline, optimized, (
            ("Mean", "mean_latency_s"), ("Median", "median_latency_s"),
        ))
    st.header("Detailed comparison", anchor=False)
    comparison_table(baseline, optimized, grades, question_count)
    show_saved_answers(baseline_rows, optimized_rows)
    show_evaluation_context()
