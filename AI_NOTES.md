# AI Development Notes

## 1. AI-Assisted Development Approach

I used Codex as my primary coding agent and ChatGPT for technical guidance, implementation planning, and reviewing engineering decisions.

My development workflow consists of:

1. Defining requirements and implementation milestones.
2. Providing instructions to Codex.
3. Reviewing the generated implementation.
4. Running tests and verifying actual results.
5. Identifying issues and requesting targeted corrections.
6. Understanding the implementation before proceeding.

I chose an incremental development approach rather than generating the entire project in a single prompt.

## 2. AI Mistakes and Corrections

### Issue 1: Working Directory Dependency

**Milestone:** 1 — Baseline Implementation

**Problem:**

Codex implemented package-style imports to support module execution from the repository root. However, the baseline retained relative paths for loading the knowledge base, reading evaluation questions, and saving benchmark results.

Consequently, the imports supported execution from the repository root, but the file paths did not.

**How I identified it:**

During the implementation review, I questioned the package structure and whether the baseline could execute correctly from different working directories. Codex confirmed the relative path limitation.

**Proposed correction:**

Resolve file paths relative to the location of baseline.py using pathlib and __file__, rather than relying on the terminal's current working directory.

**Correction:**

I instructed Codex to resolve the knowledge base, evaluation questions, and benchmark output paths relative to baseline.py using pathlib and __file__.

**Verification:**

Codex reported that the corrected baseline supports execution from both the repository root and the brew_buddy directory. The updated offline test suite passed all 22 tests. Full baseline execution is pending creation of the evaluation dataset.

**Status:** Fixed; full baseline verification pending.


**What I learned:**

Python module imports and filesystem path resolution are separate concerns. Successful imports do not guarantee that a script can locate its required files.

### Issue 2: Incomplete LLM Responses Treated as Successful

**Milestone:** 1 — Gemini API Integration

**Problem:**

The initial Gemini provider validated response text and token usage but did not check the candidate's finish reason. A truncated response could therefore be accepted as a complete answer.

**How I identified it:**

During a structured AI-assisted code review, I asked Codex to identify limitations and missing edge cases in its own implementation. Codex identified the missing finish-reason validation.

**Proposed correction:**

Validate the candidate's finish reason and explicitly handle incomplete or unsuccessful responses. Add mocked tests to verify this behavior.

**Correction:**

I requested finish-reason validation in the Gemini provider. The updated implementation requires a STOP finish reason and raises an explicit error for truncated responses, unsuccessful generation, or missing completion metadata.

**Verification:**

Codex added mocked tests covering unsuccessful completion scenarios. The updated offline test suite reported 22 passing tests.

**Status:** Fixed and tested offline.

**What I learned:**

A successful API request does not necessarily mean that the generated response is complete or suitable for the application.

### Issue 3: Incomplete Latency Measurement

**Milestone:** 1 — Benchmarking Preparation

**Problem:**

While standardizing latency measurements, Codex moved the benchmark timing to the provider's API request. This excluded knowledge base loading, prompt construction, client initialization, and future retrieval overhead.

**How I identified it:**

I reviewed Codex's implementation report and noticed that the proposed optimized assistant would reuse API-only latency. This would hide the processing overhead introduced by BM25 retrieval.

**Correction requested:**

Measure end-to-end answer latency in both the baseline and optimized implementations using the same measurement boundaries. Retain API-only latency separately for diagnostic purposes.

**Correction:**

I instructed Codex to move latency measurement back into the baseline's answer() function and use time.perf_counter().

The timer now starts before knowledge base loading and includes prompt construction, client initialization, the API request, and response validation.

I decided that the optimized implementation must use equivalent timing boundaries, including retrieval overhead. API-only latency remains available separately for diagnostic purposes.

**Verification:**

Codex updated the automated test to verify the timing order and the reported latency_s value. All 22 offline tests passed in 1.56 seconds, as reported by Codex.

**Status:** Fixed and tested offline. Full benchmark verification pending.

**What I learned:**

Performance comparisons must use consistent measurement boundaries and account for the overhead introduced by an optimization.

### Issue 4: Insufficient Difficulty in Hinglish Evaluation Questions

**Milestone:** 2 — Knowledge Base and Evaluation Dataset

**Problem:**

The initial Hinglish questions generated by Codex contained several English keywords, such as "instant coffee", "caffeine", "beans", and "discount". These could make keyword-based retrieval easier without adequately testing queries written predominantly in Hindi using Roman script.

**How I identified it:**

While reviewing the 15 evaluation questions, I noticed that the existing Hinglish questions did not sufficiently challenge BM25's ability to retrieve relevant English knowledge entries from predominantly Hindi queries.

**Correction requested:**

Replace question 4 with:

"Bottle khol li thi, aadhi pi li. Baaki kahan rakhun aur kitne din mein khatam karun?"

Update the corresponding evaluation criterion to require refrigeration at 2–6°C, consumption within 7 days of opening, and an answer understandable to a Hinglish speaker.

The knowledge base remains unchanged.

**Reasoning:**

Real customers may express their questions without using the exact English terminology present in the knowledge base. The evaluation should reflect this behaviour rather than favouring keyword-based retrieval.

This change was requested before benchmarking to avoid biasing the evaluation based on observed results.

**Verification:**

Reviewed the diff provided by Codex and confirmed that only
question 4 and its corresponding scoring criterion were changed.
The knowledge base remains unchanged.

