# Daily Brew Ops engineering instructions

This take-home for a fictional D2C coffee brand implements mandatory Part B (Brew Buddy) and selected Part C (SQLite support operations). The assignment PDF is the source of truth. The recorded deadline is December 5, 2026 at 2 PM IST. Work only on the requested milestone. The implementation, benchmark inputs, results and grades are frozen for release.

## Repository map

- `app.py` routes the three Streamlit sections. Theme settings live in `.streamlit/config.toml`. Keep presentation in the app, `brew_buddy/dashboard.py` and `support_tool/desk.py`.
- `brew_buddy/` contains the starter `baseline.py`, `optimized.py`, `retrieval.py`, shared `llm_provider.py` and manual `smoke_test.py`. Keep `__init__.py`. Resolve data paths relative to the module. Preserve package and direct script execution with conditional imports where needed. Never modify `sys.path` as a workaround.
- `brew_buddy/kb/` holds one file per entry. `eval/` under that package contains `questions.txt`, `expected.md`, `grading.md` and `heldout.md`. The two result JSONs and the offline `compare.py` live directly under `brew_buddy/`.
- `support_tool/` owns the clock and paths (`config.py`), seeded CSV generation, SQLite initialization, searches, flags and reply templates. `benchmark.py` measures production search functions against temporary databases. `data/` holds the demo CSVs and saved scalability JSON.
- `tests/` contains the offline suite, including Streamlit AppTest and mocked Gemini calls. `ai-logs/` contains historical exports. Record verified corrections and their provenance in `AI_NOTES.md`.

## Setup and offline commands

Use Python 3.11+. Run from the repository root. Keep dependencies minimal and tell the user before installing new ones. Use the versions and packages in `requirements.txt`. In Windows Command Prompt:

```bat
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
```

On Linux/macOS use `python3 -m venv .venv` and `. .venv/bin/activate`, then the same pip command. With the environment active:

```sh
python -m support_tool.database
python -m streamlit run app.py
python -m pytest -q
python -m brew_buddy.compare
```

Stop the app or use a second activated terminal for the tests and comparison. Initialization imports the committed CSVs and explicitly replaces the database snapshot in one transaction. UI reruns must open the existing database. For isolated verification use `--database` and `--data-dir`.

`python -m support_tool.generate_data` reproduces the demo CSVs using the fixed defaults. Use `--output-dir` with a temporary destination to verify regeneration. Routine setup uses the committed CSVs.

`python -m support_tool.benchmark --orders 100000 --seed 20261204 --repetitions 100` runs the offline scalability workload and prints JSON. Keep temporary databases outside the submission. Obtain explicit approval before replacing any saved benchmark artifact, including via `--output`.

## Implementation conventions

- Keep functions small and explain non-obvious choices briefly. Use the existing modules and APIs. Keep Streamlit out of the retrieval, provider, comparison, SQL, flag and template logic. No LangChain, vector database, Docker, authentication or separate front/back ends in the frozen implementation.
- Preserve the baseline starter structure and function names. Baseline and optimized must use the same model, prompt template and generation settings. Leave temperature at the model default. Send the original question.
- Record token usage from actual API metadata. Include candidate and thinking output once each, and validate the completion before accepting a result. Use `time.perf_counter()` inside each `answer()`, starting before KB loading or retrieval and ending after response validation. API-only timing is for the smoke test and diagnostics. Never fabricate results or claims of verification.
- Keep the demo synthetic and deterministic (seed `20261204`). Preserve the supplied examples. Use `DEMO_AS_OF` (2026-12-04 12:00:00 IST, UTC+05:30) and explicit `as_of` for age checks. Store ISO 8601 local IST timestamps to seconds. Convert aware inputs to IST and interpret naive inputs as IST.
- Leave the four supplied orders’ missing shipment dates unknown. Never infer dispatch from creation. Blank optional shipment fields become SQL NULL. A confirmed delay requires status `shipped` and known shipment age strictly over seven days. Report unknown ages separately.
- Bind SQL values with parameters. Keep table, column and index names internal to fixed schema/query definitions. Never interpolate user input as SQL. Keep order IDs, ticket IDs, phones, PIN codes and AWBs as text to preserve leading zeros. Trim and uppercase order IDs and AWBs. Use `normalize_phone` for supported Indian phone formats. Return complete customer histories ordered by `created_at DESC, order_id DESC`.
- Keep saved JSONs, evaluation criteria, manual grades, historical transcripts and demo inputs intact. Obtain explicit approval before regenerating or editing benchmark evidence. Preserve the distinction between tuned development and supplementary retrieval results.

## Credentials and live execution

Use only the ignored repository-root `.env` for `GEMINI_API_KEY` and `GEMINI_MODEL`. Keep the example key a placeholder. Never commit, echo or include credentials in logs, exceptions or reports. Keep virtual environments, Python/pytest caches, generated databases and sidecars out of Git.

Each of the following contacts Gemini. Run only with explicit approval for that invocation. The last two also overwrite the corresponding saved results and require approval for that replacement:

```sh
python -m brew_buddy.smoke_test
python -m brew_buddy.baseline
python -m brew_buddy.optimized
```

Use the offline comparison for review. Support Desk, Benchmark Dashboard and the test suite must work without a key. In the live app, generate only after an explicit, nonempty Brew Buddy submission.
