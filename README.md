# Daily Brew Ops

A Streamlit application for Daily Brew, a fictional Indian coffee brand. Part B compares two versions of Brew Buddy on the same customer questions. Part C gives support staff a SQLite-backed order history, editable ticket replies and operational flags.

## Key results

- **Brew Buddy:** BM25 reduced input tokens by 78.12% and estimated paid-tier token cost by 48.81%. Both versions earned 14/15 Good answers. The optimized run used more output tokens and took longer.
- **Support Desk:** At 100,000 synthetic orders, indexed searches returned complete customer histories in about 0.4 ms median in a local, single-process, warm-cache benchmark. Results and query plans appear below.

## Quick start

Use Git and Python 3.11 or later. **Support Desk and Benchmark Dashboard work without a Gemini API key.** Clone the repository and enter its root:

```sh
git clone https://github.com/bit-saurabh/daily-brew-ops.git
cd daily-brew-ops
```

On **Windows (Command Prompt)**:

```bat
python -m venv .venv
.venv\Scripts\activate.bat
```

On **Linux/macOS**:

```sh
python3 -m venv .venv
. .venv/bin/activate
```

Then, on either platform:

```sh
python -m pip install -r requirements.txt
python -m support_tool.database
python -m streamlit run app.py
```

Open the local URL printed by Streamlit. The initializer imports the committed CSVs into `support_tool/data/support.sqlite3`. Run it once on a new checkout. Running it again replaces the local demo snapshot in one transaction. Regenerating the CSVs is optional.

To run the offline tests, stop Streamlit with Ctrl+C or use a second activated terminal at the repository root:

```sh
python -m pytest -q
```

**Optional live Brew Buddy answers.** On a new checkout, run `copy .env.example .env` in Windows Command Prompt or `cp .env.example .env` on Linux/macOS. Edit the root `.env` privately. Set `GEMINI_API_KEY` to your own Gemini key and `GEMINI_MODEL` to the chosen model. The recorded benchmark used `gemini-3.5-flash-lite`. If you already have a local `.env`, edit that file directly.

## Application and demonstration guide

1. **Support Desk** opens first. Search by phone `9876500011`, order `DB10231` or AWB (tracking number) `DL883201`. Each shows Asha’s full history, newest first: `DB10233`, then `DB10231`. The older shipment has unknown age. Open `T501` for a packed-order reply or `T502` for a returned-order reply. Edit the text and click outside the field to apply it. **Copy current reply** copies the draft for pasting into the support channel. **Reset to original suggestion** restores the template. Drafts are per ticket for the current session.
2. **Benchmark Dashboard** reads the saved Part B results and grades. Compare cost, latency and quality, then inspect both recorded answers for Q5 to see why both lost a point.
3. **Brew Buddy** defaults to Optimized. With live credentials, choose a mode, enter a question and click **Generate answer**. The response shows token counts, end-to-end latency and a cost estimate at the benchmark model’s rates. Optimized mode also displays the selected KB entries. The top-right app menu offers light and dark themes across all three sections.

## Architecture and repository structure

| Path | Responsibility |
| --- | --- |
| `app.py`, `.streamlit/config.toml` | Navigation, live question form and themes |
| `brew_buddy/` | Starter baseline, BM25 retrieval, optimized answer path and shared Gemini provider |
| `brew_buddy/kb/`, `brew_buddy/eval/` | Knowledge entries, questions, expected answers, grades and supplementary retrieval evidence |
| `brew_buddy/compare.py`, `brew_buddy/dashboard.py` | Offline calculations and Streamlit presentation of the saved result JSONs |
| `support_tool/` | Generator, database initializer, search, flags, reply templates and scalability benchmark. `desk.py` presents the backend results. |
| `support_tool/data/` | Committed demo CSVs and scalability results. The SQLite snapshot is generated locally. |
| `tests/`, `ai-logs/` | Offline regression tests and development conversations |

## Part B — Brew Buddy

