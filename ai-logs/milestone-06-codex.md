# Codex Conversation Log

- **Model:** `gpt-6.2-sol`
- **Started:** 2026-12-04 15:05:28 IST
- **Conversation:** 3 user messages, 15 Codex messages
- **Export type:** Conversation only; internal tool calls, command outputs, and file-change events are excluded.
- **Note:** Local file paths and private identifiers (session ID, user directories) were sanitized; paths are repository-relative.


---

## 🧑 User  
*2026-12-04 15:05:30 IST*

Read AGENTS.md and inspect the existing repository, README, requirements.txt, and actual public functions in brew_buddy and support_tool.\
\
Milestones 0–5 are complete. Part B is implemented and benchmarked. Part C's backend is implemented with SQLite, synthetic data, order search, deterministic replies and operational flags.\
\
Implement Milestone 6 only: a unified Streamlit application named Daily Brew Ops.\
\
Prioritize completing the Support Desk first, then the Benchmark Dashboard, then Brew Buddy.\
\
\## 1. Application structure\
\
Create a root app.py as the Streamlit entry point.\
\
Use small presentation modules only if needed to keep the application readable.\
\
Add Streamlit to requirements.txt using a compatible version that is actually tested.\
\
The application must launch with:\
\
python -m streamlit run app.py\
\
Reuse existing backend functions. Inspect their actual signatures and return types before implementing integrations.\
\
Do not create duplicate implementations of search, retrieval, flags, reply generation or benchmark calculations.\
\
\## 2. Design and navigation\
\
Provide three clearly labelled sections:\
\
\- Support Desk\
\- Benchmark Dashboard\
\- Brew Buddy\
\
Make Support Desk the default section.\
\
Use a clean, professional, coffee-inspired visual design with restrained brown, cream and neutral accents.\
\
Use native Streamlit components wherever possible.\
\
Prioritize readability, functional interaction and clear information hierarchy over elaborate styling.\
\
Avoid excessive custom CSS, animations, third-party UI components and external assets.\
\
\## 3. Support Desk — highest priority\
\
This section must work entirely offline.\
\
\### Overview\
\
Display dynamically calculated metrics:\
\
\- Total orders.\
\- Open support tickets.\
\- Confirmed delayed shipments.\
\- Customers with multiple open tickets.\
\
Clearly display the fixed demo reference timestamp from support_tool/config.py.\
\
\### Customer search\
\
Provide one search input accepting:\
\
\- Customer phone number.\
\- Order ID.\
\- AWB.\
\
Reuse the existing search backend, including its normalization behaviour.\
\
Show all matching customer orders, newest first.\
\
Display relevant fields:\
\
\- Order ID.\
\- Creation timestamp.\
\- Status.\
\- Items.\
\- Total in INR.\
\- Courier.\
\- AWB.\
\- Shipment timestamp, where available.\
\
Clearly distinguish missing information from known values.\
\
Handle empty, invalid and unknown inputs gracefully.\
\
\### Open support tickets\
\
Provide an open-ticket selector or filterable list.\
\
For each selected ticket, display:\
\
\- Ticket ID.\
\- Customer information.\
\- Original message.\
\- Channel and creation timestamp.\
\- Latest order, if available.\
\- Status-based suggested reply.\
\
Render the suggested reply inside an editable text area.\
\
Preserve edited replies across ordinary Streamlit reruns and ticket navigation within the session.\
\
Use independent widget/session-state keys for each ticket so that editing one ticket cannot accidentally overwrite another ticket's reply.\
\
Provide a reset-to-original-suggestion action.\
\
Provide a straightforward way to copy or export the current edited reply using supported Streamlit functionality. If a native clipboard action is unavailable, use selectable text or an appropriate native alternative rather than adding a complex dependency.\
\
Do not implement actual WhatsApp or email sending. Do not falsely report that a message has been sent.\
\
\### Operational flags\
\
Provide clearly visible lists or tables for:\
\
\- Confirmed delayed shipments.\
\- Shipped orders with unknown shipment timestamps.\
\- Customers with multiple open tickets.\
\
Show relevant warnings in the order search and ticket views as well.\
\
Delayed-order flags must include older qualifying orders even when the customer's latest order is packed.\
\
Use the backend's existing delay calculations and fixed demo timestamp.\
\
\### Required demonstration cases\
\
Verify:\
\
\- Searching Asha by phone, DB10231 and DL883201 returns the same two orders.\
\- DB10233 appears before DB10231.\
\- Ticket T501 selects DB10233 and generates a packed-order reply.\
\- Ticket T502 selects DB10234 and generates a returned-order reply.\
\- DB10231 is highlighted as shipment age unknown, not confirmed delayed.\
\- Customers without matching orders receive the existing fallback reply.\
\- Edited replies remain separate between tickets.\
\
\## 4. Benchmark Dashboard\
\
This section must work entirely offline.\
\
Reuse brew_buddy/compare.py and the saved benchmark JSON files and grading table.\
\
Do not hardcode benchmark measurements or quality scores.\
\
Display:\
\
\- Average input tokens.\
\- Average billable output tokens.\
\- Total token consumption.\
\- Mean and median latency.\
\- Estimated standard paid-tier cost per 1,000 queries in USD and INR.\
\- Percentage cost reduction.\
\- Manual answer-quality scores.\
\
Use simple comparison charts and a readable results table.\
\
Show that latency increased if the computed results indicate it. Do not imply that optimization improved every metric.\
\
Include the pricing assumptions, verification dates and distinction between estimated paid-tier cost and actual free-tier charges.\
\
Include concise evaluation limitations:\
\
\- One live run per implementation.\
\- Development-set retrieval coverage.\
\- Supplementary retrieval coverage.\
\- No independent validation claim for development-set performance.\
\
Use the existing evaluation documentation for retrieval coverage. Do not present those values as newly measured results.\
\
If straightforward, include an expandable per-question comparison of saved answers, token usage and latency.\
\
Never rerun benchmarks from the interface.\
\
\## 5. Brew Buddy\
\
Reuse the actual baseline.py and optimized.py answer functions.\
\
Provide:\
\
\- Baseline or optimized mode selector.\
\- Customer question input.\
\- Explicit submission button.\
\- Generated answer.\
\- Input token count.\
\- Billable output token count.\
\- End-to-end latency.\
\- Estimated paid-tier request cost using the shared pricing constants.\
\
Make optimized mode the default.\
\
Provide a few example questions covering storage, brewing, Hinglish and medical safety.\
\
Use session state to preserve responses when switching sections or changing unrelated controls.\
\
Only make one Gemini API request when a valid question is explicitly submitted.\
\
Do not trigger API requests on:\
\
\- Initial application load.\
\- Navigation between sections.\
\- Widget changes.\
\- Ordinary Streamlit reruns.\
\- Empty input.\
\- Automated tests.\
\
Handle missing API keys, invalid configuration, network errors and provider errors gracefully without exposing credentials.\
\
Support Desk and Benchmark Dashboard must remain usable even if Gemini is not configured.\
\
Do not automatically substitute fabricated responses if the API fails.\
\
If retrieved KB entries can be displayed using existing functions without changing benchmark behaviour or triggering additional API requests, include them as optional expandable details. Otherwise omit this feature.\
\
Do not modify the benchmarked baseline or optimized implementations merely to support UI features.\
\
\## 6. Database integration\
\
Use the existing SQLite database and existing data initialization command.\
\
Do not reset or regenerate the database automatically during normal application reruns.\
\
If the database is missing, display clear setup instructions and allow unrelated sections to remain usable.\
\
Keep database connections scoped appropriately and close them safely.\
\
Resolve paths independently of the working directory.\
\
\## 7. Testing\
\
Add focused offline integration tests for the application.\
\
Use Streamlit's testing facilities where supported and practical.\
\
Cover:\
\
\- Application startup without Gemini credentials.\
\- Navigation between sections.\
\- Support Desk search.\
\- Ticket selection and editable replies.\
\- Ticket-specific session-state isolation.\
\- Correct handling of delayed and unknown shipment ages.\
\- Benchmark Dashboard loading saved results.\
\- Missing database handling.\
\- No unintended Gemini calls.\
\- Mocked successful and failed chatbot submissions.\
\
Use mocks for any provider interaction during testing.\
\
Run the complete offline pytest suite, including all existing Part B and Part C tests.\
\
Perform a local application startup check if the environment permits it. Do not claim visual verification or browser testing unless actually performed.\
\
\## 8. README\
\
Update README.md with:\
\
\- Streamlit installation and launch instructions.\
\- Dataset generation and database initialization commands.\
\- Explanation of the three application sections.\
\- Which sections work offline.\
\- Gemini configuration requirements.\
\- Demo search identifiers.\
\- Editable-reply workflow.\
\- Fixed demo timestamp.\
\
Preserve the existing Part B and Part C implementation documentation and measured results.\
\
\## Restrictions\
\
\- Do not change the existing benchmark JSON files, evaluation criteria, grades or knowledge base.\
\- Do not modify the existing Part B or Part C business logic unnecessarily.\
\- Do not regenerate committed datasets with different seeds or configuration.\
\- Do not make live Gemini API requests during implementation or tests.\
\- Do not add authentication, deployment, Docker or external database services.\
\- Do not add actual message sending.\
\- Do not introduce unnecessary dependencies.\
\- Do not commit or push.\
\- Do not start M7.\
\
If an optional feature introduces significant complexity, omit it and report the limitation. Support Desk functionality and editable replies are non-negotiable.\
\
\## Final report\
\
Report:\
\
1\. Files created or modified.\
2\. Streamlit version and dependencies added.\
3\. Exact launch commands.\
4\. Features implemented in each section.\
5\. Existing backend functions reused.\
6\. Actual integration test results and complete pytest results.\
7\. Application startup verification.\
8\. Session-state and API-call safeguards.\
9\. Any optional features omitted.\
10\. Genuine blockers or known limitations.\
\
Stop after reporting.


