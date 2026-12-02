# Session report — CFTC TFF concentration breadth / VIX final disposition

- Session timestamp (UTC): 2026-12-02T00:37:01Z
- Hypothesis: QFR-2026-12-02-CFTC-TFF-TOP4-BREADTH-VIX-RV-01
- Source preflight: [#46777107042](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46777107042)
- Initial alignment diagnostic, no model run: [#46779620761](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46779620761)
- Final real-data backtest: [#46780148747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148747)
- Final admission guard: [#46780148782](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148782)
- Result manifest: reports/generated/cftc-tff-top4-breadth-vix-rv/46780148747/result.json
- Independent audit: reports/generated/cftc-tff-top4-breadth-vix-rv/46780148747/independent_audit.json

## Source and alignment

The final exact-SHA source preflight remained PROVISIONAL_ACCEPTED. It recorded 32,931 valid CFTC TFF rows, 91 unique contract markets, 574 mature report dates and 571 complete post-lag origins. The Cboe VIX snapshot contains 3,657 valid unique daily closes from 2010-07-20 through 2024-12-31.

The first admitted-code run passed its deterministic tests and reproduced the pinned sources, but did not execute the model. It exposed an incorrect equality check between 571 complete post-lag origins and the final non-overlapping model sample. Seventy-three later origins overlap a previously retained five-session VIX target window, and three further mature origins have incomplete forward windows. The pre-backtest amendment A1 froze 498 non-overlapping model origins (297 train, 99 validation, 100 test; two purged). No model result had been produced or inspected when A1 was frozen.

## Final empirical result

The augmented HAR-RV(1,5,22) model added the single cross-market breadth feature. The source and alignment gates passed; the model ran on 498 eligible origins.

| Measure | Validation | Test |
|---|---:|---:|
| Baseline RMSE | 0.99995263 | 1.05415285 |
| Augmented RMSE | 0.99300701 | 1.05404265 |
| RMSE improvement | +0.6946% | +0.01045% |
| Baseline MAE | 0.78086031 | 0.80095898 |
| Augmented MAE | 0.77662376 | 0.80238433 |

- Standardized breadth coefficient: -0.03166878035397362.
- Paired test squared-error improvement mean: +0.00023231453592482965.
- 95% moving-block bootstrap interval: -0.007796693129412972 to +0.013095768489817632.
- Bootstrap: 2,000 replications, four-weekly-observation blocks, NumPy seed 20261202.
- Validation and test RMSE improvements were below the required 1%.
- The coefficient had the wrong sign and the bootstrap interval crossed zero.
- Minimum sample counts passed. Four of five support criteria failed.

Disposition: REJECTED under the frozen forecasting specification. The source itself was not rejected; its evidence ceiling remains PROVISIONAL.

## Independent reconciliation

All 496 persisted forecast rows were read independently. RMSE and MAE were recalculated from actual targets and baseline/augmented predictions for each split. The maximum absolute difference from the result manifest was below 7e-16. The paired test-loss mean was independently reproduced to floating-point precision. The 2,000-replication moving-block bootstrap was independently rerun from the 100 test observations using the preregistered seed and block length; its 95% interval exactly matched the result manifest.

The original result, forecast rows, feature panel, market-level feature panel, VIX panel and exclusion list remain unchanged. The separate independent audit JSON records the recalculated metrics and sample counts.

## Daily production and boundaries

The 2 December daily research minimum is achieved by this one genuinely new real-data backtest. The earlier alignment diagnostic does not count. The rejected result is valid empirical knowledge and remains in the registry.

No parameter tuning, validation/test refit, test-sample reuse, cosmetic variants, live orders or capital deployment occurred. The hypothesis is closed. A materially different question requires a new hypothesis ID, a new preregistration and untouched confirmation data.