The change was made before any benchmark execution.

**Status:** Implemented; benchmark verification pending.

**What I learned:**

Evaluation datasets should test realistic language variations, not merely whether an algorithm can match obvious keywords. BM25 primarily relies on lexical matching, which can limit its effectiveness with multilingual and paraphrased queries.
### Issue 5: Evaluation-Driven Retrieval Normalization

**Milestone:** 3 — Retrieval Optimization

**Problem:**

The initial BM25 implementation achieved complete evidence retrieval for 12 out of 13 benchmark questions with required knowledge entries.

However, a read-only audit confirmed that several normalization mappings were influenced by the official evaluation questions. Examples include "khol" to "open" for Q4 and "ground" to "grind" for Q1.

**How I identified it:**

I reviewed the retrieval implementation report and requested an audit of the origin of the normalization mappings. Codex confirmed that the mappings were influenced by the benchmark questions and initial retrieval failures.

**Decision:**

Retain legitimate domain-specific vocabulary mappings, but report the 12/13 result as development-set retrieval coverage rather than independent validation performance.

Create and freeze supplementary validation questions that are not used to design further retrieval rules.

**Verification:**

The audit confirmed that the original knowledge base, evaluation questions, scoring criteria and baseline results remain unchanged. Supplementary validation questions have been created but have not yet been executed.

**What I learned:**

Improving retrieval against a known evaluation dataset can produce optimistic performance estimates. Development-set results and supplementary validation results must be reported separately.

**Status:** Documented; supplementary validation pending.

### Issue 6: To Be Documented

Reserved for a genuine issue identified during subsequent development.

## 3. Independent Engineering Decision

### Decision 1: Use the Model's Default Temperature

**AI suggestion:**

Codex explicitly configured the Gemini model with a temperature of 1.0 to maintain consistent generation settings.

**My decision:**

I requested removal of the hardcoded temperature and decided to use the selected model's default generation settings.

**Reasoning:**

The initial temperature selection was not supported by model-specific testing. Hardcoding it introduced an unnecessary assumption and could reduce compatibility with other Gemini models.

For a fair benchmark, both the baseline and optimized assistant should use the same model and generation configuration.

**Trade-off:**

Using the model's default temperature does not guarantee deterministic responses. However, it avoids imposing an unverified setting.

**Status:** Correction requested; verification pending.

## 4. Development Verification Log

### Final Milestone 1 Verification

Date: 3 December 2026

- Offline tests: 22 passed in 0.88 seconds.
- Manual Gemini API smoke test: Passed.
- Model: gemini-3.5-flash-lite.
- Input tokens: 10.
- Billable output tokens: 2.
- Thinking tokens: Not reported by the API.
- API request latency: 0.832 seconds.
- Confirmed .env and .venv are ignored by Git.
- Verified .env.example contains no API credentials.

All Milestone 1 corrections passed offline testing.
Full baseline benchmarking is pending the evaluation dataset.

## 5. AI Session Logs

The AI session transcripts associated with project development will be maintained in the ai-logs/ directory.

This document will be updated as implementation, testing, and code review progress.

## 6. Milestones 6 and 6.1 Review

### Issue 6: Initial UI Design and Readability

**Milestone:** 6.1 — Streamlit UI Refinement

**Problem:**

The initial AI-generated Streamlit interface was functional, with inconsistent typography, a dominant beige and brown palette, dense tables, and small chart labels.

**How I identified it:**

Manual browser use and PDF exports of all three application sections revealed the readability and consistency issues.

**Correction:**

The refinement standardized typography with bundled Source Sans, introduced neutral light and dark themes with teal accents, improved table readability, aligned the overview metrics, and redesigned the benchmark charts for clearer comparison.

**Verification:**

All 143 offline tests passed after the refinement. All three application sections were visually checked in Chrome in both themes.

**Status:** Fixed and verified.

**What I learned:**

Browser and print review can reveal readability problems that functional tests do not cover.

### Issue 7: Stale Chart Tooltip During Printing

**Milestone:** 6.1 — Streamlit UI Refinement

**Problem:**

PDF exports of unrelated application sections included stray chart metric names, numerical values, and series labels.

**How I identified it:**

I supplied the PDF exports for review. Codex found the stray text and reproduced it in Chrome by hovering over a benchmark bar and navigating to another section. A stale Vega tooltip remained in the accessibility tree and appeared in print preview.

**Correction:**

The revised charts remove the floating tooltip and retain the exact numerical values in the benchmark table.

**Verification:**

A subsequent Chrome print check confirmed that the stray text was absent.

**Status:** Fixed and verified in Chrome.

### Decision 2: Do Not Assume Missing Shipment Dates

**AI suggestion:**

An earlier AI suggestion proposed using created_at + 1 day as the assumed shipment timestamp for the original sample orders.

**Human-approved decision:**

I approved keeping the original shipment timestamps unknown. Synthetic orders have explicitly generated shipment timestamps where applicable.

**Reasoning:**

Order creation time does not establish when an order was shipped. An inferred date could incorrectly flag an order as delayed. Preserving unknown values protects data integrity and makes incomplete operational information visible.

**Verification:**

DB10231 is displayed separately as a shipped order with unknown shipment age. The offline tests verify that it is excluded from confirmed delayed shipments.

**Status:** Implemented and verified offline.
