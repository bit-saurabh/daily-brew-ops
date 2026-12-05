# AI Development Notes

## 1. AI-Assisted Development Approach

I used Codex as my primary coding agent and ChatGPT for technical guidance, implementation planning, and reviewing engineering decisions.

My development workflow consists of:

1. Defining requirements and implementation milestones.
2. Providing instructions to Codex.
3. Reviewing the generated implementation.
4. Running tests and verifying actual results.
5. Identifying issues and requesting targeted corrections.
6. Reviewing implementation behavior and test evidence before proceeding.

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

Codex reported that the corrected baseline supports execution from both the repository root and the brew_buddy directory. The updated offline test suite passed all 22 tests. A later manual baseline run produced all 15 saved answers. The final audit verified both supported working-directory paths with mocked calls.

**Status:** Fixed; offline checks and subsequent baseline execution completed.

**Evidence:** [M1 review](ai-logs/milestone-01-codex.md#L183-L329) · [Baseline test](tests/test_baseline.py) · [Manual run](ai-logs/milestone-02-codex.md#L1372-L1386)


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

**Evidence:** [M1 review and correction](ai-logs/milestone-01-codex.md#L269-L333) · [Provider tests](tests/test_llm_provider.py)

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

**Status:** Fixed; both saved benchmarks use the documented timing boundary.

**Evidence:** [M1 timing exchange](ai-logs/milestone-01-codex.md#L329-L384) · [Baseline tests](tests/test_baseline.py) · [Optimized tests](tests/test_optimized.py)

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

The displayed M2 diff changed Q4 and its corresponding criterion before the recorded baseline run. The KB remained unchanged. The final audit separately found a Q6 criterion discrepancy: local timestamps support a pre-run edit, but its timing is not conclusively established by the durable record. Both saved Q6 answers satisfy the stricter original criterion; grades and artifacts remain unchanged.

**Status:** Implemented; both saved Q4 answers were graded Good.

**Evidence:** [M2 review](ai-logs/milestone-02-codex.md#L1268-L1369) · [Criteria](brew_buddy/eval/expected.md) · [Grading](brew_buddy/eval/grading.md)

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

The M3 audit found that the existing KB, benchmark questions, committed criteria and baseline results remained unchanged during retrieval tuning. Supplementary questions were created and frozen before the final tuning changes; their first-pass results are recorded below.

**What I learned:**

Improving retrieval against a known evaluation dataset can produce optimistic performance estimates. Development-set results and supplementary validation results must be reported separately.

**Historical status:** The initial audit preceded the supplementary run.

**Supplementary validation results:**

After implementing general order-status query expansion and guaranteed medical-policy inclusion for recognized medical enquiries, development-set retrieval coverage improved from 12/13 to 13/13.

However, the frozen implementation achieved only 5/9 (55.56%) complete evidence retrieval on supplementary validation questions.

The missed queries involved Romanized Hindi spelling variations, unfamiliar delivery-related paraphrases and vocabulary mismatches between customer questions and knowledge entries.

**Recorded engineering decision:**

The chosen approach was not to introduce additional mappings based on the supplementary validation failures. Doing so would compromise the usefulness of these questions as an additional generalization check.

The first-pass results were preserved, including the limitations of BM25.

Given the assignment scope and deadline, I prioritized completing the remaining mandatory functionality rather than repeatedly tuning retrieval against small evaluation datasets.

**Future improvement:**

Evaluate multilingual semantic embeddings or hybrid BM25 and semantic retrieval using a larger, independent test dataset.

**Verification:**

- Development-set retrieval: 13/13.
- Supplementary retrieval: 5/9.
- Offline tests: 56 passed.
- Evaluated implementation commit: 706ee7c.
- The KB and committed benchmark criteria remained unchanged during M3 tuning.

**Status:** Verified and documented. Retrieval implementation frozen.

**Evidence:** [M3 audit](ai-logs/milestone-03-codex.md#L2199-L2255) · [Supplementary results](brew_buddy/eval/heldout.md)

### Issue 6: Initial Interface Readability

**Milestone:** 6.1 — UI refinement

**Problem:** The initial Streamlit interface was functional, but typography, palette, table density and chart labels made it harder to read.

**Detection:** I reviewed the interface and supplied PDF exports. The AI-assisted review identified readability concerns.

**Correction:** Codex standardized typography, introduced neutral light and dark themes with teal accents, aligned metrics and improved table and chart presentation.

**Verification:** Codex reported Chrome checks in both themes and 143 passing offline tests at this milestone. The final acceptance audit repeated focused browser verification.

**What I learned:** Functional tests do not replace visual inspection.

**Status:** Fixed and verified in the reported browser checks.

**Evidence:** [M6.1 review and verification](ai-logs/milestone-06-codex.md#L392-L652)

### Issue 7: Stale Chart Tooltip in Printed Pages

**Milestone:** 6.1 — UI refinement

**Problem:** Unexpected benchmark labels appeared in PDF exports of unrelated application sections.

**Detection:** I supplied PDF exports. The AI-assisted review flagged the unexpected text, and Codex reproduced the hover, navigation and print-preview sequence in Chrome.

**Correction:** Codex removed the floating Vega tooltip while retaining exact values in the benchmark table.

**Verification:** The M6.1 print check and later acceptance-audit print check reported that the stale text did not reappear.

**What I learned:** Browser navigation and print rendering can expose state-related defects that ordinary tests miss.

**Status:** Fixed.

**Evidence:** [M6.1 reproduction and print check](ai-logs/milestone-06-codex.md#L602-L650)

### Final acceptance-audit discoveries

The independent Codex audit identified two additional robustness defects. I authorized targeted corrections following the AI-assisted review.

- **Missing or empty KB:** Both answer paths previously permitted a provider call when the KB was unavailable. The correction rejects missing or empty KB content before generation while preserving valid zero-match retrieval. Mocked tests verify zero provider calls.
- **Incomplete benchmark evidence:** The comparison previously accepted missing answer text or jointly reordered result arrays. It now validates nonblank answers and canonical question order before presenting grades. Regression tests cover malformed answers and reordered records. The missing-database recovery message was also corrected to initialize from committed CSVs.

**Verification:** Codex reported 168 passing offline tests, 94 passing targeted tests, unchanged hashes for all 32 protected files and no live Gemini calls during release corrections. These checks do not replace the historical live benchmark runs.

## 3. Engineering Decisions and Attribution

### Decision 1: Use the model's default temperature

**What the AI did:** In M1, Codex set `temperature=1.0` on its own. When I asked, it said it had not
verified that value for this model or tested a lower one. Codex also noted that hardcoding the value
limits portability across Gemini models.

**AI suggestion I rejected:** In my planning chat, I flagged the setting, and after Codex's answer
recommended keeping 1.0 as long as baseline and optimized used the same value.

**My independent decision:** I questioned Codex's recommendation to hardcode the temperature at 1.0
because it was not supported by model-specific testing. I decided to remove the explicit temperature
setting and use the model's default configuration for both benchmark variants.

**Trade-off:** The default temperature is not deterministic, so single runs can vary. This is listed as
a limitation in the README.

**Status:** Implemented in the provider; both benchmark variants share the configuration.

**Evidence:** [M1 temperature review](ai-logs/milestone-01-codex.md#L183-L215) · [Change request](ai-logs/milestone-01-codex.md#L295-L301) · [Provider](brew_buddy/llm_provider.py)

### Other recorded decisions

The end-to-end timing correction in Issue 3 rejected Codex's API-only timing proposal to include retrieval and preparation overhead. The decision to preserve supplementary failures in Issue 5 avoided tuning against the additional validation set. These are recorded development decisions; the AI-assisted review and approval process should not be confused with proof of independently originated reasoning.

For the shipment policy, I approved retaining unknown shipment dates for the original supplied records rather than inferring a dispatch date from order creation. This avoids incorrectly flagging DB10231 as a confirmed delay. [M5 instructions](ai-logs/milestone-05-codex.md#L118-L131) · [M6.1 attribution](ai-logs/milestone-06-codex.md#L703-L725) · [Flag tests](tests/test_flags.py)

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
The subsequent baseline and optimized runs each produced 15 saved answers. ChatGPT assisted the baseline review; the final grades were reviewed, completed and approved by me. Both versions retained 14/15 Good answers. The final audit independently reconciled the saved metrics without changing the artifacts.

### Final release verification

M7's separate Windows 11 / Python 3.13.4 environment installed cached dependencies and passed 157 tests in 11.68 seconds. The final acceptance audit passed 157 in 22.89 seconds. After targeted corrections, Codex reported 168 offline tests passing in 10.94 seconds, including 94 targeted tests. The 32 protected artifact hashes matched before and after the corrections. Historical benchmark scores, costs, retrieval coverage, datasets and the existing database remained unchanged. No live Gemini requests were made during the release checks.

## 5. AI Session Logs

Nine nonempty session exports cover the implementation milestones, technical reviews, corrections, benchmarking and final release verification. The M2 and M3 exports contain truncated tool activity; the M2 manual baseline appendix is retrospective.

- [milestone-01-codex.md](ai-logs/milestone-01-codex.md) — Gemini integration, starter baseline, review and fixes.
- [milestone-02-codex.md](ai-logs/milestone-02-codex.md) — KB, evaluation design and retrospective baseline-run appendix.
- [milestone-03-codex.md](ai-logs/milestone-03-codex.md) — BM25, tuning, audit and supplementary evaluation.
- [milestone-04-codex.md](ai-logs/milestone-04-codex.md) — Comparison, cost calculation and grading approval.
- [milestone-05-codex.md](ai-logs/milestone-05-codex.md) — SQLite support backend, continuation export.
- [milestone-06-codex.md](ai-logs/milestone-06-codex.md) — Unified Streamlit app and UI/print refinements.
- [milestone-06.2-codex.md](ai-logs/milestone-06.2-codex.md) — 100,000-order scalability benchmark.
- [milestone-07-codex.md](ai-logs/milestone-07-codex.md) — Final documentation, assignment compliance, security review and isolated-environment verification.
- [final-acceptance-audit-codex.md](ai-logs/final-acceptance-audit-codex.md) — Comprehensive acceptance audit, targeted release corrections and final verification of 168 passing offline tests.

M0 setup is documented in Git history without a dedicated session export.