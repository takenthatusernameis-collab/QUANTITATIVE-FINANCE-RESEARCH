# Frozen plan — MEXC month-end price-pressure reversal test

**Task:** new session hypothesis test after turnover-surprise → forward-RV  
**Status:** FROZEN BEFORE OUTCOME CALCULATION  
**Hypothesis:** month-end portfolio rebalancing / window-dressing flows create temporary price pressure in MEXC perpetuals; the final UTC calendar-day return of a month predicts a partial reversal over the next five UTC daily bars, beyond the preceding five-day return.

## Scope and input

Use only the already acquired and pinned MEXC Futures archive from Actions artifact 16212166674, run 48133793141, ZIP SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`. Derive the exact 1,167 active cross-margin perpetual cohort from `raw/contract_detail.json` using the README predicate: futureType=1, positionOpenType in {2,3}, state=0, apiAllowed is not false, non-empty symbol. Use all categories and quote denominations; returns are within-contract percentages, not pooled P&L. This is a current-catalogue survivor cohort, not a point-in-time historical universe. Do not use funding.

## Observation and model definitions

An event is the final UTC calendar date of each month. For each symbol/event, require the final-day candle, preceding five UTC daily bars, and five immediately following UTC daily bars, with strictly consecutive timestamps and positive closes. The outcome is the compounded close-to-close return from the month-end close through the close five bars later. The event feature is the final calendar-day close-to-close return. The control is the compounded return over the five bars ending at the month-end close.

Training events: month-ends from 2021-01-31 through 2024-12-31. OOS events: month-ends from 2025-01-31 through 2026-11-30; December 2026 is excluded because five future bars are unavailable by the pinned archive end. Keep symbols with at least 18 training events and at least 6 OOS events; report all readiness counts and categories. No arbitrary category/quote filter.

Fit two pooled OLS models with symbol fixed intercepts, estimated only on training events:
- Baseline: next-five-bar return ~ symbol fixed effects + preceding-five-bar return.
- Augmented: baseline + final-day return.

Primary OOS metric: date-first, then symbol-average squared forecast error (MSE), paired on identical symbol/month observations. Primary coefficient: augmented model's final-day-return slope. Prediction: slope is negative and augmented MSE is lower. Uncertainty: 5,000 circular moving-block bootstrap replicates over chronological OOS month-end dates, block length 3 months, resampling whole cross-sections, seed 20261210.

## Frozen disposition

`TEST_COMPLETED_ADVANCE` only if the training final-day-return slope is negative, OOS augmented-minus-baseline MSE is negative, and the 95% bootstrap interval upper bound is below zero. `TEST_COMPLETED_REJECT` if slope is non-negative or the interval lower bound is above zero. Otherwise `TEST_COMPLETED_INCONCLUSIVE`.

No parameter, event definition, dates, eligibility threshold, target horizon, model, metric or bootstrap design may be altered after outcome inspection. Report counts, category representation, missingness, data integrity, and survivorship limitations. No strategy returns, costs, funding, trading simulation or causal claims.

## Exclusions and boundaries

This is not a re-run of the one-day cross-sectional reversal, momentum, MAX, turnover-surprise→forward-RV or any previously tested signal. Its distinct mechanism is a calendar-conditioned month-end flow event, not an optimized lookback/threshold variant. No MEXC/other-venue requests, new workflows/dispatches, future capture, paper/mock trading, live trading, capital deployment, credentials, schedule/cron or external automation changes. Do not access protected 256-panel indices 584–730.