# H.4.1 ALFRED initial-release source reconciliation

**Session UTC:** 2026-11-30T08:44:15Z  
**Repository:** `takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH`  
**Objective:** Complete the bounded ALFRED WRESBAL initial-release source preflight without admitting or backtesting the hypothesis.

## RESEARCH OUTPUT

The ALFRED initial-release feature source is now **PROVISIONALLY_ACCEPTED at date-level only**. The overall candidate remains **NOT ADMITTED**.

The final [preflight run 46384223298](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46384223298) selected all 1,158 vintage dates exposed by the live ALFRED form and returned the complete pinned period, 2018-01-03 through 2026-11-25:

- 465 expected H.4.1 weekly observations; 465 unique initial-release rows.
- Zero missing observation dates, duplicates, missing values, non-finite values, invalid values or unknown unit dates.
- 465 exact matches to the pinned current H.4.1 archive after correct unit normalization and Decimal comparison; zero value mismatches.
- 460 exact ALFRED/official release-date matches and five explicit date discrepancies.
- A 465-row conservative availability-date audit using `max(official H.4.1 release_date, ALFRED realtime_start_date)`.

The five date discrepancies are preserved:

| Observation | Official H.4.1 release | ALFRED realtime start | Effective availability |
|---|---|---|---|
| 2018-01-03 | 2018-01-04 | 2018-01-11 | 2018-01-11 |
| 2018-01-10 | 2018-01-11 | 2018-01-18 | 2018-01-18 |
| 2018-06-13 | 2018-06-14 | 2018-06-21 | 2018-06-21 |
| 2025-04-02 | 2025-04-03 | 2025-04-10 | 2025-04-10 |
| 2025-12-24 | 2025-12-29 | 2025-12-26 | 2025-12-29 |

Four ALFRED dates are seven days later than the official page date; one official page date is three days later than ALFRED. No feature is considered available before either source's asserted date. Maximum conservative delay: seven calendar days.

The ALFRED feature is a weekly average of daily figures, not a Wednesday point-in-time balance. Release-date metadata is date-only for most observations and does not establish intraday availability. Exact SOFR target-vintage/calendar alignment remains unverified.

## HYPOTHESES / RANKING

`QFR-2026-11-30-H41-RESERVE-SUPPLY-SOFR-TAIL-01` is **PARKED — FEATURE SOURCE PROVISIONALLY ACCEPTED / AWAITING INDEPENDENT CONFIRMATION**.

The feature-source gate is provisionally satisfied, but the hypothesis is not admitted. The completed OFR collateral-wedge experiment used the same SOFR target history: train targets 2018-05-03–2023-07-20, validation 2023-07-24–2025-03-19 and test 2025-03-21–2026-11-25 (416 test rows). That test window is not an untouched H.4.1 confirmation set. The H.4.1 source's earlier non-overlapping target span is too short to satisfy the frozen sample minimum, and only a handful of post-2026-11-25 observations currently exist. Therefore no historical H.4.1 backtest may reuse the OFR target window. No preregistration, timebox, model or backtest is authorized until a sufficiently large non-overlapping prospective confirmation sample or materially different target is available, and intraday availability, revision policy, SOFR target-vintage/calendar alignment and incremental novelty are resolved.

## DIAGNOSTIC FINDINGS AND REPAIRS

Three source-contract details were established empirically:

1. The live ALFRED CSV header is `period_start_date,WRESBAL,realtime_start_date`. The parser now accepts `period_start_date` as the observation-period key.
2. ALFRED output type 4 is scoped to the selected vintage dates. Selecting only the latest date returned one row; selecting all 1,158 available dates returned the complete 465-row history. The request now encodes the multi-select as repeated form fields and records the selected-date count, range and hash.
3. The ALFRED series/category listing explicitly labels the unit-history intervals **Release Dates**. The earlier assumption that these ranges were keyed to `observation_date` was incorrect. Unit scaling now follows `realtime_start_date`. Decimal parsing and comparison eliminate floating-point artifacts and correctly handle the 2025-11-12 unit transition.

The initial schema failure [run 46378178626](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46378178626) also showed that the exact ZIP was not preserved when parsing failed. The verified source ZIP is now written before parsing, so a later schema/reconciliation failure leaves the exact source available in the bounded Actions artifact.

## DAILY KPI

**2026-11-30 UTC: SATISFIED** by the completed OFR collateral-wedge/SOFR-dispersion real-data run [46330294220](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46330294220). This source preflight and its engineering repairs are not counted as a backtest. No additional backtest was run.

