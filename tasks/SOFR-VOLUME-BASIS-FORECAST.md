# MEDIUM implementation and empirical-evaluation task — SOFR volume / EFFR-SOFR basis variance

**Hypothesis ID:** `QFR-2026-12-02-NYFED-SOFR-VOLUME-ANOMALY-EFFR-SOFR-BASIS-RV-01`  
**Status:** ADMITTED — implementation in progress, cycle 0/4  
**Difficulty:** MEDIUM  
**Timebox start (UTC):** 2026-12-02T14:49:01Z  
**Maximum substantive cycles:** 4  
**Hard implementation deadline (UTC):** 2026-12-05T14:49:01Z  
**Hard final conclusion deadline (UTC):** 2026-12-07T14:49:01Z  
**Preregsitration:** [frozen hypothesis specification](../research/PREREGISTERED-QFR-2026-12-02-NYFED-SOFR-VOLUME-ANOMALY-EFFR-SOFR-BASIS-RV-01.md)

## Admission basis

The separate LOW source-only task completed 2/2 cycles and reached PROVISIONAL_ACCEPTED. See:
- [Source cycle 1 #46906000381](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46906000381)
- [Source cycle 2 #46906956934](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46906956934)
- [Final source manifest](../reports/generated/nyfed-sofr-volume-basis-source-preflight/46906956934/preflight.json)
- [Closed source task](NYFED-SOFR-VOLUME-BASIS-SOURCE-PREFLIGHT.md)

The source is accepted provisionally only. Historical SOFR volume summary statistics may be revised on a lagged quarterly basis; no immutable first-publication archive is established. The empirical experiment is retrospective and cannot support real-time or deployment claims.

## Frozen work plan

1. **Cycle 1 — implementation acceptance:** implement the preregistered feature/target, exact source-hash validation, fixed OLS models, chronological purged split, paired block bootstrap, deterministic tests and network-free synthetic end-to-end acceptance. No real-data performance inspection before implementation acceptance.
2. **Cycle 2 — empirical execution:** run one exact-SHA empirical forecast against the exact raw source hashes in the accepted cycle-2 manifest; preserve raw responses in a 30-day artifact and persist a metadata-only result manifest.
3. **Cycle 3 — independent audit:** independently recalculate split counts, temporal alignment, baseline/augmented predictions, RMSE/MAE, bootstrap and promotion criteria from the artifact; inspect leakage, revisions and target overlap.
4. **Cycle 4 — disposition:** close as NO-GO, INCONCLUSIVE or PROVISIONAL_FORECAST_PROMOTION exactly under the preregistered rules; update README, registry, queue and evidence report.

## Acceptance and stop rules

- The exact source SHA-256 values must match the accepted cycle-2 source manifest. Any mismatch blocks the empirical run and requires a new source review.
- All deterministic tests and the synthetic end-to-end acceptance must pass before empirical data are evaluated.
- No changes to feature, target, publication lag, model, split, purge, bootstrap, thresholds or related-hypothesis disclosure after validation/test results are observed.
- No missing-date bridging, imputation, overlapping target returns across partitions, training/validation/test leakage or use of validation/test data in standardization.
- The result is a forecast-only experiment. No trading strategy, PnL, execution-cost or live deployment claim is authorized.
- Evidence tier cannot exceed PROVISIONAL because the historical volume feature is current-vintage.
- The earlier of the four-cycle cap or hard deadline governs. If unresolved at expiry, close as INCONCLUSIVE/INFEASIBLE; do not extend or reset silently.
