"""Daily Brew Ops Streamlit entry point."""

import streamlit as st

from brew_buddy import baseline, compare, optimized, retrieval
from brew_buddy.dashboard import show_benchmark_dashboard
from brew_buddy.llm_provider import GeminiError
from support_tool.desk import show_support_desk


def show_response(result):
    response = result["response"]
    st.divider()
    st.header("Last successful response", anchor=False)
    st.subheader(response["question"], anchor=False)
    st.markdown(f"**Answer mode** · {result['mode']}")
    st.write(response["answer"])

    usd_per_1000, inr_per_1000 = compare.estimate_cost_per_1000(
        response["input_tokens"], response["output_tokens"]
    )
    usage = st.columns(4)
    usage[0].metric("Input tokens", f"{response['input_tokens']:,}")
    usage[1].metric("Billable output tokens", f"{response['output_tokens']:,}")
    usage[2].metric("End-to-end latency", f"{response['latency_s']:.2f} s")
    usage[3].metric("Est. paid-tier cost", f"${usd_per_1000 / 1000:.6f}")
    st.caption(f"₹{inr_per_1000 / 1000:.6f} per request at standard {compare.MODEL} paid-tier rates.")

    if result["mode"] == "Optimized":
        with st.expander("Retrieved knowledge base entries"):
            entries = result["entries"]
            if entries is None:
                st.info("The local retrieval details could not be loaded.")
            elif not entries:
                st.info("No knowledge base entries matched this question.")
            for entry in entries or []:
                header, _, body = entry.content.partition("\ntext:")
                topic = header.partition("\ntopic:")[2].strip()
                st.subheader(f"{entry.kb_id} · {topic.capitalize()}", anchor=False)
                st.text(body.strip())


def show_brew_buddy():
    st.title("Brew Buddy", anchor=False)
    form, examples = st.columns([3, 2], gap="medium")
    with form:
        with st.form("brew_buddy_question", enter_to_submit=False):
            mode = st.radio("Answer mode", ("Optimized", "Baseline"), horizontal=True, key="brew_buddy_mode")
            question = st.text_area("Customer question", height=100)
            submitted = st.form_submit_button("Generate answer")
        st.caption("Live answers use `GEMINI_API_KEY` and `GEMINI_MODEL` from the repository’s `.env` file.")

    with examples:
        st.subheader("Example questions", anchor=False)
        st.markdown(
            "- How should I store an opened bag of coffee beans?\n"
            "- How do I make cold brew with a French press?\n"
            "- Cold brew fridge mein kitne din chalegi?\n"
            "- Is it safe to drink cold brew while pregnant?"
        )

    if submitted:
        question = question.strip()
        if not question:
            st.warning("Enter a question before generating an answer.")
        else:
            answer = optimized.answer if mode == "Optimized" else baseline.answer
            try:
                with st.spinner("Generating answer…"):
                    response = answer(question)
            except FileNotFoundError:
                st.error("Brew Buddy could not load its knowledge base. Restore the entries in brew_buddy/kb.")
            except (GeminiError, OSError, ValueError):
                st.error(
                    "Brew Buddy could not generate an answer. Check your network connection and "
                    "GEMINI_API_KEY and GEMINI_MODEL in the repository root .env file, then try again."
                )
            else:
                entries = None
                if mode == "Optimized":
                    # Reuse the local retriever for display without changing the measured answer path.
                    try:
                        entries = retrieval.retrieve(question)
                    except (OSError, ValueError):
                        pass
                st.session_state["brew_buddy_result"] = {"mode": mode, "response": response, "entries": entries}

    if "brew_buddy_result" in st.session_state:
        show_response(st.session_state["brew_buddy_result"])


def main():
    st.set_page_config(page_title="Daily Brew Ops", layout="wide")
    sections = {
        "Support Desk": show_support_desk,
        "Benchmark Dashboard": show_benchmark_dashboard,
        "Brew Buddy": show_brew_buddy,
    }
    st.sidebar.title("Daily Brew Ops", anchor=False)
    section = st.sidebar.radio("Section", list(sections), key="section")
    st.sidebar.caption("Choose Light or Dark in the top-right app menu.")
    sections[section]()


if __name__ == "__main__":
    main()
