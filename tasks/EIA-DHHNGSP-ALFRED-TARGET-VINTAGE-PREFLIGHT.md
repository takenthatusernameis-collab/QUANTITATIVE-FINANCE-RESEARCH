# Closed source task — EIA DHHNGSP ALFRED initial-release target-vintage preflight

- **Status:** CLOSED — INCONCLUSIVE/INFEASIBLE (the frozen ALFRED initial-release completeness gate failed)
- **Priority:** High
- **Task type:** Source feasibility only; not a quantitative hypothesis
- **Started:** 2026-12-01T05:23:45Z
- **Maximum substantive cycles:** 1 bounded preflight cycle, with only materially different repair attempts for demonstrated implementation defects
- **Original hard deadline:** 2026-12-02T08:00:00Z (closed early on 2026-12-01 after the single bounded source-feasibility cycle)
- **Closure outcome:** The archive and schema were retrieved, but the complete initial-release target panel failed the frozen completeness gate. The exact-first-vintage alternate representation confirmed the missing/zero observations and recovered none. Preserve the evidence; do not repeat the unchanged route, substitute current values or extend automatically.

## Objective

Determine whether ALFRED's DHHNGSP **Observations, Initial Release Only** output can provide a defensible date-level point-in-time target series for the existing EIA regional-storage source screen. The current EIA spot target is current-vintage and remains unaccepted. This task does not admit or preregister the hypothesis.

Candidate hypothesis (still IDEA — NOT ADMITTED): `QFR-2026-12-01-EIA-REGIONAL-STORAGE-SHOCK-GAS-SPOT-VOL-01`.

## Source evidence motivating the task

