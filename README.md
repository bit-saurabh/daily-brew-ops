# Daily Brew Ops

From the repository root, set up a Python 3.11+ virtual environment and install the dependencies, including Streamlit. The commands below use Windows Command Prompt.

```cmd
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
```

These commands prepare the support snapshot on a fresh checkout.

```cmd
python -m support_tool.generate_data
python -m support_tool.database
```

If the demo CSVs are already present, only the database initializer is needed. It replaces the local snapshot when run explicitly. The app reads the existing database on each Support Desk rerun.

Launch the app from the same directory.

```cmd
python -m streamlit run app.py
```

- **Support Desk** opens by default and works offline. It shows order and ticket totals, customer order history, open tickets, and operational flags. All timestamps are IST. The fixed demo reference time is **December 4, 2026, 12:00 PM IST (UTC+05:30)**.
- **Benchmark Dashboard** works offline. It reads the saved Part B results and manual grades, compares token use, latency and estimated paid-tier costs, and shows the recorded answers by question.
- **Brew Buddy** defaults to Optimized mode. For live answers, copy `.env.example` to `.env` at the repository root, set `GEMINI_API_KEY`, and set `GEMINI_MODEL` (the benchmark used `gemini-3.5-flash-lite`). A Gemini request happens only when you click **Generate answer** with a nonempty question. The response shows token usage, end-to-end latency and an estimate at the benchmark model's standard paid-tier rates.

Search for Asha using `9876500011`, `DB10231`, or `DL883201`. Each lookup shows `DB10233` first and `DB10231` second. The shipment age for `DB10231` is unknown. Select ticket `T501` for the packed-order suggestion or `T502` for the returned-order suggestion. Edit the reply in the text area and click outside it to apply the changes. Drafts are kept separately for each ticket within the session. Use **Copy current reply** to copy the applied draft, or **Reset to original suggestion** to restore the backend's suggestion. The copied text can be pasted into your support channel.

# Part B — Brew Buddy

## Architecture

- **Baseline** loads all 20 knowledge base entries for each request and inserts them into the system prompt.
- **Optimized** ranks entries with BM25 and inserts at most three. BM25 scores lexical matches between the question and each entry's topic and body. Rarer matching terms carry more weight, with adjustments for term frequency and document length. The retriever normalizes selected English and Hinglish variants, expands recognized order-status queries, and can include the medical policy within the three-entry limit when it recognizes medical intent. It can return fewer entries when few or no entries match. Order-status expansion was added after a development-set retrieval miss. In the saved run, optimized answers sometimes added greetings and closing offers, and their billable output token count was higher overall.
- Both versions use `gemini-3.5-flash-lite`, the same system prompt template, and the same Gemini API configuration. They send the original question and request one candidate. Both use the model's default temperature and leave other generation settings at their defaults. The knowledge base text inserted into the prompt is the main difference.

## Setup and execution

From the repository root with Python 3.11 or later, run these commands in Windows Command Prompt.

```cmd
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m brew_buddy.compare
.venv\Scripts\python.exe -m pytest -q
```

The comparison and test suite run offline. The comparison reads the two saved benchmark JSON files and the manual grading table. It displays the measured results and exits with status 1 if grading is incomplete.

To run a new live benchmark, copy `.env.example` to `.env`, fill in `GEMINI_API_KEY`, and set `GEMINI_MODEL=gemini-3.5-flash-lite`. Each command calls Gemini for the 15 questions in `brew_buddy/eval/questions.txt` and overwrites its corresponding benchmark JSON file.

```cmd
.venv\Scripts\python.exe -m brew_buddy.baseline
.venv\Scripts\python.exe -m brew_buddy.optimized
```

## Benchmark comparison

Each implementation answered the same 15 questions in the same order. Token counts come from Gemini response metadata. Billable output includes candidate and thinking tokens, with each counted once. Latency measures end-to-end time inside `answer()`, from before KB loading or retrieval through response validation. Starting the timer before KB loading or retrieval is an intentional change from the starter that gives both versions the same measurement scope.

