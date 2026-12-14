# Pre-outcome freeze — daily activity persistence → five-session forward RV

**Frozen before inspecting model outcomes:** 2026-12-14.  
**Source:** MEXC Futures run 48133793141 / artifact 16212166674; exact archive SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.

## Mechanism and prediction
Trading activity can be persistent even after controlling for the current level of realized variance. A high first-order autocorrelation in recent log traded amount may indicate sustained participation/information arrival and may contain incremental information about subsequent volatility.

**Directional hypothesis:** higher 20-observation lag-1 autocorrelation of log(1 + daily MEXC traded amount) improves forecasts of the next five-session realized variance beyond own-contract HAR-RV1/RV5/RV22.

This is a daily activity-persistence diagnostic. It is not signed order flow, liquidity, causal information arrival or trading alpha.

## Frozen definitions
For each eligible perpetual and decision date t, use only the last 20 consecutive daily candle amounts through t:
`a_j = log(1 + amount_j)`. Predictor is the sample Pearson correlation of `a[j-19:j]` and `a[j-18:j+1]` (19 adjacent pairs).

Baseline predictors are log RV1, log RV5 and log RV22 from the 22 consecutive close-to-close returns ending at t. Target is the sum of squared close-to-close returns over t+1 through t+5. No missing date is bridged; the full preceding 22-return and forward five-return paths must be consecutive UTC daily bars. Non-positive RV/target, constant activity windows and malformed rows are unavailable, not repaired.

Per-symbol log-target OLS is fitted on training observations only. Baseline uses intercept + log RV1/RV5/RV22; augmented adds the activity-autocorrelation predictor. Retransformation uses the training residual smearing mean. Primary metric is date-first mean QLIKE in original target units.

## Cohort and chronology
Preserve the exact 1,167 active cross-margin perpetual predicate from the pinned 1,180-record catalogue; no category, quote or settlement filter at membership. A symbol is model-ready only with at least 100 training and 20 OOS observations. Training decision dates end 2023-12-26. OOS decisions run 2024-01-01 through 2026-12-03. The intervening five calendar dates are a purge. Keep all eligible instruments in the membership ledger even if not model-ready.

## Uncertainty and decision
Compare paired date-level augmented-minus-baseline QLIKE. Use 5,000 circular seven-date moving-block bootstrap replications, seed 20261214. Advance requires a negative point estimate and a 95% interval wholly below zero. Reject requires a positive point estimate and interval wholly above zero. Otherwise inconclusive.

## Candidate screen
1. Lag-1 autocorrelation of log traded amount → future RV beyond HAR-RV: selected; distinct temporal dependence in activity, directly measurable and point-in-time.
2. Rolling volatility of log amount → future RV: not selected; overlaps turnover-surprise / volatility-of-activity proxies.
3. Linear trend in log amount → future RV: not selected; overlaps activity-level and volume-surprise studies.

Literature already studies volume persistence and volume-volatility interaction, especially at intraday frequencies. This MEXC daily test is a narrow transfer/replication, not a novelty claim. No strategy P&L is calculated.
