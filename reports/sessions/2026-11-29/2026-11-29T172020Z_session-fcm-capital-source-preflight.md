# Session report — CFTC FCM source preflight implementation and dispatch

- **Session ID:** session-fcm-capital-source-preflight
- **Timestamp:** 2026-11-29T17:20:20Z
- **Starting main commit:** f882c0cfdf1ae2883b8c9296e8cc83fb650525a1
- **Objective:** Execute the next bounded source-feasibility step identified in the latest README/session handoff. This is source infrastructure only, not a model admission or empirical backtest.

## Scope and stop boundary

One bounded source-preflight cycle, with a 15-minute runner timeout. Inspect both official CFTC listing pages and the field-definition page; verify monthly archive slots from March 2002 through the latest listed month; download only eight representative PDF/XLSX pairs (2002-03, 2008-09, 2015-12, 2016-01, 2020-03, 2022-01, 2025-12 and 2026-09); record hashes, response headers, PDF as-of/filed-by dates, workbook sheet/header/row counts, field presence, registration counts, firm additions/deletions and possible name changes. Persist metadata only; do not commit raw report files.

No hypothesis is admitted, no model timebox is assigned, and no backtest, parameter optimization or performance analysis is authorized. The existing FCM idea remains IDEA — NOT ADMITTED until source, target-market and novelty gates pass.

## Implementation

- Added `research/fcm_capital_source_preflight.py`.
- Added deterministic tests in `research/test_fcm_capital_source_preflight.py`.
- Added fixed workflow `.github/workflows/fcm-capital-source-preflight.yml`.
- Added exact owner-command mapping to the existing PR #15 control bridge.
- Added the exact command and target to the README allowlist table.
- Workflow verifies PR #15/actor/comment/source SHA provenance, checks out the exact dispatched main commit, runs tests before downloads, uploads a metadata-only manifest, and persists the manifest only if main has not advanced.
- Execution status is distinct from source acceptance. A completed but unaccepted source result is valid feasibility evidence; a runtime error fails the workflow.

## Research question deliberately not answered here

The CFTC states that monthly reports are filed within 17 business days and are generally posted within 12 business days after filing, but may be posted later. It also says published information is not revised after posting. The preflight tests actual documents and metadata, but does not assume that the filing date, report as-of date, server file date or the 12-day target is the first-publication timestamp.

## Pending validation

- Mainline admission guard and full deterministic suite.
- Exact control-PR dispatch bridge run and target workflow run.
- Official listing completeness, sample document hashes, schema and panel observations.
- Whether publication-time evidence is sufficient for point-in-time use.

## Decision rule

If the technical preflight succeeds but exact historical public-availability timestamps remain unestablished, preserve the source as technically inspectable but **NOT ACCEPTED for point-in-time predictive research**. Do not silently use the “reports filed by” date as a release date or substitute a guessed lag. No empirical result or trading conclusion may be claimed.
