# AGENTS.md: daily-brew-ops

## Project
Take-home assignment for a fictional D2C coffee brand, "Daily Brew".
- Part B (mandatory): make the "Brew Buddy" AI assistant cheaper without worse answers, and prove it with real measurements.
- Part C: internal "Where is my order?" support tool backed by SQLite.
The assignment PDF is the source of truth. Deadline: 5 Dec 2026, 2 PM IST.

## Structure
- brew_buddy/   (run all Part B commands from inside this folder)
  - baseline.py    starter code from the assignment; keep its structure and function names
  - optimized.py   BM25 retrieval version
  - retrieval.py, llm_provider.py
  - kb/            one file per knowledge entry
  - eval/          questions.txt, expected.md, benchmark.py
  - results_baseline.json, results_optimized.json
- support_tool/    Part C (data generator, database, search, replies, flags, UI)
- tests/
- ai-logs/         exported AI session transcripts

## Conventions
- Python 3.11+. Minimal dependencies: google-genai, rank_bm25, python-dotenv, pytest (streamlit only for the Part C UI).
- No LangChain, vector databases, Docker, auth, or separate frontend/backend.
- Baseline and optimized versions must use the same model and generation settings.
- Token counts must come from actual API response metadata.
  Latency must be measured locally. Never fabricate or hardcode results.
- Billable output tokens include candidate output and thinking tokens
  where applicable, without double counting.
- Small functions, short comments explaining WHY. Keep code simple enough for a beginner to explain.
- Synthetic data only, generated with a fixed random seed.
- Latency (`latency_s`) is measured end to end inside `answer()` using
  `time.perf_counter()`, starting before KB loading or retrieval and
  ending after response validation. This is an intentional deviation
  from the starter's timing logic to ensure a fair comparison between
  the baseline and optimized versions.
- API-only latency is used for smoke testing and diagnostics, not as
  the primary benchmark latency metric.

## Security
- The API key lives only in .env (GEMINI_API_KEY). Never commit .env, never print the key, never put it in logs.

## Do NOT
- Do not rewrite baseline.py from scratch or rename its functions.
- Do not run the full benchmark (it costs money) without asking first.
- Do not add features beyond the milestone I give you.
- Do not invent benchmark numbers, test results, or claims of completed work.
- Do not install new dependencies without telling me.

## How to run
cd brew_buddy && python baseline.py
cd brew_buddy && python optimized.py
pytest