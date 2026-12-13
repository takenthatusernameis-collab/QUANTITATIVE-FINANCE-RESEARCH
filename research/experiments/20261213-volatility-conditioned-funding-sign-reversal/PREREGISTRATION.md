# Pre-outcome freeze — volatility state and funding sign reversal after extreme settlements

**Freeze timestamp:** 2026-12-13T08:00:00Z  
**Input:** MEXC run 48133793141, artifact 16212166674, SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.  
**Claim class:** descriptive event-study / exploratory probability forecast only; not trading alpha or causal evidence.

## Candidate screen (maximum three)

| Candidate | Plausibility | Distinctness | Point-in-time fields | All-category breadth | Chronological feasibility | Materiality | Total / 12 | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Prior realized-volatility state → subsequent funding sign reversal after an extreme funding settlement | 2 | 2 | 2 | 1 | 2 | 1 | **10** | Select |
| Funding sign/level → subsequent price volatility | 2 | 1 | 0 | 2 | 2 | 1 | 8 | Reject: funding predictor availability time is not provided by the source |
| Current static contract-risk metadata → subsequent funding reversal | 1 | 1 | 0 | 2 | 0 | 1 | 5 | Reject: current-only metadata has no historical point-in-time series |

## Economic mechanism and hypothesis

A high realized-volatility state may reflect unstable positioning and slower coordination after an extreme funding settlement. The falsifiable prediction is that an extreme funding event occurring in a high-volatility state has a lower probability of a funding-sign reversal within the following 24 hours than an otherwise comparable event in a low-volatility state.

This is a distinct event-transition outcome, not the previously inspected half-magnitude funding-reversion outcome, not prior-return → funding, and not funding → price forecasting. A related absolute-magnitude reversion feasibility preview was inspected while assessing data feasibility; that preview is disclosed and is not an outcome in this frozen test. No sign-reversal outcomes or model results were inspected before this freeze.

## Frozen definitions

1. **Universe:** reconstruct the exact 1,167 active cross-margin perpetual predicate from the pinned raw MEXC contract catalogue: `futureType == 1`, `positionOpenType in {2,3}`, `state == 0`, `apiAllowed is not false`, and non-empty symbol. Retain every category, quoteCoin and settleCoin. No category/quote filter.
2. **Funding event time:** `settle_time_ms` is used only as the observed settlement-event timestamp. The source does not provide publication/availability time. This study makes no real-time predictability or executable-trading claim.
3. **Extreme-event trigger:** at a settlement event, absolute funding rate is strictly positive and at least the 90th percentile of that symbol's absolute funding rates over the preceding 90 calendar days, calculated with the current observation excluded and at least 30 prior observations. An episode begins only when the immediately preceding event was below its own trailing threshold. Zero thresholds are ineligible.
4. **Volatility predictor:** calculate seven-session realized volatility from the sum of squared log close-to-close returns over the seven most recent complete daily candles whose close time (`candle time + 24h`) is no later than the funding event. Define high volatility as this RV7 exceeding the median of prior daily RV7 observations over the preceding 180 calendar days, requiring at least 30 prior daily RV7 values. No current/future candle is used.
5. **Outcome:** indicator that at least one subsequent observed funding settlement within (event time, event time + 24h] has a funding-rate sign opposite to the trigger event. Do not interpolate or carry rates forward. Require observed follow-up coverage through at least 20 hours and no inter-event gap in the 24-hour follow-up exceeding 1.5 times the symbol's median prior 90-event settlement interval. Otherwise exclude as right-censored/incomplete and report counts.
6. **Controls/baseline:** logistic regression with log(trigger absolute rate / trailing q90), trigger sign, and fixed effects for explicit metadata category × quoteCoin × settleCoin group. The augmented model adds only the binary high-volatility indicator. Use L2 logistic regression with C=1, standard scaling for continuous predictors, one-hot encoding for categorical controls, max_iter=500. No tuning.
7. **Chronology:** train on event dates before 2026-04-01; exploratory OOS on 2026-04-01 through the latest complete event date in the pinned artifact. Fit all preprocessing and model parameters on training only. Unknown OOS groups are excluded and quantified, not remapped.
8. **Primary metric:** OOS date-first mean Brier score; improvement = baseline Brier minus augmented Brier (positive favors augmented). Secondary: log loss, ROC AUC, coefficient sign and raw high-/low-vol reversal rates.
9. **Uncertainty:** 5,000 circular seven-calendar-date moving-block bootstrap replications of paired daily Brier-loss improvement, fixed seed 20261213. State limitations from repeated symbol/event dependence; this is exploratory.
10. **Disposition:** advance only if the augmented model improves the primary metric, its 95% block interval is wholly positive, the coefficient direction matches the negative prediction, and coverage is not dominated by one category/quote group. Otherwise reject or mark inconclusive; do not tune/reverse/re-window.

## Integrity and limitations

- Verify the exact ZIP SHA-256 before parsing.
- Validate per-file hashes against coverage.csv for every used symbol; preserve quarantine and missingness.
- Never access the separate protected 256-contract panel indices 584–730.
- The 1,167 instruments are a current active cross-margin cohort, not an accepted historical universe. Source and historical-universe acceptance remain NOT_ESTABLISHED.
- Funding settlement timestamps are event timestamps, not publication times. No tradable or causal interpretation.
- Disclose related absolute-reversion feasibility preview as above.
- No new MEXC requests, workflows/dispatches/edits, future capture, paper/mock/live trading, capital deployment, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes.

## Reproduction contract

Commit a deterministic script and independent implementation; report the exact eligible, triggered, complete-follow-up, training, OOS, and excluded counts by category and quote/settlement denomination. Save event-level OOS predictions and a machine-readable result. Verify the second implementation independently reconstructs event triggers, outcome labels, chronology and primary metrics.