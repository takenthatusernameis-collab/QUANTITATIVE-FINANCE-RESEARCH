# Next mandatory task — fresh MEXC hypothesis after volume-conditioned downside-pressure inconclusive result

**Priority:** HIGH — mandatory empirical test in the next session  
**Difficulty/timebox:** MEDIUM; maximum four substantive cycles or five calendar days.  
**Data mode:** exact pinned MEXC Futures archive only; no new market-data requests.

## Starting evidence

The frozen `20261212-volume-conditioned-downside-pressure-next-return` test is `TEST_COMPLETED_INCONCLUSIVE` (forecast-only). It tested negative return × positive own-contract notional surprise as a predictor of the next observed daily-bar standardized return, beyond current return and turnover main effects. The fitted interaction coefficient was −0.04125697, opposite the predicted positive sign. Date-first OOS MSE worsened from 1.6208640440 to 1.6221119842 (+0.07699%); the 95% seven-date block interval for augmented-minus-baseline loss [−0.00187278,+0.00485666] crossed zero. Independent standard-library/NumPy reproduction passed. Do not tune, reverse, re-window, change the target or reopen this interaction.

## Required work

1. Reconcile current `main`, README, open issues, experiment registry, both leaderboards and the complete exclusion list before selecting a candidate.
2. Compare at most three genuinely distinct mechanisms supported by the already-pinned MEXC OHLCV data. Score each 0–2 on economic plausibility, distinctness, point-in-time fields, eligible all-category breadth, chronological OOS feasibility and materiality. Cite primary literature and record uncertainty.
3. Exclude all previously tested mechanisms and cosmetic variants, including: momentum, reversal, pairs, Daily MAX, BAB/low-vol, Amihud/price impact, turnover surprise → RV, volume-conditioned downside pressure, category×quote activity HHI, downside breadth, cross-sectional dispersion/skewness/kurtosis, lagged-return diffusion, HAR-RV, volatility-of-volatility, average pairwise correlation/commonality, sign-pattern entropy, tail-event recurrence, weekend/calendar patterns, month-end pressure, stale-bar catch-up, open-gap, drawdown depth, signed-shock asymmetry, volatility-spell duration, asymmetric-return/RV, path directional efficiency, wick rejection, close-location pressure, listing-age event studies, OHLC/range estimators, funding-response/funding-carry without verified availability, and all other entries in the current registry.
4. Freeze one new hypothesis before examining its relevant outcomes: economic mechanism, directional prediction, exact feature/target/horizon, information cut-off, cohort/readiness, date split and purge, baseline, metric, uncertainty method, missing-data policy and decision thresholds. State whether the freeze is exploratory rather than confirmatory.
5. Execute at least one real-data test against a credible baseline. If the first candidate is infeasible under its frozen requirements, preserve that disposition and move to another screened candidate without weakening thresholds.
6. Independently reproduce through a materially separate implementation path. Verify archive/member hashes, chronology, no look-ahead, gap handling, model readiness, all-category membership and OOS metrics.
7. Record `TEST_COMPLETED_ADVANCE`, `TEST_COMPLETED_REJECT` or `TEST_COMPLETED_INCONCLUSIVE`. Forecast diagnostics and event studies remain forecast-only and are not trading alpha.
8. Update experiment registry, human and machine predictive leaderboard, realized strategy-alpha leaderboard, six-component next-hypothesis priority ranking, README and timestamped session report. Preserve all prior outcomes and caveats.
9. Prepare one bounded successor only after the actual test and independent audit are complete.

## Data and scope

Use MEXC run `48133793141` / artifact `16212166674` / exact archive SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`, unless a newer committed immutable input is identified and verified. Apply the exact 1,167-symbol active cross-margin predicate. Preserve all categories, quote/settlement denominations and ragged history. Model-specific readiness is separate from universe membership. Do not bridge missing dates, forward-fill, interpolate or repair quarantined rows. Do not access protected separate 256-panel candle indices 584–730. Funding `settleTime` is not publication time; do not use funding as a predictor without verified availability.

## Boundaries

No new MEXC/other-venue requests, workflows/dispatches, future capture, schedule/cron or external automation changes, paper/mock trading, live trading, capital deployment, credentials, proxy/VPN/IP rotation or access-control workaround. Do not modify the scheduled wake-up automation. Keep `source_acceptance` and `historical_universe_acceptance` `NOT_ESTABLISHED`. Forecast diagnostics are not trading alpha; no validated/promotable trading alpha is established.

**Completion requires a distinct empirical test and independent reproduction.**
