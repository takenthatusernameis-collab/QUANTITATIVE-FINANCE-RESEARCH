# CFTC TFF concentration breadth -> VIX realized variance

- Status: CLOSED — REJECTED under the frozen forecasting specification
- Hypothesis ID: QFR-2026-12-02-CFTC-TFF-TOP4-BREADTH-VIX-RV-01
- Difficulty: MEDIUM; 1 admitted implementation cycle plus pre-backtest alignment amendment A1
- Timebox start (UTC): 2026-12-02T00:27:41Z
- Final disposition (UTC): 2026-12-02T00:37:01Z
- Source-feasibility candidate: QFR-2026-12-01-CFTC-TFF-TOP4-CONCENTRATION-VIX-RV-01
- Source tier: PROVISIONAL_ACCEPTED; empirical evidence tier remains PROVISIONAL
- Source preflight: [run #46777107042](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46777107042)
- Pre-backtest alignment diagnostic (no model executed): [run #46779620761](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46779620761)
- Final real-data backtest: [run #46780148747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148747)
- Final repository admission guard: [run #46780148782](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148782)
- Result manifest: [result.json](../reports/generated/cftc-tff-top4-breadth-vix-rv/46780148747/result.json)
- Independent audit: [independent_audit.json](../reports/generated/cftc-tff-top4-breadth-vix-rv/46780148747/independent_audit.json)
- Preregistration and amendment A1: [PREREGISTERED-QFR-2026-12-02-CFTC-TFF-TOP4-BREADTH-VIX-RV-01.md](../research/PREREGISTERED-QFR-2026-12-02-CFTC-TFF-TOP4-BREADTH-VIX-RV-01.md)
- Completion report: [2026-12-02T003701Z_session-cftc-tff-breadth-vix-rv-final-disposition.md](../reports/sessions/2026-12-02/2026-12-02T003701Z_session-cftc-tff-breadth-vix-rv-final-disposition.md)

## Frozen hypothesis

Cross-market breadth of unusually high CFTC TFF top-four gross long or short concentration predicts next-five-session VIX-index realized variance beyond HAR-RV(1,5,22). The feature, target, 8-calendar-day inferred availability lag, source snapshots, model, chronological split, purge rule, five support criteria and bootstrap settings remained frozen. Amendment A1 clarified the already-required non-overlap filter before any model result was produced or inspected.

## Final sample and source evidence

- 91 unique contract markets; 574 mature report dates after 156 prior valid weekly reports and a minimum 10-market panel.
- 571 complete post-lag five-session origins before overlap filtering.
- 73 later origins excluded because their five-session VIX target windows overlap an earlier retained window; three additional origins have incomplete forward windows.
- 498 non-overlapping model origins: 297 train, 99 validation, 100 test; two boundary observations purged.
- 496 forecast rows persisted because purged observations are not forecast rows.
- CFTC TFF: 32,931 valid rows; zero duplicate report-date/contract keys; zero missing top-four concentration values; frozen SHA-256 d8630a18361c7a009f090e9f3bb5f01ba6d6d98f7ccc316676ae52968d721077.
- Cboe VIX: 3,657 valid unique daily closes from 2010-07-20 through 2024-12-31; frozen SHA-256 acccc015bd21c0e497543fa9c0707a65a08fbc1165463ea63fdb9c9d50cd699e.
- Source tier remains PROVISIONAL: no complete immutable CFTC first-release vintage archive or exhaustive historical release-date list; Cboe VIX CSV has no immutable revision log; the eight-day lag is conservative but inferred.

## Final result

| Measure | Validation | Test |
|---|---:|---:|
| Baseline RMSE | 0.99995263 | 1.05415285 |
| Augmented RMSE | 0.99300701 | 1.05404265 |
| RMSE improvement | +0.6946% | +0.01045% |
| Baseline MAE | 0.78086031 | 0.80095898 |
| Augmented MAE | 0.77662376 | 0.80238433 |

- Standardized breadth coefficient: -0.03166878 (wrong sign).
- Paired test squared-error improvement mean: +0.0002323145.
- 95% moving-block bootstrap interval: [-0.00779669, +0.01309577], crossing zero.
- Validation and test RMSE improvements both fall below the preregistered 1% minimum.
- Sample-count criterion passes; the other four support criteria fail.

**Disposition: REJECTED under the frozen forecasting specification.** The source screen remains PROVISIONAL_ACCEPTED; this is a performance rejection of the frozen forecast hypothesis, not a source-data rejection. The result is not causal evidence and is not a trading edge.

## Independent reconciliation

All 496 persisted forecast rows were read independently. RMSE and MAE for train, validation and test were recalculated from actual targets and predictions; maximum absolute differences from the result manifest were below 7e-16. The test paired-loss mean was independently reproduced to floating-point precision. The 2,000-replication, four-observation moving-block bootstrap using NumPy seed 20261202 reproduced the manifest interval exactly.

## Closure

- 2 December daily research minimum: ACHIEVED by this one new real-data backtest. The earlier alignment diagnostic does not count.
- No parameter tuning, validation/test refit, test-sample reuse or additional same-hypothesis variant was performed.
- No live trading or capital deployment occurred.
- Preserve the result and all source/derived datasets. Do not reopen this hypothesis or create cosmetic parameter variations. A materially different question requires a new hypothesis ID, a fresh preregistration and untouched confirmation data.
