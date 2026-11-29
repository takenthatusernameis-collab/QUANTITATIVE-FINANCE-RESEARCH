# Session report — Treasury published-PDF vintage forensics

- Session ID: `session-wakeup-automation-7`
- Timestamp: `2026-11-29T04:14:00Z`
- Starting main: `979f535853bba7467ee355dd0b7090e735612a12`
- Objective: reconcile current main and active work, inspect the completed Treasury TGA source-preflight artifact at the byte/document-metadata level, and select a materially different next data architecture without admitting an unaccepted source.

## Repository state and daily research KPI

- Main was `979f535853bba7467ee355dd0b7090e735612a12`; the recursive tree contained 63 entries.
- No queued or running Actions jobs were present at inspection.
- PR #15 remained open and draft as the authorized command surface. No PR-head code was executed or merged.
- No standalone open issues were present. Existing research branches were preserved as historical evidence; no branch was deleted without verified merge/abandonment ancestry.
- The 2026-11-29 UTC daily real-data backtest minimum was already **MET** by the completed, preregistered BGCR repo-rate dispersion forecast, run [46208319167](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46208319167). Its frozen specification was correctly closed REJECTED. This session did not retune it or manufacture another backtest.

## Treasury source-preflight result

The latest bounded read-only source preflight, [run 46222513584](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46222513584), completed successfully at 2026-11-29T03:57:49Z.

- `execution_status=COMPLETED`
- `technical_preflight_status=PASSED`
- `source_acceptance=NOT_ACCEPTED`
- No failed technical checks.

Verified API/archive facts:

- The Operating Cash Balance endpoint returned 16,810 rows across 17 pages, representing 5,312 unique statement dates from 2005-10-03 through 2026-11-25.
- The full API row inventory contained no exact duplicate rows.
- Every one of the 5,312 API statement dates had a responding PDF URL with a valid PDF content type or PDF signature; zero missing URLs and zero transport errors were recorded. The bounded inventory took 97.45 seconds.
- The 11 stratified PDF bodies already downloaded by the workflow all had a statement date matching the requested filename and API record date.
- All 11 sampled PDFs contained the following-business-day 4:00 p.m. availability footnote. All 11 opening/closing balances matched the API within USD 1 million; all 11 ETags matched the MD5 of the downloaded PDF bytes.
- The bounded historical, account-label-transition, April 2022 schema-transition and recent Table I/Table II cash-flow reconciliations passed.

## New byte-level and embedded-metadata finding

I downloaded the completed GitHub Actions artifact and independently inspected its 11 PDF bodies, embedded PDF metadata, ETags and the full 5,312-row HTTP-header inventory.

1. **Embedded document creation dates are promising.** Ten of the 11 sampled PDFs contain a `/CreationDate`. All ten creation dates fall on the next Treasury business day after the statement date, including weekend/holiday cases. Nine of those ten explicitly encode Eastern offsets (`-04:00` or `-05:00`); the oldest sample encodes UTC (`Z`). The 2015-11-03 sample has no embedded creation date. Historical producer metadata also changes across document generations (Word/Acrobat in 2005, Apache FOP 2.3 in 2021–2022, later FOP versions in 2024 and 2026). This is strong evidence that the sampled archive PDFs preserve contemporaneous document-generation metadata, but it is not proof of first-publication or complete revision history for every date.

2. **HTTP Last-Modified is not a vintage timestamp.** 5,259 of 5,312 PDF URLs (98.99%) report the identical Last-Modified date, 2026-09-14. This is consistent with a bulk archive-hosting/upload event and cannot be interpreted as each report's original publication time.

3. **ETags provide content-integrity evidence, not version history.** For all 11 downloaded samples, the quoted ETag equals the MD5 of the PDF body. The durable manifest also records each sample's SHA-256, ETag, Last-Modified header, embedded CreationDate/ModDate, creator/producer and API-value comparison.

4. **Availability policy can be made conservative without an intraday timestamp.** Treasury's current official page says the DTS is available by 4:00 p.m. on the following business day: [Cash and Debt Forecasting](https://home.treasury.gov/policy-issues/financial-markets-financial-institutions-and-fiscal-service/cash-and-debt-forecasting/). The PDF footnote itself does not state a timezone. An official 2003 Treasury notice explicitly described a 4:00 p.m. EDT release, but that historical notice alone is not a complete modern timezone policy: [Treasury announcement](https://home.treasury.gov/news/press-releases/js742). The safe modelling convention is therefore to make a statement-date observation available only from the first full regular U.S. equity-market session after the next Treasury business day. Never use `record_date` as an intraday publication timestamp.

Durable sample evidence: [PDF vintage metadata audit manifest](../generated/treasury-tga-source-preflight/46222513584/pdf-vintage-audit.json).

## Decision

**Keep `QFR-2026-11-29-TGA-CASH-FLOW-SHOCK-EQUITY-VOL-01` at IDEA — NOT ADMITTED. Do not start a timebox, model or backtest yet.**

The API and archive-URL mechanics now pass their technical checks, but the original first-release/revision history is not authoritative, only 11 PDF bodies have been fully inspected, and one sample lacks embedded creation metadata. A complete URL inventory is not equivalent to a complete first-release vintage audit.

Do not repeat the same API preflight unchanged. The materially different next architecture is to treat the dated published PDFs as the candidate primary historical source, rather than assuming the current API is point-in-time:

1. Run a bounded, deterministic stratified PDF-body pilot across every calendar year (preferably one representative report per month), plus the 2021 account-label and 2022 schema transition dates.
2. Extract statement date, Table I opening/closing balances and post-2022 flow fields, embedded CreationDate/ModDate, producer, PDF SHA-256 and ETag; compare each parsed record with the corresponding API row and Table II cash-flow identity.
3. Record missing metadata, parser failures, date mismatches and value mismatches explicitly. Do not infer first-release status from HTTP Last-Modified.
4. If the pilot supports a robust document-vintage route, consider a bounded full extraction of the 5,312 PDFs into a hashed daily source manifest. If not, keep this candidate unadmitted or formulate a separately preregistered current-vintage descriptive study with explicit limitations.

Only after the selected PDF/API policy passes frozen coverage, provenance, timing and missingness gates may a new difficulty-adjusted preregistration be admitted.

## Changes committed

- Added `reports/generated/treasury-tga-source-preflight/46222513584/pdf-vintage-audit.json` with the 11 per-PDF metadata/hash records and full Last-Modified distribution.
- Updated the TGA registry entry with the verified counts, new metadata finding, source disposition and materially different next route.
- Updated the README's latest-session pointer.
- Added this session report.

No research module or workflow code was changed. No new empirical backtest was run because the daily KPI was already met and the TGA source remains unaccepted.

## VERIFIED

- Repository main/tree, current run inventory, PR #15 and issue state.
- Completed TGA source-preflight result and its 30-day artifact.
- Full API row/date inventory and all 5,312 PDF URL checks as recorded by the workflow.
- Independent inspection of all 11 PDF bodies present in the artifact, including metadata and ETag/MD5 checks.
- Official Treasury's stated following-business-day availability rule.

## UNVERIFIED / BLOCKED

- Original first-release status and revision history for every historical PDF.
- PDF body/metadata coverage beyond the 11 stratified samples.
- Exact publication timestamp/timezone for every historical statement.
- Predictive value, out-of-sample improvement, causal interpretation or any trading edge.

## NEXT

Perform the materially different stratified PDF-vintage extraction pilot. Do not rerun the unchanged API-only probe, admit the TGA hypothesis, or start a model/backtest until the PDF-source acceptance decision is evidence-backed.
