# Session report — Treasury full-history audit failure triage

- Session ID: `session-tga-full-history-audit-triage`
- Timestamp: `2026-11-29T08:04:27Z`
- Starting main: `7ed803a9f6f60fe34b9297cc18d8a13a00c5514e`
- Objective: reconcile the completed full-history Treasury DTS PDF audit, distinguish parser defects from genuine historical/source gaps, add regression protection and preserve the fail-closed research decision.

## Repository and execution state

- Re-read the current README wake-up contract and reconciled main, the full-history audit, the hypothesis registry, Actions runs and control surface.
- Main began at `7ed803a9`; the current control PR #15 remained open and draft. No queued or running Actions jobs were present before this session's test commit.
- The full-history workflow [46230863808](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46230863808) completed both acquisition and persistence jobs successfully. Its overall workflow success means the audit ran and its evidence was persisted; it does **not** mean the source technical gate passed.
- The 2026-11-29 daily real-data backtest minimum was already met by the distinct preregistered BGCR repo-rate dispersion forecast [46208319167](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46208319167), which was closed REJECTED under its frozen criteria. No additional backtest was run and no daily KPI was manufactured.

## Full-history audit facts

The persisted [summary](../../generated/treasury-tga-pdf-full-history/46230863808/summary.json) records:

- `execution_status=COMPLETED`
- `technical_pilot_status=FAILED`
- `source_acceptance=NOT_ACCEPTED`
- 5,312 statement dates from 2005-10-03 through 2026-11-25.
- 5,312/5,312 PDF bodies available, filename-date matches and ETag/body-MD5 matches.
- Operating Cash Balance API: 16,810 rows over 17 pages, zero duplicates.
- Deposits/Withdrawals API: 491,649 rows over 492 pages and 267,688,238 response bytes; zero duplicate rows, 5,312 unique dates, no missing or extra statement dates.
- 5,311 complete PDF Table I balance parses; 5,312 Table II sections; 5,307 PDFs contain the 4 p.m. following-business-day note; 5,310 API Table I/Table II reconciliations pass.
- The gate reports 12 failed statement dates and 13 failure instances because 2008-03-12 has two failure reasons.

## Failure triage

### Parser defects addressed in main

1. **2008-03-12 legacy balance row.** The PDF lays out the `Total Operating Balance` label and its four values on separate extracted lines. The earlier parser assumed same-line values. Main commit [7ed803a](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/7ed803a9f6f60fe34b9297cc18d8a13a00c5514e) changed the bounded row extraction to span line breaks and corrected its regression fixture. The expected closing/opening values are 15,967m/20,788m.

2. **2023-10-02, 2024-09-30, 2025-09-30 and 2026-09-30 superscript markers.** The PDFs place a footnote marker `1/` immediately after, or separated by layout whitespace from, the opening/closing balance label. The previous escaped regular expression did not remove the marker; the numeric parser could then read the marker's `1` as the balance. Commit 7ed803a corrected the regular expression and the amount parser's negative lookahead. New pilot-path tests cover both attached and whitespace-separated markers.

These parser repairs are regression-tested on main, but the original 5,312-document audit has **not** been rerun on the repaired commit. Do not silently rewrite the old run's manifest or claim that the full-history gate now passes.

### Genuine historical timing-note gaps

The following PDFs do not contain the exact 4 p.m. following-business-day note anywhere in their extracted full text:

- 2011-12-23
- 2011-12-27
- 2012-01-30
- 2012-01-31
- 2012-04-27

This is an absence in the archived document bodies, not a failed word-splitting or layout extraction. Keep the publication-timing gate fail-closed for these dates. Do not infer the historical publication time from the statement date, the current Treasury webpage or HTTP Last-Modified.

### Genuine API/PDF flow-reconciliation discrepancies

The two remaining accounting failures exceed the existing rounding tolerance and must not be hidden by widening it.

| Date | PDF Table I balance change | PDF Table II net change | Current API detail net flow | Residual vs API | Tolerance |
|---|---:|---:|---:|---:|---:|
| 2015-02-17 | -38,587m | -38,586m | -37,446m | -1,141m | 32m |
| 2016-02-08 | +7,019m | +7,019m | +6,798m | +221m | 32m |

The PDF's own published Table I and Table II totals reconcile within rounding. The current API detail-row sums do not: on 2015-02-17, API deposits/withdrawals are 100,769m/138,215m versus PDF totals 100,767m/139,353m; on 2016-02-08, API totals are 20,015m/13,217m versus PDF totals 20,233m/13,214m. This is consistent with a source-vintage or current-API data discrepancy, but the exact row-level cause and revision history are not established. Treat it as unresolved source inconsistency, not a parser error or permission to relax the reconciliation.

## Regression tests and verification

Added four tests to `research/test_treasury_tga_pdf_vintage_pilot.py`:

- The pilot's best-effort parser recovers the 2008 multiline legacy aggregate row.
- Superscript markers separated from balance labels by layout whitespace are removed before numeric parsing.
- A historical PDF missing the publication note remains a gate failure.
- The observed 2015/2016 API/PDF residuals remain failures at the 32m tolerance.

Commit: [dc0fe80](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/dc0fe80e16b65840e65dffad4a16e41a5b29ad01).

Admission-guard/regression run [46240857326](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46240857326) completed successfully. Its log reports **91 tests passed**, including all four new tests. The current main commit is the test commit above.

## Research decision

Keep `QFR-2026-11-29-TGA-CASH-FLOW-SHOCK-EQUITY-VOL-01` at **IDEA — NOT ADMITTED**. No preregistration timebox, model or backtest is authorized while the source acceptance gate remains unmet.

Even a repaired technical audit cannot establish first-release status or complete revision history from a current archive snapshot. Embedded CreationDate/ModDate are unauthenticated document metadata; HTTP Last-Modified is hosting metadata. The five historical timing-note gaps and two API/PDF accounting discrepancies remain material.

## VERIFIED

- Full-history workflow completion and persisted summary for run 46230863808.
- 5,312 PDF bodies, filename matches and ETag/MD5 matches; full API date coverage and zero duplicates.
- Exact 12 failed dates and failure categories from the persisted summary.
- Full-text absence of the publication note in the five listed historical PDFs.
- PDF-published totals and API detail-row sums for the two reconciliation failures.
- Main parser repair commit 7ed803a and successful regression run 46239683261.
- New triage tests and successful 91-test run 46240857326.
- PR #15 remains open/draft; no concurrent workflow was running at the start of this session.

## UNVERIFIED / BLOCKED

- The full 5,312-document audit has not been rerun after parser commit 7ed803a.
- The precise row-level cause of the 2015/2016 API-versus-PDF flow differences.
- Historical publication-time semantics for the five PDFs without the timing note.
- First-release status and archive-wide revision history for all historical PDFs.
- Any predictive value, out-of-sample forecast improvement, causal interpretation or trading edge.

## NEXT

1. Revalidate the five parser-affected dates against the persisted PDF bodies using the repaired main parser; do not rerun all 5,312 downloads merely to check these parser fixes if a bounded reuse path is available.
2. Investigate the 2015-02-17 and 2016-02-08 API/PDF detail mismatches at the individual category/row level. Preserve the 32m tolerance.
3. Keep the five historical timing gaps explicit. Do not infer first-release availability.
4. Keep the TGA candidate unadmitted. If the source gates cannot be resolved within a separately justified timebox, select a materially different, feasible hypothesis rather than repeating the same preflight.