### 🤖 Codex  
*2026-12-04 15:05:31 IST*

I’ll inspect the repository and backend contracts first, then build and test Support Desk, Benchmark Dashboard, and Brew Buddy in that order.


### 🤖 Codex  
*2026-12-04 15:06:21 IST*

The backend already provides the ordered customer histories, ticket suggestions, shipment flags, and benchmark calculations the app needs. I’ll reuse those functions and test Streamlit as the only new direct dependency.


### 🤖 Codex  
*2026-12-04 15:09:46 IST*

The three sections are wired up, and Streamlit 1.68.0 is installed. I’ll now exercise the demo searches and ticket drafts with Streamlit AppTest, using a temporary database and a mocked Gemini client.


### 🤖 Codex  
*2026-12-04 15:13:12 IST*

The Windows sandbox stalled Streamlit’s local socket initialization, including inside AppTest. I traced the stall to Python’s event loop and will rerun verification with loopback access. Gemini will remain mocked in the tests.


### 🤖 Codex  
*2026-12-04 15:15:11 IST*

The local server returned HTTP 200 for both its health endpoint and root page. The support and dashboard tests are passing. I’ve updated the mocked success tests to submit the form fields and button together, as the browser does.


### 🤖 Codex (final answer)  
*2026-12-04 15:16:17 IST*

