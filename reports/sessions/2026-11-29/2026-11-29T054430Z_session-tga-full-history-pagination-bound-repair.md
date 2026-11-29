# Session report — Treasury full-history pagination-bound repair

- Session ID: `session-tga-full-history-pagination-repair`
- Timestamp: `2026-11-29T054430Z`
- Starting main: `8e0017ee34b5d59b631e12c2bbd9d98844cf987d`
- Objective: reconcile the latest full-history PDF audit failure, repair the demonstrated pagination-bound mismatch without weakening source acceptance, and continue the authorized bounded audit.

## Repository and workstream state

- The current README remains the single operating contract. Main contained 75 tree entries before this change.
- PR #15 remained open and draft as the fixed command surface; the authenticated GitHub actor was the repository owner.
- No standalone open issues or concurrent queued/running Actions jobs were observed.
- The 2026-11-29 daily real-data backtest minimum was already met by the preregistered BGCR repo-rate dispersion forecast, run [46208319167](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46208319167), which the frozen criteria closed REJECTED. This source-engineering session did not count as another backtest.

## Evidence reconciled

### Completed stratified pilot

[Run 46228996831](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46228996831) completed successfully:

- 265 PDFs, covering one lower-median statement date per month plus historical/schema-transition anchors.
- All 265 PDF bodies were available, filename dates matched, Table I balances parsed, API balances matched within USD 1 million, ETags matched the body MD5, and API/Table I/Table II reconciliations passed.
- The sampled detail API returned 24,878 rows over 265 one-date windows, with zero duplicates or missing sampled dates.
- The technical pilot passed, but `source_acceptance=NOT_ACCEPTED`. This is a current-archive parser/consistency result, not proof of first-release status or revision history.

### Failed full-history attempt

[Run 46229992250](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46229992250) executed on the exact authorized main commit `8e0017ee34b5d59b631e12c2bbd9d98844cf987d`.

- The repository admission guard passed and all 79 deterministic tests passed.
- The Operating Cash Balance API completed its 17-page inventory.
- The Deposits/Withdrawals API reported 492 pages, but the full-history path reused the generic 100-page limit. It raised `RuntimeError: dw API pagination exceeds bound: 492 pages` before fetching Table II pages or downloading the 5,312 PDFs.
- The workflow correctly recorded `execution_status=ERROR`, `technical_pilot_status=FAILED`, and `source_acceptance=NOT_ACCEPTED`; the failure artifact was retained.
- This is a demonstrated mismatch between a generic request bound and the known full-history workload. It is not a source HTTP failure, pagination inconsistency, parser failure, or negative research result.

## Repair implemented

- Kept the generic 100-page limit unchanged for ordinary API requests.
- Added a full-history-only 600-page ceiling for the currently observed 492-page Table II history.
- Added a 1,000,000,000-byte cumulative API-response ceiling, in addition to the existing per-response bound.
- Exposed cumulative response bytes in the manifest.
- Added deterministic tests for the observed 492-page scale, the unchanged generic 100-page fail-closed limit, and the cumulative byte ceiling.

The rerun is authorized only as recovery from this materially corrected bound. It must still execute the exact main commit through PR #15's fixed command bridge and retain the workflow's 90-minute timeout, source provenance and failure semantics.

## Research decision

Keep `QFR-2026-11-29-TGA-CASH-FLOW-SHOCK-EQUITY-VOL-01` at **IDEA — NOT ADMITTED**. Even a successful 5,312-PDF current-snapshot extraction cannot prove that the archived PDF bytes are the first published vintage or reveal replacements/revisions. Embedded CreationDate/ModDate remain unauthenticated document metadata; HTTP Last-Modified remains hosting metadata. Do not start a model or backtest.

## Daily KPI

**MET** by the distinct BGCR real-data forecast [run 46208319167](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46208319167). No additional backtest was run.

## VERIFIED

- Current main, README, tree, registry and active workflow inventory.
- Owner-authenticated PR #15 control surface remains open/draft.
- Run 46228996831's 265/265 technical pilot results and 24,878-row sampled detail reconciliation.
- Run 46229992250's 79-test pass, 17-page OCB completion and exact 492-page bound failure.
- The code change keeps the normal 100-page limit and introduces separate full-history page/byte ceilings.

## UNVERIFIED / BLOCKED

- The full 492-page Table II response has not yet been retrieved.
- No full-history PDF bodies have yet been downloaded; the 5,312-document audit remains pending.
- Archive-wide first-release status and revision history remain unknown.
- The TGA predictive hypothesis remains unadmitted; no model/backtest exists.

## RESEARCH VS. OPERATIONS

Approximately 15% source-evidence interpretation and 85% bounded workflow/engineering recovery. No raw market observations or PDFs were committed to Git; the workflow persists metadata only. No paid data, live orders or capital deployment.

## NEXT

1. Verify the atomic commit and admission-guard run.
2. Trigger the exact authorized `/qfr-extract-tga-pdf-full-history` command once on the corrected main SHA.
3. Inspect the resulting run, artifact and persisted metadata; distinguish execution success, technical gate and source acceptance.
4. If the full archive snapshot passes, keep the TGA candidate unadmitted until first-release/revision-history and publication-time policy are independently defensible.
