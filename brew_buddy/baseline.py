# baseline.py: the naive version. Sends the WHOLE knowledge base every time.
import json
import time
from pathlib import Path

if __package__:
    from .llm_provider import call_llm as gemini_call_llm
else:
    from llm_provider import call_llm as gemini_call_llm

_BASE_DIR = Path(__file__).resolve().parent

def load_kb():
    text = ""
    for path in sorted((_BASE_DIR / "kb").glob("*")):
        if not path.name.startswith(".") and path.is_file():
            text += path.read_text(encoding="utf-8") + "\n"
    if not text.strip():
        raise FileNotFoundError("No nonempty knowledge base entries found in brew_buddy/kb.")
    return text

SYSTEM_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew
coffee.
Answer ONLY using the knowledge base below. If the answer is not in it, say you
are not sure and offer to connect the customer to the support team.
Never give medical advice.

KNOWLEDGE BASE:
{kb}
"""

def call_llm(system, user):
    """Return (answer_text, input_tokens, output_tokens) from Gemini."""
    return gemini_call_llm(system, user)

def answer(question):
    # Start before KB loading for a fair comparison with optimized retrieval and prompt construction.
    start = time.perf_counter()
    kb = load_kb()
    text, tok_in, tok_out = call_llm(SYSTEM_PROMPT.format(kb=kb), question)
    latency = time.perf_counter() - start
    return {"question": question, "answer": text,
            "input_tokens": tok_in, "output_tokens": tok_out,
            "latency_s": round(latency, 2)}

def main():
    with (_BASE_DIR / "eval" / "questions.txt").open(encoding="utf-8") as question_file:
        questions = [q.strip() for q in question_file if q.strip()]
    results = [answer(q) for q in questions]
    with (_BASE_DIR / "results_baseline.json").open("w", encoding="utf-8") as output_file:
        json.dump(results, output_file, indent=2, ensure_ascii=False)
    print("done:", len(results), "questions")

if __name__ == "__main__":
    main()
