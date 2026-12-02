# MEDIUM implementation and empirical-evaluation task — SOFR volume / EFFR-SOFR basis variance

**Hypothesis ID:** `QFR-2026-12-02-NYFED-SOFR-VOLUME-ANOMALY-EFFR-SOFR-BASIS-RV-01`  
**Status:** CLOSED — INCONCLUSIVE under frozen criteria; 4/4 substantive cycles completed on 2026-12-02  
**Difficulty:** MEDIUM  
**Timebox start (UTC):** 2026-12-02T14:49:01Z  
**Maximum substantive cycles:** 4  
**Hard implementation deadline (UTC):** 2026-12-05T14:49:01Z  
**Hard final conclusion deadline (UTC):** 2026-12-07T14:49:01Z  
**Preregistration:** [frozen hypothesis specification](../research/PREREGISTERED-QFR-2026-12-02-NYFED-SOFR-VOLUME-ANOMALY-EFFR-SOFR-BASIS-RV-01.md)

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


## Final disposition — 2026-12-02

**CLOSED — INCONCLUSIVE; evidence tier PROVISIONAL.** The four planned substantive outputs are complete:

1. **Implementation acceptance:** final run [#46909164953](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46909164953) passed the source/model deterministic suites and network-free synthetic end-to-end acceptance.
2. **Empirical execution:** the same exact-SHA run fetched the accepted SOFR/EFFR sources, matched both raw-body hashes to the cycle-2 source manifest, evaluated the frozen 406-origin sample, and preserved raw responses in [30-day artifact #15619144769](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46909164953/artifacts/15619144769). The metadata-only result is [forecast.json](../reports/generated/sofr-volume-basis-forecast/46909164953/forecast.json).
3. **Independent audit:** raw-body hashes, 406 origins, strict future alignment, split/purge counts, zero cross-partition target-return overlap, OLS predictions/metrics and the seeded 2,000-draw bootstrap were independently recalculated from the downloaded raw artifact. All reported metrics matched to floating-point precision.
4. **Disposition:** the validation and test RMSEs are respectively 1.0085% and 1.5969% worse for the augmented model. The test paired MSE-improvement bootstrap 95% interval is [-0.080063, -0.027243]. The standardized training volume coefficient is +0.081133. Promotion criteria fail; the preregistered NO-GO conjunction does not trigger because the coefficient is positive. The frozen disposition is therefore INCONCLUSIVE, not NO-GO.

The current-vintage NY Fed API limitation remains binding: quarterly historical SOFR volume revisions prevent a genuine point-in-time claim. The result is retrospective, provisional and forecast-only. It is related to the prior OFR collateral-wedge/SOFR tail-dispersion study; the results are not independent discoveries. No tuning, strategy ranking, PnL, live use or deployment is authorized.

The initial exact-source attempt [#46908917212](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46908917212) failed during direct module import. The repair in [commit 3728444](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/372844472196dee15731e225d361e40a0d595873) passed admission guard [#46909029087](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46909029087). Final execution and evidence persistence both passed in run #46909164953. No automatic extension or timebox reset occurred.