Implemented Milestone 6 as **Daily Brew Ops**. Tested with Streamlit **1.68.0** on Python **3.13.4**. Streamlit is the only new direct dependency.

## Run locally

From the repository root with your virtual environment active:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

If the support database is missing, run `python -m support_tool.database`. If the demo CSVs are also missing, run `python -m support_tool.generate_data` first. The app reads the existing SQLite snapshot and displays the fixed demo time of **December 4, 2026, 12:00 PM IST**.

## Sections and backend reuse

- **Support Desk** opens by default and works offline. It uses the existing SQLite connection, `search_by_phone`, `search_by_order_id`, `search_by_awb`, `open_tickets_with_replies`, and the shipment and repeat-ticket flag functions. It shows live counts from the snapshot, customer order histories, ticket details, and editable suggestions with native copy and reset controls.
- **Benchmark Dashboard** works offline. It uses `compare.py` to load and calculate results from the saved JSON files and parse the manual grading table. The dashboard shows token usage, latency, pricing assumptions, estimated USD and INR costs, grades, and documented evaluation limits. It reports **48.81% lower estimated paid-tier cost** and higher mean and median latency. Saved per-question answers are expandable.
- **Brew Buddy** defaults to Optimized and calls `optimized.answer` or `baseline.answer` only on explicit, nonempty submission. It uses shared pricing, keeps the last successful answer in session state, and uses `retrieve` locally for optional KB details. Live answers require `GEMINI_API_KEY` and `GEMINI_MODEL` in `.env`. Provider errors are shown without credential details.

