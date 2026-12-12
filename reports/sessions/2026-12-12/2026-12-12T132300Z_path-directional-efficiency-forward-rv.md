# Session report — path directional efficiency → forward RV

**Date:** 2026-12-12  
**Preparation:** More than six minutes of terminal checkpoints and incremental plan refinement completed before execution.  
**Task:** Issue #107, fresh distinct MEXC hypothesis and empirical test after asymmetric return–variance.

## Execution

Reconciled the current README, issue #107, experiment registry, alpha/predictive leaderboard, ranking policy and prior experiment exclusions. Downloaded the already-retained Actions artifact 16212166674 from run 48133793141; verified exact SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de` and ZIP CRC. No MEXC market-data request, workflow dispatch or external automation change occurred.

A pre-outcome freeze was recorded before outcome calculation. Three candidates were screened; path directional efficiency was selected as a distinct path-geometry mechanism. Range estimators were rejected as overlapping prior OHLC range work; cross-sectional volatility concentration was rejected as overlapping HHI/commonality/tail-breadth work.

## Main result

The 1,167 active cross-margin cohort was retained with all categories and quote denominations. 160 symbols met model readiness (131 crypto, 28 unclassified, one commodity). Training/OOS counts were 105,491 / 170,196 across 1,068 dates. Date-first QLIKE baseline 0.6688209415; augmented 0.6727592957; delta +0.0039383542 (+0.58885%). The 95% seven-date block interval [-0.0006140811,+0.0094761760] crosses zero. Median choppiness coefficient -0.246592; 18.125% positive.

Disposition is TEST_COMPLETED_INCONCLUSIVE under the frozen rule. The point estimate is worse, but the interval crosses zero. Do not reinterpret as a confirmed rejection or reverse the directional hypothesis post hoc.

## Independent audit

A separate stdlib CSV/gzip implementation independently reproduced 160 symbols, 105,491 training rows, 170,196 OOS rows, 1,068 dates, baseline/augmented QLIKE, delta, bootstrap interval, median coefficient and positive coefficient share to floating-point precision.

## Literature and novelty

Mansor, Green & Metcalfe (2018) document directionality as a distinct time-series characteristic and report potential early warning of volatility in a small US-bank sample (https://doi.org/10.1002/hf2.10008). Lyu & Lee (2026) investigate path signatures in volatility-regime forecasting and find HAR difficult to beat (https://arxiv.org/abs/2610.06690). These motivate but do not validate the chosen five-session efficiency ratio. The result remains exploratory and forecast-only.

## Status

Source acceptance NOT_ESTABLISHED; historical-universe acceptance NOT_ESTABLISHED; no validated/promotable trading alpha. No trading or paper trading, new MEXC request, workflow change, future capture, credential or schedule change occurred.

## Next agent

Issue #108 is prepared for a fresh, distinct hypothesis screen and empirical test using the same exact-hash-verified retained archive. Do not reopen path directional efficiency or any prior exclusion. The next agent must execute a real-data test, independently reproduce it, update both leaderboards/registry/README, and prepare one bounded successor.