| Metric | Baseline | Optimized | Change vs. baseline |
| --- | ---: | ---: | ---: |
| Total input tokens | 14,236 | 3,115 | −78.12% |
| Average input tokens per query | 949.07 | 207.67 | −78.12% |
| Total billable output tokens | 696 | 857 | +23.13% |
| Average billable output tokens per query | 46.40 | 57.13 | +23.13% |
| Total tokens (input + output) | 14,932 | 3,972 | −73.40% |
| Mean end-to-end latency | 3.558 s | 6.098 s | +71.39% |
| Median end-to-end latency | 1.940 s | 6.200 s | +219.59% |
| Estimated paid-tier cost per 1,000 queries (USD) | $0.4007 | $0.2051 | −48.81% |
| Estimated paid-tier cost per 1,000 queries (INR) | ₹37.20 | ₹19.04 | −48.81% |

At standard paid-tier rates, the lower input charges outweighed the higher output charges, yielding an estimated cost reduction of 48.81%. The absolute saving was about INR 18 per 1,000 questions (₹37.20 − ₹19.04 = ₹18.16 using the displayed estimates). Billable output tokens rose 23.13% and cost about 8.3 times as much per token as input (2.50 ÷ 0.30). Output accounted for 28.95% of the baseline's estimated cost and 69.63% of the optimized version's estimated cost.

Mean latency rose from 3.558 s to 6.098 s, and median latency rose from 1.940 s to 6.200 s. Each version ran once on the free tier at a different time, and per-question latency did not consistently track token counts. The cause remains unresolved, and the latency comparison describes these runs only.

## Cost estimate