The starter baseline loads all 20 entries (five supplied, 15 added). The optimized version scores topic and body text with BM25, selecting up to three entries. This keeps retrieval local and makes the evidence for an answer inspectable. BM25 weights rarer terms more heavily and accounts for term frequency and entry length. The retriever normalizes selected English and Hinglish terms, expands recognized order-status requests and includes the policy within the three-entry limit for recognized medical intent. It can return fewer entries or none when the KB is valid. Both answer paths reject a missing or empty KB before making a provider request.

Both runs used the original customer question, the same prompt template, `gemini-3.5-flash-lite`, one candidate and default temperature. Only the supplied context changes between answer paths. Input and billable output counts come from Gemini response metadata. Output includes candidate and reported thinking tokens, each counted once. The local `answer()` timer starts before KB loading or retrieval and ends after response validation, so both measurements include preparation and the API call.

### Saved results on the same 15 questions

| Version | Avg input tokens | Avg billable output tokens | Estimated INR / 1,000 | Mean latency | Median latency | Good answers |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline | 949.07 | 46.40 | 37.20 | 3.558 s | 1.940 s | 14/15 |
| Optimized | 207.67 | 57.13 | 19.04 | 6.098 s | 6.200 s | 14/15 |

Input totaled 14,236 versus 3,115 tokens (−78.12%). Billable output rose from 696 to 857 (+23.13%), sometimes including greetings and closing offers. Combined tokens fell from 14,932 to 3,972 (−73.40%). Mean latency rose 71.39% and median latency rose 219.59%. Each version ran once at a different time on the free tier. The cause of the latency difference is unresolved. [Baseline answers and measurements](brew_buddy/results_baseline.json) · [Optimized answers and measurements](brew_buddy/results_optimized.json)

