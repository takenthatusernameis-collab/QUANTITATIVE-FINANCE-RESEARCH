# Session report — asymmetric return shock → forward total RV — 2026-12-12

**Task:** issue #106 / runtime data-access continuation  
**Starting main:** `c93ce5d7ba9ea74feb71f304fd118f2aa3a1579d`  
**Pre-outcome freeze:** [PLAN.md](../../../../research/experiments/20261212-asymmetric-return-forward-rv/PLAN.md), committed before model outcome calculation.  
**Disposition:** TEST_COMPLETED_ADVANCE (forecast-only).

## Execution preparation

The terminal was left in repeated one-second sleep increments for more than six minutes before research execution. Several individual terminal calls reached their execution timeouts before printing the final marker; the elapsed waiting across the repeated increments exceeded the requested duration. The task was refined to verify the exact artifact hash, preserve the complete active cross-margin cohort, freeze one distinct mechanism before outcome calculation, fit a credible HAR-RV baseline, independently reproduce, and prepare one bounded successor.

## Resolving the prior runtime block

The previous session could not materialize the pinned binary candle panel. This session used the already-authorized GitHub Actions artifact download connector for artifact 16212166674 from run 48133793141. The downloaded archive was mounted at `/mnt/data/mexc-pinned-source.zip`; SHA-256 matched the frozen archive value `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`. ZIP integrity test passed (2,372 members; no CRC failure). No new MEXC request or workflow dispatch occurred.

## Candidate screen

| Candidate | Scores (plausibility / distinctness / point-in-time / breadth / OOS / materiality) | Total | Decision |
|---|---|---:|---|
| Asymmetric signed return → future total RV | 2 / 2 / 2 / 2 / 2 / 1 | 11/12 | Selected |
| Dollar-turnover × absolute-return interaction → forward variance | 2 / 0 / 2 / 2 / 2 / 1 | 9/12 | Rejected: overlaps turnover-surprise / volume-pressure work |
| Intraday high-low range share → next-session tail variance | 2 / 0 / 2 / 2 / 2 / 1 | 9/12 | Rejected: overlaps OHLC range-estimator / tail-incidence work |

The selected estimand differs from the prior signed-shock → downside-semivariance target: this test predicts total five-session squared-return variance beyond HAR-RV.

## Empirical result

- Source archive: MEXC run 48133793141 / artifact 16212166674; SHA verified.
- Catalogue: 1,180 observed perpetuals; exact active cross-margin rule retained 1,167.
- Category counts: crypto 776, equity 162, commodity 22, FX 6, unclassified 201.
- Quote counts: USDT 1,095, USDC 41, USD1 21, USD 10.
- Model-ready: 160 contracts (131 crypto, 28 unclassified, 1 commodity).
- Training: 105,491 observations; 2021-01-21 to 2023-12-26.
- OOS: 170,196 observations across 1,068 dates; 2024-01-01 to 2026-12-03.
- Baseline date-first QLIKE: 0.7286533082150248.
- Augmented date-first QLIKE: 0.7264693158669214.
- Difference: −0.0021839923481034224 (−0.29973%).
- 5,000 circular seven-date block bootstrap, seed 20261212: 95% interval [−0.0039349379042512705, −0.00047763994786897745].
- Median signed-return coefficient: +0.3819023564; positive in 65% of model-ready symbols.

The interval is wholly below zero, satisfying the frozen advance criterion. The positive median coefficient points toward inverse asymmetry, not conventional negative-return leverage. Coefficient heterogeneity is material.

## Independent reproduction

A separate standard-library CSV/gzip and NumPy implementation, without pandas or imports from the primary runner, independently rebuilt membership, daily bars, rolling features, target, per-symbol fits, QLIKE and bootstrap. It reproduced all counts and metrics to floating-point precision. See [INDEPENDENT_AUDIT.md](../../../../research/experiments/20261212-asymmetric-return-forward-rv/INDEPENDENT_AUDIT.md).

## Interpretation

This is a small but statistically distinguishable forecast improvement on a current-catalogue survivor cohort. It is not causal evidence, not a leverage-positioning measure, and not a tradable strategy. The target is a daily squared-return proxy rather than intraday realized variance. Historical listing/delisting completeness and source acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.

## Repository actions

Committed:
- frozen PLAN;
- primary runner, results and machine-readable JSON;
- independent stdlib/NumPy reproduction and audit;
- deterministic acceptance test;
- registry and both leaderboard updates;
- README update;
- successor task and issue #107.

Issue #106 is closed as completed after the exact-hash binary access was resolved and the required empirical test and independent audit were executed. No CI pass is claimed unless a corresponding run is separately observed.
