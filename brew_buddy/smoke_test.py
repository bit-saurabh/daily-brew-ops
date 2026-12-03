if __package__:
    from .llm_provider import GeminiError, call_llm_with_details
else:
    from llm_provider import GeminiError, call_llm_with_details


def main() -> None:
    try:
        result = call_llm_with_details("Reply in one short sentence.", "Say hello")
    except GeminiError as exc:
        raise SystemExit(str(exc)) from None

    print(f"Model: {result.model}")
    print(f"Answer: {result.answer}")
    print(f"Input tokens: {result.input_tokens}")
    print(f"Output tokens (billable total): {result.output_tokens}")
    thinking_tokens = result.thinking_tokens if result.thinking_tokens is not None else "Not reported"
    print(f"Thinking tokens: {thinking_tokens}")
    print(f"Request latency: {result.latency_seconds:.3f} s")


if __name__ == "__main__":
    main()