**Cost calculation.** The recorded December 4, 2026 assumptions are USD 0.30 per million input tokens, USD 2.50 per million billable output tokens and INR 92.84 per USD (early trading). [Gemini Developer API pricing](https://ai.google.dev/gemini-api/docs/pricing) · [Exchange-rate source](https://www.business-standard.com/finance/news/rupee-climbs-13-paise-to-92-84-against-us-dollar-ahead-of-rbi-policy-126120400164_1.html)

```text
USD per 1,000 = (avg input × 0.30 + avg billable output × 2.50) × 1,000 / 1,000,000
INR per 1,000 = USD per 1,000 × 92.84
Reduction (%) = 100 × (baseline cost − optimized cost) / baseline cost
```

Using unrounded averages gives USD 0.4007 versus 0.2051 per 1,000, or an estimated saving of INR 18.16 (48.81%). Output costs about 8.3 times as much per token as input and accounts for 28.95% versus 69.63% of the two estimates. These are standard paid-tier projections excluding taxes and infrastructure. The recorded runs used the free tier, with zero token charges.

**Manual grading.** All 30 saved answers were assessed against the same final per-question criteria. ChatGPT assisted the baseline review; I reviewed, completed and approved the final Good/Bad grades. A Good answer meets the criterion without a material error or prohibited advice. Understandable English is acceptable for a Hinglish question. The set includes two medical questions, an angry customer, three Hinglish questions, an off-topic request and a question with missing evidence. Both Q5 answers declined the IPL question but missed the required redirect to Daily Brew questions. The starter prompt asks for a support offer when the KB lacks an answer. The original grades stand. Equal scores establish the observed result on this set. [Questions](brew_buddy/eval/questions.txt) · [Criteria](brew_buddy/eval/expected.md) · [Grades and reasons](brew_buddy/eval/grading.md)

**Evaluation provenance.** Q6's M2 draft required both asking for the order number and offering a support handover; the committed criterion also permits tracking-email guidance and alternative support actions. Local modification timestamps are consistent with a change before the baseline run, but the durable record does not conclusively establish the exact timing. The final acceptance audit found that both saved Q6 answers satisfy the stricter original criterion, so the recorded grades and benchmark conclusions remain unchanged.

**Retrieval coverage.** A pass requires every necessary KB entry in the top three. Questions requiring no evidence are excluded. Development coverage moved from **12/13 to 13/13** after tuning. On supplementary wording written after the initial audit and kept separate from tuning, coverage was **5/9**. H1, H3, H4 and H7 missed evidence. H3 and H7 retrieved nothing. A fallback answer would be plausible for those two, but only retrieval was tested. [Supplementary protocol and all outcomes](brew_buddy/eval/heldout.md)

## Part C — Support operations and scalability

The committed snapshot has **1,000 orders for 223 customers** (129 packed, 207 shipped, 593 delivered, 71 returned) and **150 tickets from 111 customers** (56 open, 94 closed). There are 226 distinct phones across the tables and three open tickets without a matching order. The seeded generator preserves the assignment examples, uses numbered fictional customers and zero-prefixed demo phones, and prices the three catalog items at INR 540, 399 and 249. [Generator](support_tool/generate_data.py) · [Demo data](support_tool/data)

All timestamps are local IST to the second. At the fixed **December 4, 2026, noon IST (UTC+05:30)** reference, 18 shipped orders have a confirmed delay strictly over seven days, one has unknown age, and four customers have multiple open tickets. Packed orders and all four original orders have blank shipment dates. Generated shipment dates follow creation and fall at or before the reference time. Replies use the latest order, with a fallback for tickets without a matching order. Delay flags examine all shipments, including older ones.

SQLite stores identifiers and PIN codes as text, totals in integer rupees and blank shipment, courier and AWB values as NULL. Order and ticket IDs are primary keys. Composite indexes support ordered customer histories, shipment flags and open-ticket counts. A partial unique index covers known AWBs. On the demo snapshot SQLite used the ticket-status/phone covering index for repeated open tickets, indexed latest-order lookups for replies and a temporary B-tree to sort the resulting ticket list. [Schema](support_tool/database.py) · [Queries](support_tool/search.py) · [Replies](support_tool/replies.py)

### Search performance at one lakh orders

A local, single-process, warm-cache run on December 4, 2026 used **100,000 synthetic orders, 15,387 customers** and seed `20261204`. Configuration A retained every index. Configuration B removed only `orders_customer_created_idx` and the partial unique `orders_awb_idx`. Both kept the order and ticket primary-key indexes, `orders_status_shipped_idx` and `tickets_status_customer_idx`.

| Search | A mean / median / P95 (ms) | B mean / median / P95 (ms) | Median speedup (B/A) | Median latency reduction |
| --- | ---: | ---: | ---: | ---: |
| Phone | 0.404 / 0.400 / 0.546 | 17.831 / 17.356 / 19.774 | 43.39× | 97.70% |
| Order ID | 0.416 / 0.394 / 0.599 | 19.137 / 18.304 / 24.178 | 46.47× | 97.85% |
| AWB | 0.408 / 0.416 / 0.570 | 27.302 / 27.792 / 34.667 | 66.80× | 98.50% |

The customer index seeks directly to a phone’s orders in descending creation-time and order-ID order. Without it, all three searches scan orders and sort the history. For order ID, the primary key resolves the phone in both configurations. For AWB, removing the partial index also adds a scan to find the phone.

A seeded sample of 100 customers with AWBs spanned histories of 1–12 orders. All 300 identifiers returned identical ordered histories in A and B. Each used one persistent connection, 100 warm-ups and 100 measured lookups per search and configuration (600 measured total). The first configuration alternated per pair. Timing included normalization, SQL, any sort and fetching every row. Generation, import, index creation, connection opening and warm-up preceded timing. P95 uses nearest rank. Speedups use unrounded medians. The run used Python 3.13.4, SQLite 3.49.1 and 64-bit Windows 11 build 26300 on an Intel processor with 12 logical CPUs, with a writable `TMPDIR` for temporary databases. [Saved results, environment and query plans](support_tool/data/benchmark_results.json)

## Testing and reproducibility

Run from the repository root in the activated environment:

```sh
python -m pytest -q
python -m brew_buddy.compare
```

The suite covers provider validation with mocks, retrieval, comparison, CSV generation, SQLite operations, benchmark mechanics and Streamlit navigation. The comparison reads both saved runs, validates nonblank answers against the canonical question order and checks the grading table. Invalid evidence is rejected rather than displayed as a fully graded comparison. Neither command requires credentials.

**Verification history.** M7's isolated Windows 11 installation using Python 3.13.4 and cached dependencies passed 157 offline tests in 11.68 seconds. The subsequent acceptance audit passed 157 in 22.89 seconds. After targeted release corrections, Codex reported **168 offline tests passing in 10.94 seconds** on Windows 11 with Python 3.13.4, including 94 targeted retrieval, comparison and Streamlit tests. No live Gemini calls were made during these checks. Python 3.11+ is the intended compatibility range; other Python versions, Linux/macOS execution and cold-install duration were not independently verified in those checks. The saved live benchmark measurements predate the defensive release corrections.

To reproduce the demo data separately, write to a separate output directory from the repository root. The generator defaults to seed `20261204`:

```sh
python -m support_tool.generate_data --output-dir demo-check
python -m support_tool.database --data-dir demo-check --database demo-check/support.sqlite3
```

To repeat the **optional offline** scalability measurement, `python -m support_tool.benchmark --orders 100000 --seed 20261204 --repetitions 100` writes results to stdout and cleans up its temporary data. New live Part B runs require explicit approval because the runner for each version calls Gemini 15 times and overwrites its saved JSON. [Engineering instructions](AGENTS.md)

## Design decisions and limitations

- The 20-entry KB makes local lexical ranking inexpensive to operate. English and Romanized Hindi phrasing can still defeat it, and medical-policy inclusion depends on recognized intent. The small evaluation and default-temperature generations limit generalization to other questions or a larger KB.
- Shipment age uses a known dispatch time and an explicit `as_of`. Offset-aware inputs are converted to IST and naive inputs are interpreted as IST. Preserving missing dates keeps uncertain shipments visible without raising false delay flags.
- SQLite suits this local snapshot. The benchmark covers successful reads under the specified workload. Cold caches, concurrent traffic, writes, larger result sets and Streamlit rendering can change response times. Session-only drafts and a local operator interface limit production use.

## Dubai expansion proposal

Keep one application and select a market configuration for India or the UAE. Each would own its approved catalog prices (INR or AED), delivery and return policies, supported languages and timezone. Give shared brewing and product facts stable IDs, and tag translations and market-specific entries with language and market. Filter retrieval to that market plus shared facts before ranking, with English and Arabic entries for Dubai and reviewed fallback text for missing policies. Normalize phones using the selected country code (+91 or +971), store timestamped events in UTC and display them in `Asia/Kolkata` or `Asia/Dubai`. Maintain separate evaluation sets for each market, including Arabic wording and checks against cross-market policy leakage. This is a proposed extension.

## What I would improve with another week

1. **Freeze a larger, independently authored English and Hinglish evaluation set**, including indirect order queries and medical paraphrases. Score evidence coverage and answer quality separately. Evaluate the existing BM25 implementation and a proposed hybrid lexical-semantic retriever on the same evaluation set, keeping development and final validation separate. This addresses the limitations exposed by the current 5/9 supplementary retrieval result.
2. **Repeat paired latency measurements** under comparable conditions, alternating run order and separating retrieval from API timing. Then test shorter answers against the same grading criteria. Output now contributes nearly 70% of the optimized token-cost estimate.
3. **Exercise SQLite with cold caches, concurrent readers and writes**, measuring tail latency and result sizes. This would show where the local warm-cache results cease to predict operator wait time.
4. **Make support drafts durable and attributable** with authenticated agents, per-ticket draft storage and an edit audit trail before using the desk in a shared support operation.

## AI-assisted development

The engineering instructions document how to run and maintain the repository. The development notes link mistakes, review feedback, corrections and a human decision to the corresponding session evidence. [AGENTS.md](AGENTS.md) · [AI_NOTES.md](AI_NOTES.md) · [Session exports](ai-logs/)