## Integration tests

**14 passed.** AppTest verified that Asha’s phone, `DB10231`, and `DL883201` return `DB10233` before `DB10231`. It verified the packed reply for `T501`, the returned reply for `T502`, the fallback for tickets without orders, and the distinction between unknown shipment age and a confirmed delay. Ticket drafts survived navigation, and resetting one left the other intact. The tests also covered missing database and Gemini configuration, dashboard loading, and one mocked provider request per valid submission.

## Complete offline pytest suite

**143 passed**, including all existing Part B and Part C tests. Gemini interactions were mocked.

## Application startup

Streamlit started locally. The health endpoint and root page both returned **HTTP 200**. Verification was limited to HTTP checks and AppTest.

## Files

- Created [app.py](app.py), [support_tool/desk.py](support_tool/desk.py), [brew_buddy/dashboard.py](brew_buddy/dashboard.py), [.streamlit/config.toml](.streamlit/config.toml), and [tests/test_app.py](tests/test_app.py).
- Updated [requirements.txt](requirements.txt) and [README.md](README.md).

Both optional detail views are included. Drafts and chatbot responses are session-scoped. There are no remaining implementation blockers.


---

## 🧑 User  
*2026-12-04 15:45:19 IST*

Milestone 6 is functionally complete. All 143 offline tests passed.\
\
Before committing, implement a limited UI refinement milestone, M6.1.\
\
The objective is to improve visual consistency, typography, theme quality and readability without changing existing application functionality or introducing unnecessary features.\
\
Inspect app.py, support_tool/desk.py, brew_buddy/dashboard.py and .streamlit/config.toml before making changes.\
\
\## 1. Design principles\
\
\- Professional, minimal internal operations dashboard.\
\- Clean and consistent visual hierarchy.\
\- Native Streamlit components wherever possible.\
\- No excessive gradients, animations, decorative cards or custom HTML.\
\- No external fonts, images or frontend dependencies.\
\- Avoid fragile CSS selectors targeting Streamlit internals.\
\- Preserve existing navigation and all functional workflows.\
\
\## 2. Light and dark themes\
\
Replace the existing dominant beige and brown palette with a neutral modern palette using teal accents.\
\
Light theme:\
\- Background: #FFFFFF\
\- Secondary background: #F1F5F9\
\- Primary accent: #0F766E\
\- Text: #0F172A\
\- Borders: #CBD5E1\
\- Baseline charts: #64748B\
\- Optimized charts: #0F766E\
\
Dark theme:\
\- Background: #0F172A\
\- Secondary background: #1E293B\
\- Primary accent: #2DD4BF\
\- Text: #F1F5F9\
\- Borders: #334155\
\- Baseline charts: #94A3B8\
\- Optimized charts: #2DD4BF\
\
These are preferred design colours. Adjust individual shades if necessary to ensure accessible text, button and chart contrast in both themes.\
\
Use Streamlit's officially supported theme configuration in .streamlit/config.toml.\
\
Configure [theme.light] and [theme.dark] using the installed Streamlit version's supported configuration options.\
\
Use the native Streamlit theme selector through the application settings menu. Make the theme-switching instructions discoverable.\
\
Do not implement a custom JavaScript theme switcher, rewrite config files at runtime or introduce an additional dependency for theme switching.\
\
Ensure native alerts, widgets, charts and tables remain readable in both modes.\
\
Use consistent semantic colours:\
\- Green for successful or delivered states.\
\- Amber for warnings and unknown shipment age.\
\- Blue for shipped/in-progress states.\
\- Red for confirmed overdue or error states.\
\
Do not rely exclusively on colour to communicate status.\
\
\## 3. Typography\
\
Standardize typography across all three pages.\
\
Target hierarchy:\
\- Application branding: 22–24px, semibold.\
\- Page headings: approximately 30–32px.\
\- Section headings: approximately 22px.\
\- Subsection headings: approximately 18px.\
\- Body text: approximately 16px.\
\- Metric values: approximately 28–32px.\
\- Labels and table text: approximately 14px.\
\- Captions: approximately 13px.\
\
Use one consistent bundled sans-serif font.\
\
Use officially supported Streamlit typography settings and native heading components.\
\
Treat these sizes as design targets rather than forcing every component through custom CSS.\
\
Avoid excessively large repeated headings and inconsistent heading levels.\
\
Do not reduce important information to tiny caption text.\
\
\## 4. Support Desk refinements\
\
Preserve all existing functionality.\
\
Improve:\
\- Consistency and alignment of the four overview metrics.\
\- Customer search spacing and discoverability.\
\- Table column labels, widths and readability.\
\- Appropriate currency and timestamp formatting.\
\- Visibility of shipment status and operational warnings.\
\- Ticket details and editable reply presentation.\
\- Separation between major sections.\
\
Where useful, group the operational flag tables into compact expandable sections with visible counts.\
\
Keep confirmed delayed shipments and unknown shipment ages clearly separate.\
\
Ensure DB10231 is displayed as shipment age unknown, not confirmed delayed.\
\
Preserve customer histories, ticket drafts, copy functionality and reset functionality.\
\
Check that tables remain usable at ordinary laptop viewport widths through appropriate column sizing or horizontal scrolling.\
\
Do not hide required order information merely to make the interface appear cleaner.\
\
\## 5. Benchmark Dashboard refinements\
\
Display four prominent summary metrics, calculated from the existing saved results:\
\
\- Input token reduction.\
\- Estimated paid-tier cost reduction.\
\- Answer quality.\
\- Mean latency change.\
\
Do not hardcode these measurements.\
\
Preserve the existing detailed benchmark comparison table.\
\
Improve charts:\
\- Use distinguishable baseline and optimized colours.\
\- Use readable axis labels, legends and units.\
\- Reduce unnecessary chart whitespace.\
\- Ensure labels are not awkwardly rotated or extremely small.\
\- Use theme-aware colours.\
\- Use accurate, zero-based bar chart scales.\
\- Use horizontal bars if they improve label readability.\
\
Keep the actual output token increase and latency increase visible.\
\
Organize lengthy pricing and evaluation explanations into concise sections or expanders without removing important limitations.\
\
Preserve saved per-question comparisons.\
\
Investigate whether stray chart tooltip text appears when navigating between application sections. The PDF exports showed text such as "Metric Input", "value 949.066666667" and "color Baseline" at the bottom of unrelated pages.\
\
Determine whether this is a live UI defect or a browser print artifact before modifying anything.\
\
\## 6. Brew Buddy refinements\
\
Preserve the existing question form, answer-mode selection and explicit submission behaviour.\
\
Improve:\
\- Visual separation between the question form and generated response.\
\- Consistent formatting of input tokens, output tokens, latency and estimated request cost.\
\- Visibility of example questions.\
\- Clear identification of the question and answer mode associated with the last successful response.\
\- Readability of retrieved knowledge details.\
\
Display accurate cost information, clearly labelled as estimated paid-tier cost.\
\
Keep configuration guidance unobtrusive but understandable.\
\
Do not introduce automatic API requests or change the existing assistant logic.\
\
\## 7. Verification\
\
Run the existing complete offline pytest suite.\
\
Preserve all existing functional tests. Modify assertions only if necessary to accommodate legitimate presentation changes, without weakening behavioural coverage.\
\
Verify:\
\- Light and dark themes are properly configured.\
\- Application startup succeeds.\
\- All three sections remain accessible.\
\- Ticket drafts survive navigation.\
\- Copy and reset controls remain functional.\
\- Benchmark metrics remain accurate.\
\- Missing database and missing API credentials are handled.\
\- Ordinary reruns and navigation do not trigger Gemini requests.\
\
If real browser testing is available, visually inspect all three pages in both themes at laptop viewport sizes.\
\
If browser inspection is unavailable, state that limitation explicitly. Do not claim visual verification based only on HTTP startup checks or AppTest.\
\
\## Restrictions\
\
\- Do not change backend business logic.\
\- Do not modify retrieval, Gemini configuration, benchmark results, grading, KB or synthetic datasets.\
\- Do not add new product features.\
\- Do not add unnecessary dependencies.\
\- Do not make live Gemini API requests.\
\- Do not redesign the application architecture.\
\- Do not commit or push.\
\
\## Final report\
\
Report:\
1\. Files modified.\
2\. Theme configuration changes.\
3\. Typography changes.\
4\. Improvements made to each page.\
5\. Findings regarding the stray chart text.\
6\. Offline test results.\
7\. Browser or startup verification actually performed.\
8\. Any genuine limitations.\
\
Keep this refinement focused and minimal. Stop after reporting.


