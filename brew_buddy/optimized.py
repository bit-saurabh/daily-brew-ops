"""Brew Buddy with BM25 context retrieval."""

import json
import time
from pathlib import Path

if __package__:
    from .baseline import SYSTEM_PROMPT, call_llm
    from .retrieval import retrieve
else:
    from baseline import SYSTEM_PROMPT, call_llm
    from retrieval import retrieve


_BASE_DIR = Path(__file__).resolve().parent


def answer(question: str) -> dict:
    start = time.perf_counter()
    entries = retrieve(question)
    kb = "\n".join(entry.content for entry in entries)
    text, tok_in, tok_out = call_llm(SYSTEM_PROMPT.format(kb=kb), question)
    latency = time.perf_counter() - start
    return {
        "question": question,
        "answer": text,
        "input_tokens": tok_in,
        "output_tokens": tok_out,
        "latency_s": round(latency, 2),
    }


def main():
    with (_BASE_DIR / "eval" / "questions.txt").open(encoding="utf-8") as question_file:
        questions = [q.strip() for q in question_file if q.strip()]
    results = [answer(question) for question in questions]
    with (_BASE_DIR / "results_optimized.json").open("w", encoding="utf-8") as output_file:
        json.dump(results, output_file, indent=2, ensure_ascii=False)
    print("done:", len(results), "questions")


if __name__ == "__main__":
    main()
