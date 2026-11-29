# Session report — Treasury TGA parser revalidation and source-vintage disposition

- Session ID: `session-tga-parser-revalidation-assessment`
- Timestamp: `2026-11-29T12:57:10Z`
- Starting main: `cb7a6d5506ffd71052a538c7b9fd181881620a12`
- Objective: reconcile the latest bounded parser-revalidation run, update stale workstream state, and determine whether official Treasury documentation establishes an authoritative historical first-release/revision route.

## Research and source-feasibility output

The bounded parser revalidation [workflow run 46262655536](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46262655536) completed successfully against the pinned full-history artifact from run [46230863808](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46230863808).

- Source commit executed: `c2b5501bdd0e76a7fe3beb43206937a2378e22ad`.
- Both `revalidate` and `persist-evidence` jobs succeeded.
- The workflow verified the pinned artifact SHA-256 `e506f9e8716a3ba89ef517dbe7ef32e39453396c0b1e050d0ff321febbcd78ea` and manifest SHA-256 `00d52c3a56fcad18f866fb8eabaa2c8cb6e0adb1765aee964e390b8692276c48`.
- The source artifact represents 5,312 statement dates and is 421,050,898 bytes. The revalidation replayed only the five parser-affected PDFs; it did not redownload or rerun the full 5,312-document audit.
- Pinned parser runtime: `pypdf==6.1.3`.
- Admission guard and deterministic suite: **97 tests passed**.

### Parser revalidation

All five previously parser-failing dates now pass the bounded replay:

| Statement date | Extraction mode | Result |
|---|---|---|
| 2008-03-12 | plain text | PASSED |
| 2023-10-02 | layout | PASSED |
| 2024-09-30 | layout | PASSED |
| 2025-09-30 | plain text | PASSED |
| 2026-09-30 | layout | PASSED |

For each date, the pinned PDF hash, filename/statement-date match, required table presence, timing-note check, applicable balance comparison and API Table I/Table II reconciliation passed. The 2008 legacy case correctly validates the historical aggregate-balance path; it does not invent modern Table I flow fields that are absent from that old schema.

This closes the **targeted parser-revalidation subtask**, not the full-history source-acceptance gate.

### API/PDF discrepancies remain unresolved

The replay preserved the existing 32 million USD rounding tolerance and found the same two material discrepancies:

| Date | PDF Table II deposits / withdrawals | Current API detail deposits / withdrawals | API minus PDF |
|---|---:|---:|---:|
| 2015-02-17 | 100,767 / 139,353 | 100,769 / 138,215 | +2 / -1,138 |
| 2016-02-08 | 20,233 / 13,214 | 20,015 / 13,217 | -218 / +3 |

Amounts are USD millions. The corresponding API net-flow residuals against the PDF Table I balance changes are **-1,141m** for 2015-02-17 and **+221m** for 2016-02-08, both outside the unchanged 32m tolerance.

The PDFs contain a disclosure that detail rounded in millions may not add to totals. That establishes a caveat, not the exact cause of these observed differences; it is not sufficient evidence to classify a 1,138m or 218m difference as ordinary rounding. No tolerance was widened and no row-level cause or revision history was inferred.

### Historical publication-time and vintage screen

The official [Fiscal Data DTS dataset page](https://fiscaldata.treasury.gov/datasets/daily-treasury-statement/) documents daily release cadence, the current dataset date range and last-updated date, a current published-report date, and defines `record_date` as the date the data was published. It does not expose an archive-wide per-record first-release timestamp, as-of snapshot series or revision log in the public dataset metadata/API documentation.

The [Treasury cash and debt forecasting page](https://home.treasury.gov/policy-issues/financial-markets-financial-institutions-and-fiscal-service/cash-and-debt-forecasting) states that the DTS is available by 4:00 p.m. the following business day. The page does not specify a timezone or establish a date-specific historical publication timestamp for each archived statement.

The dataset page also notes that most published-report copies come from the Treasury Library collection with assistance from Stanford University Libraries and Google Books. This is useful archive-provenance context, but it does not authenticate first-publication time or prove that a particular historical PDF is the first released version.

The five PDFs still lacking the following-business-day 4 p.m. note are:
- 2011-12-23
- 2011-12-27
- 2012-01-30
- 2012-01-31
- 2012-04-27

The exact timezone for the general 4 p.m. statement remains unspecified. No authoritative archive-wide first-release or revision-history contract was found in the official public documentation reviewed during this session.

## Research decision and KPI

Keep `QFR-2026-11-29-TGA-CASH-FLOW-SHOCK-EQUITY-VOL-01` at **IDEA — NOT ADMITTED / PARKED**. Parser correctness is improved, but source acceptance remains `NOT_ACCEPTED`. No preregistration, model implementation or backtest is authorized.

The 2026-11-29 daily real-data backtest minimum was already met by the distinct BGCR repo-rate dispersion forecast [run 46208319167](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46208319167), which was closed REJECTED under its frozen criteria. This parser replay is source-feasibility/engineering evidence and does **not** count as another backtest or daily KPI item.

## Verified

- Run 46262655536 completed with both jobs successful and exact dispatch provenance checks passed.
- The pinned 5,312-statement artifact and manifest hashes matched.
- All five targeted parser-affected dates passed their bounded checks.
- The workflow ran 97 deterministic tests successfully.
- The 2015 and 2016 API/PDF aggregate differences remain outside the frozen tolerance.
- The five historical timing-note gaps remain.
- Official Treasury documentation supports a general next-business-day availability statement but does not establish historical per-date timestamps, timezone or archive-wide revision history.

## Unverified / blocked

- The exact row-level cause of the 2015 and 2016 API/PDF discrepancies.
- Whether any historical PDF was replaced after first publication.
- First-release timestamps and revision history across the archive.
- A defensible timezone-specific point-in-time availability policy for all dates.
- Any predictive value or trading edge from TGA-derived features.

## Next

1. Do not repeat the five-date parser replay or redownload the 5,312-document archive merely to restate the same result.
2. Keep the TGA candidate unadmitted. Reopen source-vintage work only if an authoritative first-release archive, revision log, or date-specific publication-time record becomes available.
3. Preserve the two accounting discrepancies and five missing-note dates without weakening thresholds.
4. Move research effort to a materially different, source-feasible hypothesis rather than allowing this blocked candidate to stall independent work.
5. No live orders, capital deployment or strategy promotion.

## Research versus operations

- Research output: no new predictive hypothesis or backtest this session; the daily KPI was already satisfied.
- Source-feasibility output: five parser defects revalidated as fixed, with source acceptance still blocked.
- Operations: reconciled the workflow, inspected official source documentation, and updated the registry/README/session journal.