### 🤖 Codex  
*2026-12-04 15:45:23 IST*

I’ll inspect the four UI files and Streamlit’s theme options first. Before changing the charts, I’ll try to reproduce the stray text in the browser and in print preview. I’m using the computer-use skill for the browser checks.


### 🤖 Codex  
*2026-12-04 15:47:55 IST*

I found the three Daily Brew PDF exports. I’ll use the PDF skill to check where the stray text appears in those exports and compare it with the live app.


### 🤖 Codex  
*2026-12-04 15:50:29 IST*

I reproduced the stray text in Chrome’s print preview after hovering over a benchmark bar and switching to Brew Buddy. It stayed in the accessibility tree, but it was invisible on the live page. I’ll use explicit chart labels and the detailed results table so the values stay available without the floating tooltip.


### 🤖 Codex  
*2026-12-04 15:55:02 IST*

All 143 offline tests pass with the refinements. I’ll now check both themes in an isolated Chrome session at laptop widths, focusing on chart labels, button contrast, and access to the order table’s rightmost columns.


### 🤖 Codex  
*2026-12-04 16:00:09 IST*

The installed Streamlit version puts Light and Dark directly in the app menu, so I updated the sidebar hint to match. Chrome also confirmed that the order table scrolls horizontally at 1100 px while keeping the order ID pinned.