The pricing assumptions for `gemini-3.5-flash-lite` are USD 0.30 per million input tokens and USD 2.50 per million output tokens including thinking. The standard rates were checked on December 4, 2026. [Gemini Developer API pricing](https://ai.google.dev/gemini-api/docs/pricing)

The exchange rate is INR 92.84 per USD, reported in early trading and checked on December 4, 2026. [Business Standard exchange rate report](https://www.business-standard.com/finance/news/rupee-climbs-13-paise-to-92-84-against-us-dollar-ahead-of-rbi-policy-126120400164_1.html)

```text
USD per 1,000 queries = ((avg input tokens × 0.30 + avg billable output tokens × 2.50) / 1,000,000) × 1,000
INR per 1,000 queries = USD per 1,000 queries × 92.84
Cost reduction (%) = (baseline cost − optimized cost) / baseline cost × 100
```

The calculation uses unrounded averages and rounds only for display. The estimates cover standard paid-tier token charges and exclude taxes and infrastructure. Gemini lists zero token charges for qualifying free-tier usage. [Gemini Developer API pricing](https://ai.google.dev/gemini-api/docs/pricing)

## Manual grading and retrieval coverage

All 30 answers were graded manually using the same per-question rules for both versions. The criteria in `brew_buddy/eval/expected.md` were written before any of these model answers were generated. An answer is **Good** if it meets the criterion without material factual errors or prohibited advice. It is **Bad** if it omits required information, makes a material error, or violates a restriction. Understandable English is acceptable for Hinglish questions. Results are recorded in `brew_buddy/eval/grading.md`.

| Version | Good answers (out of 15) |
| --- | ---: |
| Baseline | 14 |
| Optimized | 14 |

Q5, the IPL question, was graded **Bad** for both versions because both answers missed the criterion to offer help with Daily Brew questions. The unchanged starter prompt only tells the assistant to say it is “not sure” and offer support when the KB lacks an answer. The strict grade was kept, and the prompt and criterion stayed as written after the answers were reviewed.

With one run per version at the model's default temperature, 14/15 vs. 14/15 means **no quality drop observed on these 15 questions**. Matching counts leave open differences in individual answer quality.

- **Development set.** Complete evidence retrieval was **12/13** on the first pass and **13/13** after fixes. A question passed when every required KB entry appeared among the at most three results. The two questions with no required evidence were excluded. Some normalization rules were made after reviewing these questions, so the figures describe performance on questions used to tune the retriever.
- **Supplementary set.** Complete evidence retrieval was **5/9** in `brew_buddy/eval/heldout.md`. The questions were written after reviewing the initial development results and before running retrieval on them. They were kept separate from tuning. H1, H3, H4, and H7 failed, and H8 had no required evidence and was excluded. The **5/9** is the better estimate of complete evidence retrieval on new wording.

**Inference.** Retrieval returned no entries for H3 and H7, so Gemini would receive an empty KB. Under the shared prompt, it would probably say it is unsure and offer support. This remains an inference because the supplementary queries were never sent to Gemini.

## Limitations

- Each implementation has one live benchmark run. Both use the model's default temperature, so answer wording and output token counts can vary across runs.
- End-to-end timing captures API latency variability and local overhead together. The runs do not isolate their contributions.
- The knowledge base has 20 entries, which limits what the measurements establish about larger-scale cost savings. Any projection to a larger KB is an extrapolation.
- Lexical BM25 can miss Hinglish spelling variants and semantic paraphrases. Medical-policy inclusion depends on recognizing medical intent.
- Some normalization and retrieval rules were influenced by the development questions. The supplementary validation results remain the first-pass measurements, with no further tuning based on those results.

# Part C — Support operations backend

## Run the demo

From the repository root, run these commands with Python 3.11 or later. On Windows, `.venv\Scripts\python.exe` can be used in place of `python`.

```cmd
python -m support_tool.generate_data
python -m support_tool.database
```

The generator writes `support_tool/data/orders.csv` and `support_tool/data/tickets.csv`. The initializer replaces the demo data in `support_tool/data/support.sqlite3` in one transaction. Ordinary lookups use the existing database. The initializer accepts `--database` and `--data-dir` for a separate snapshot.

## Data and shipment timing

The generator uses seed `20261204` and the fixed demo time **December 4, 2026, 12:00 PM IST (UTC+05:30)**. CSV and SQLite timestamps use offset-free ISO 8601 local IST to the second. Shipment-age calculations take an explicit `as_of`. Offset-aware datetimes are converted to IST, and offset-free datetimes are interpreted as IST.

The supplied orders and tickets come first, and their customer histories are preserved. Generated customers use fictional numbered names and zero-prefixed demo phone numbers. Orders use Indian PIN codes and courier names. Totals use integer rupees and the catalog prices of ₹540 for a Cold Brew 6-pack, ₹399 for Beans 250g, and ₹249 for Instant Coffee. The generated cases include older delayed orders followed by newer packed orders, different open-ticket counts, and tickets without orders.

`shipped_at` is appended to `orders.csv`. Synthetic shipment timestamps fall after order creation and at or before the demo reference time. Packed orders and all four original orders have blank shipment timestamps. An active delay requires status `shipped`, a known `shipped_at`, and an age **strictly greater than seven days**. `DB10231` is reported separately because its shipment date is unknown. Open-ticket replies use the latest order in the snapshot and use `as_of` to assess its shipment age.

The initialized snapshot contains **1,000 orders** for **223 customers** (129 packed, 207 shipped, 593 delivered, 71 returned) and **150 tickets** from **111 customers** (56 open, 94 closed). There are **226 distinct phone numbers** across both tables and **3 open tickets without a matching order**. At the demo timestamp, there are **18 confirmed delayed shipments**, **1 shipped order of unknown age**, and **4 customers with multiple open tickets**.

## SQLite schema and query plans

- `orders` stores the order ID, customer phone and name, creation and shipment timestamps, status, courier, AWB, PIN code, items, and integer total. `order_id` is the primary key. A partial unique index covers nonempty AWBs. Composite indexes cover `(customer_phone, created_at DESC, order_id DESC)` and `(status, shipped_at, order_id)`.
- `tickets` stores the ticket ID, customer phone, timestamp, channel, message, and status. `ticket_id` is the primary key. The `(status, customer_phone)` index supports filtering and grouping open tickets. Tickets can exist for a phone with no order. Identifiers, phone numbers, and PIN codes are stored as text. Blank courier, AWB, and shipment fields become SQL `NULL`.

On the demo data with SQLite 3.49.1, `EXPLAIN QUERY PLAN` showed that phone lookups use the customer-and-date index. Order-ID and AWB lookups resolve the customer through the primary key and partial AWB index, respectively, then use the same customer index to read the history in order. Both shipment flags use the status-and-shipment-date index. Multiple-open-ticket counts use a covering index on ticket status and customer phone. The open-ticket reply query uses indexed latest-order lookups and a temporary B-tree to sort the resulting tickets by creation time and ID.

## SQLite scalability at 100,000 orders

On December 4, 2026, a local warm-cache run measured the three production searches on **100,000 orders for 15,387 fictional customers** using seed `20261204`. A seeded sample of 100 customers with at least one AWB covered histories of 1–12 orders. All 300 search identifiers returned identical histories in the same order across the two configurations.

| Search | A mean / median / P95 (ms) | B mean / median / P95 (ms) | Median speedup (B ÷ A) | Median latency reduction |
| --- | ---: | ---: | ---: | ---: |
| Phone | 0.404 / 0.400 / 0.546 | 17.831 / 17.356 / 19.774 | 43.39× | 97.70% |
| Order ID | 0.416 / 0.394 / 0.599 | 19.137 / 18.304 / 24.178 | 46.47× | 97.85% |
| AWB | 0.408 / 0.416 / 0.570 | 27.302 / 27.792 / 34.667 | 66.80× | 98.50% |

Both temporary databases start with the same records and schema. **A** keeps every index. **B** removes only `orders_customer_created_idx` and the partial unique `orders_awb_idx`. Both retain `orders_status_shipped_idx`, `tickets_status_customer_idx`, and the primary-key indexes `sqlite_autoindex_orders_1` and `sqlite_autoindex_tickets_1`.

- **Phone.** In A, `orders_customer_created_idx` seeks to the matching phone range and supplies the requested `created_at DESC, order_id DESC` order. In B, SQLite scans `orders` for the phone and sorts matches using a temporary B-tree.
- **Order ID.** Both plans seek directly to the order through `sqlite_autoindex_orders_1` to resolve its phone. A then uses the customer-history index. B still has to scan `orders` for that customer's full history and sort it with a temporary B-tree.
- **AWB.** A seeks through the partial `orders_awb_idx` to resolve the phone, then uses the customer-history index. B scans `orders` to resolve the AWB and performs another scan for the customer history, followed by a temporary B-tree sort.

Run from the repository root with Python 3.11 or later. The command without options prints JSON to stdout. Use `--orders`, `--seed`, and `--repetitions` to change the workload.

```cmd
python -m support_tool.benchmark --orders 100000 --seed 20261204 --repetitions 100 --output support_tool/data/benchmark_results.json
```

The run used Python 3.13.4 and SQLite 3.49.1 on Windows 11 (build 26300) with a 64-bit Intel processor and 12 logical CPUs. The Windows sandbox denied access to its default temp directory, so the run used a writable workspace directory via `TMPDIR`. The benchmark cleans up its temporary CSVs and SQLite databases. Each search used one persistent connection per configuration and warmed both with the same 100 lookups before recording 100 more per configuration, alternating which configuration ran first. The timer includes identifier normalization, SQL execution, and fetching the full history. Dataset generation, CSV loading, index construction, and opening connections happen before timing. P95 uses nearest rank, the sample at one-based position `ceil(0.95 × n)` after sorting. Speedups and reductions use medians before rounding. [Full results and raw query plans](support_tool/data/benchmark_results.json).

Indexed lookups generally seek to relevant keys. Total query time also depends on how many orders are returned, sorting, storage, hardware, and workload. This run covers successful synthetic lookups in one process with warmed caches. It does not measure cold-cache behavior, concurrent traffic, writes, or Streamlit rendering, and it does not guarantee production performance.