## CHANGED

- `research/h41_alfred_initial_release_preflight.py`: live schema support, pre-parse ZIP preservation, all-vintage-date selection, release-date unit scaling, Decimal reconciliation and conservative availability alignment.
- `research/test_h41_alfred_initial_release_preflight.py`: regression coverage for the live schema, repeated vintage-date form fields, ZIP preservation on schema failure, release-date unit scaling, Decimal equality and later-of-two availability.
- `research/HYPOTHESIS-REGISTRY.md`: candidate status updated to feature-source provisionally accepted / hypothesis not admitted.
- `README.md`: corrected the unit-history interpretation, documented the full-history result and linked the durable manifest.
- `reports/generated/h41-alfred-initial-release-preflight/46384223298/preflight.json`: persisted source evidence.

Code commit: [eed4cd858c6d18d3061a43e5e51b5fc5a9212817](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/eed4cd858c6d18d3061a43e5e51b5fc5a9212817).  
Evidence persistence commit: [ed1f9eb21831c850ad7b17783849c6855c8ca278](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/ed1f9eb21831c850ad7b17783849c6855c8ca278).

## VERIFIED

- [Admission guard run 46384139345](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46384139345) passed **208 tests**, with four existing optional-dependency skips.
- The final ALFRED target run completed successfully on the exact dispatched source SHA `eed4cd858c6d18d3061a43e5e51b5fc5a9212817`.
- Its metadata manifest was persisted to main by a separate successful persistence job.
- The manifest records the 1,158 selected vintage dates and the source archive SHA-256 `21e611eeda54de364a12c696a94c78e8b7d84b374be1a64d3d1440ef7f8ddb25`.
- The full-history result has no missing/duplicate/invalid rows and all 465 values match the pinned current archive after the corrected release-date scaling.
- The daily KPI run 46330294220 is completed successfully.

## UNVERIFIED / BLOCKED

- Intraday publication availability is not established for most H.4.1 releases.
- The five ALFRED/official date discrepancies remain visible and are handled conservatively, not explained away.
- The current-archive equality check does not prove that the series has never been revised outside this pinned sample or that future revisions cannot occur.
- SOFR target-vintage/calendar alignment and incremental forecasting novelty have not been completed.
- The overall source/candidate remains `NOT_ACCEPTED` / not admitted.


## INDEPENDENT-CONFIRMATION CONSTRAINT

The persisted OFR forecast rows were inspected to establish the exact overlap. Its target windows cover 2018-05-03–2023-07-20 in train, 2023-07-24–2025-03-19 in validation and 2025-03-21–2026-11-25 in test. The H.4.1 feature source overlaps this same SOFR target history. The OFR test period has already been used for a supported forecasting decision and must not be presented as an untouched confirmation sample for the H.4.1 hypothesis. The pre-OFR historical gap is too short to supply the frozen 250-row test minimum; as of this session, the post-2026-11-25 prospective sample is only a handful of observations. The candidate is therefore parked, not rejected: source feasibility is provisionally established, but no honest independent historical confirmation set is currently available.

## RESEARCH VS. OPERATIONS

The research contribution was establishing complete initial-release value coverage and the exact date/unit semantics. Most session effort was source-engineering operations: repairing the parser, request construction, unit normalization, evidence retention, regression tests and durable persistence. No parameter tuning, model selection or empirical backtest was performed.

## NEXT

1. Do not reuse the OFR experiment's SOFR target test window (2025-03-21–2026-11-25) as H.4.1 confirmation; the earlier non-overlapping span is too short and the prospective sample is not yet large enough.
2. If the candidate remains valuable, obtain a sufficiently large future SOFR target sample or define a materially different target that has not already been inspected.
3. Resolve the target series' exact vintage and publication calendar, then define a conservative feature/target lag compatible with the later-of-two availability policy.
4. Verify intraday release timing or use a next-effective-date lag that does not depend on unverified intraday timestamps; freeze the revision policy and assess whether initial-release values remain stable under later ALFRED vintages.
5. Reassess novelty against the completed OFR collateral-wedge experiment and relevant literature. Only if an independent confirmation design is feasible should a preregistration and difficulty-adjusted timebox be created; otherwise keep the candidate parked or replace it.

**Operating conclusion:** this session removed a verified source-ingestion and point-in-time alignment bottleneck. It did not establish a predictive edge.