### 🤖 Codex  
*2026-12-04 16:03:37 IST*

Both themes rendered correctly in Chrome, including the chart palettes and mocked Brew Buddy response. The default filled button had low text contrast against bright teal in dark mode, so I’ll use Streamlit’s outlined button and verify its rendered contrast.


### 🤖 Codex (final answer)  
*2026-12-04 16:08:45 IST*

Implemented **M6.1**. Choose **Light** or **Dark** from Streamlit’s top-right app menu. Both themes use neutral surfaces, teal accents, and bundled Source Sans typography with 24 px branding, 32 px page headings, and 30 px metric values. [Streamlit theme configuration](https://docs.streamlit.io/develop/api-reference/configuration/config.toml)

- **Support Desk** has aligned metrics, status labels, INR formatting, horizontally scrollable order tables, and collapsible flag lists with counts. `DB10231` remains flagged as **shipment age unknown**.
- **Benchmark Dashboard** shows four calculated headline metrics, theme-aware horizontal charts with zero-based axes, and expandable pricing and evaluation notes. The detailed table keeps the increases in output tokens and latency visible.
- **Brew Buddy** shows examples alongside the form and clearly identifies the question, mode, estimated paid-tier cost, and retrieved entries for the last successful response.

### Stray chart text

I reproduced the issue in Chrome. The live page looked clean after navigation, but a stale Vega tooltip remained in the accessibility tree and appeared in print preview. The revised charts remove the floating tooltip and keep exact values in the detailed table. A fresh Chrome print check showed no stray text.

### Verification

- **Offline pytest:** All **143 tests passed**, including missing database and credentials, ticket draft isolation, benchmark accuracy, and Gemini call safeguards.
- **Startup and browser:** Streamlit’s root and health endpoints returned **HTTP 200**. I inspected all three pages in both themes at **1280 × 800**, checked order-table scrolling at **1100 × 760**, and verified draft persistence, native clipboard copy, and reset in Chrome. Brew Buddy responses were mocked.

### Files modified

[app.py](app.py), [support_tool/desk.py](support_tool/desk.py), [brew_buddy/dashboard.py](brew_buddy/dashboard.py), [.streamlit/config.toml](.streamlit/config.toml), and [tests/test_app.py](tests/test_app.py).


---

## 🧑 User  
*2026-12-04 21:24:24 IST*

Before finalizing M6 and M6.1, update AI_NOTES.md.



Read the existing file first. Preserve all previously documented incidents and decisions.



Append the following genuine incidents using the existing documentation format.

### Incident: Initial UI design and readability

The initial AI-generated Streamlit interface was functional but had inconsistent typography, an overly dominant beige and brown palette, dense tables, and small chart labels.



The issue was identified through manual browser use and exported PDFs of all three application sections.



The refinement standardized typography using bundled Source Sans, introduced neutral light and dark themes with teal accents, improved table readability, aligned metrics, and redesigned charts for clearer comparison.



All 143 offline tests continued to pass after the refinement.

### Incident: Stale chart tooltip during printing

The initial application displayed unexpected chart-related text in PDF exports of unrelated application sections.



The user supplied PDF exports, and the review identified stray text containing chart metric names, values, and series labels.



The issue was subsequently reproduced in Chrome. A stale Vega tooltip remained in the accessibility tree and appeared in print preview after navigation.



The fix removed the floating chart tooltip while retaining exact numerical values in the benchmark table.



A subsequent Chrome print check confirmed that the stray text was no longer present.

### Engineering decision: Do not assume missing shipment dates

An earlier AI suggestion proposed using created_at + 1 day as the assumed shipment timestamp for the original sample orders.



The chosen implementation rejected this assumption because order creation time does not establish when an order was shipped.



Instead, original shipment timestamps remain unknown. Synthetic orders contain explicitly generated shipment timestamps.



Consequently, DB10231 is displayed separately as a shipped order with unknown shipment age rather than being incorrectly classified as a confirmed delayed shipment.



This decision prioritizes data integrity and transparent handling of incomplete operational information.



Document this as a human-approved design decision. Do not claim the user independently originated it if the conversation history does not support that claim.

### Restrictions

- Do not fabricate incidents, decisions or verification results.
- Do not duplicate incidents already documented.
- Preserve all existing AI_NOTES.md content.
- Do not modify application code, datasets or benchmark results.
- Do not commit or push.

Report the additions and stop.


### 🤖 Codex  
*2026-12-04 21:24:32 IST*

I’ll read `AI_NOTES.md`, check for overlap, and append the three entries in its existing format.


### 🤖 Codex (final answer)  
*2026-12-04 21:25:17 IST*

Appended three entries to [AI_NOTES.md](AI_NOTES.md:241) in the existing format.

- **Initial UI design and readability** records the browser and PDF findings, the M6.1 refinements, and the 143 passing offline tests.
- **Stale chart tooltip during printing** records the Chrome reproduction, the fix, and the successful print recheck.
- **Missing shipment dates** records the human-approved decision to leave original shipment dates unknown and report `DB10231` separately.

All prior content was preserved byte-for-byte. Only `AI_NOTES.md` was edited.