- [ALFRED DHHNGSP series page](https://alfred.stlouisfed.org/series?seid=DHHNGSP): daily Henry Hub Natural Gas Spot Price, source EIA, units dollars per million BTU; series metadata dates begin 2014-12-10.
- [ALFRED Natural Gas Spot and Futures Prices release page](https://alfred.stlouisfed.org/release?rid=342): release metadata dates begin 2014-12-17.
- Use **2014-12-17** as the conservative tracking boundary, the later of the two dates. Treat observations whose initial-release date is on or before that boundary as initial-ingestion/backfill, not contemporaneous first releases.
- [ALFRED download documentation](https://alfred.stlouisfed.org/help/downloaddata) says Initial Release Only contains first-released values and their `realtime_start_date`.
- [ALFRED help](https://alfred.stlouisfed.org/help) says observations are typically added within one business day; release dates use the source's actual date when available, then a data-provider date, then the date the series first became available in FRED. Original-source verification is performed when possible, but some series use third-party data services.
- ALFRED dates are date-only. They do not prove an intraday Refinitiv assessment cutoff.

## Required work

1. Extend the existing bounded EIA source-preflight path; do not create a duplicate recurring workflow or a second data-capture schedule.
2. Retrieve the DHHNGSP ALFRED download form, series page and release page. Select **all** available vintage dates through the preflight date, not just the latest vintage. Request the Initial Release Only output and preserve the exact ZIP as a workflow artifact before parsing.
3. Record source URLs, HTTP status, content type, response bytes, SHA-256 hashes, form method/parameter names, selected vintage-date count/range/hash, archive members, CSV headers, row count and observation/realtime date ranges.
4. Parse the live CSV schema by column names. Accept `period_start_date` or `observation_date` for the observation key, `DHHNGSP` or `value` for the price, and `realtime_start_date` for the initial-release date. Reject ambiguous/missing columns, invalid dates, non-finite values and duplicate observation dates.
5. Reconcile ALFRED first-release observations against the current EIA spot snapshot. Report exact matches, differences, missing dates, missing values, release-lag distribution and any non-monotone realtime-start sequence. Preserve initial values; never overwrite them with current values.
6. Apply the 2014-12-17 conservative tracking boundary. Exclude first-release rows dated on or before that boundary from contemporaneous-vintage claims.
7. Rebuild the existing target definition using ALFRED initial-release values: the WNGSR release-date daily close is the baseline, followed by the next five weekday observations. All six values must have `realtime_start_date` **strictly later** than the WNGSR release date. Exclude same-day vintages because date-only metadata cannot order them relative to the 10:30 a.m. ET WNGSR release. Require exactly five daily log returns; do not forward-fill, interpolate, substitute current-vintage prices, or bridge missing observations.
8. Preserve the existing holiday/co-release exclusions. Report sample-regime counts and the 2018/2024 transition windows separately. At least 200 complete, date-level-valid five-return windows are required for provisional target-source feasibility.
9. Add deterministic regression tests for schema variants, missing/duplicate/invalid rows, first-release versus current-value differences, the 2014-12-17 backfill boundary, same-day vintage exclusion, strict post-event release dates, missing-observation failure, and exact five-return construction.
10. Persist only the metadata manifest to Git. Keep the ZIP/CSV outside Git in the workflow artifact. Do not create a recurring capture or holdout.

## Acceptance and stop conditions

- **Target vintage status:** `PROVISIONAL_DATE_LEVEL` only if the complete initial-release panel reconciles without duplicate/missing/invalid target observations and at least 200 target windows pass the strict post-event date gate. Otherwise `NOT_ACCEPTED`.
- **Overall EIA source acceptance:** remains `NOT_ACCEPTED` even if the ALFRED target panel passes. Exact Refinitiv assessment cutoff/date-label semantics, the full historical WNGSR publication calendar, transition-exclusion sensitivity and incremental novelty are separate gates.
- Do not infer same-day availability from a date-only ALFRED value. Do not infer source-publication time from Git metadata, file metadata or the FRED update timestamp.
- Do not inspect forecast metrics, fit a model, run a backtest, write a preregistration, start a hypothesis timebox, or admit the EIA hypothesis during this task.
- If ALFRED returns an access restriction or the required vintage panel is incomplete, do not repeat the same request unchanged. Record the exact failure, try only a materially different authorized representation if one is independently available, and otherwise close the source task at expiry.

## Required handoff

Update the EIA source manifest, the EIA source-screen section in `README.md`, the hypothesis registry's evidence note (without changing the IDEA — NOT ADMITTED disposition), this task's status, and a timestamped session report. State separately what was technically retrieved, what was reconciled, what remains unverified, and whether the target source is only provisional at date-level.


## Final execution and disposition — 2026-12-01T07:00:45Z

**Exact-SHA execution:** [EIA source-preflight run #46593778196](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46593778196), source commit `7874397b77b75be680582be0cd96bc41b6055bbd`. The preflight and evidence-persistence jobs succeeded. The final [manifest](../reports/generated/eia-ngs-regional-storage-source-preflight/46593778196/preflight.json) records `execution_status=COMPLETED`, `source_acceptance=NOT_ACCEPTED` and `target_vintage_status=NOT_ACCEPTED`. The workflow artifact (ID `15461160575`) preserves the ZIP archives; only metadata was committed to Git.

All 617 available ALFRED vintage dates were selected in two batches (450 and 167). The two Initial Release Only CSV batches contain 3,118 rows, with no duplicate observation dates. The conservative 2014-12-17 tracking boundary leaves 3,113 rows. Of 3,006 current-snapshot dates compared, 2,985 match and 21 differ. Four current-snapshot dates have blank initial-release values (2019-11-29, 2020-07-02, 2020-12-31, 2021-10-11). Nine target-period observations contain zero first-release values; a tenth zero (2018-01-05) is outside the target sample. The exact-first-vintage New and Revised cross-check covered all 13 affected observations, confirmed nine zeros and four blanks, and recovered none. No current-vintage substitutions or synthetic fills were used.

The date-level strict target reconstruction contains 324 complete five-return windows, release dates 2015-12-03–2026-04-16. Ten incomplete target windows were excluded. The 324 windows exceed the numerical 200-window minimum, but the frozen acceptance rule also requires a complete panel with no missing or invalid target observations. That condition failed; the target remains NOT_ACCEPTED. ALFRED date-only vintages do not establish the intraday Refinitiv cutoff or exact source-publication clock. Overall EIA source acceptance remains NOT_ACCEPTED for additional calendar, transition, target-timing and novelty gates.

**Disposition:** close this exact source route as INCONCLUSIVE/INFEASIBLE under the frozen criteria. This is not a forecast-performance NO-GO. Keep candidate `QFR-2026-12-01-EIA-REGIONAL-STORAGE-SHOCK-GAS-SPOT-VOL-01` at IDEA — NOT ADMITTED. No model, forecast metrics, backtest, preregistration or hypothesis timebox was created. The 2026-12-01 daily real-data backtest minimum had already been met by [H.4.1 run #46545607461](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46545607461).

The next wake-up should discover a materially distinct source-feasible research direction. Do not rerun the same ALFRED representation or weaken the completeness gate.
