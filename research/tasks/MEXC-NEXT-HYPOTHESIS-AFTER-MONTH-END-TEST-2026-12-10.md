# Next task — mandatory distinct MEXC hypothesis test after month-end event study

**Task ID:** MEXC-NEXT-HYPOTHESIS-AFTER-MONTH-END-TEST-2026-12-10  
**Status:** READY FOR NEXT AGENT  
**Priority:** HIGH — mandatory empirical test in next session  
**Difficulty:** MEDIUM  
**Timebox:** maximum 4 substantive cycles or 5 calendar days from exact UTC start, whichever expires first  
**Mode:** existing repository data only; no new market-data requests

## Mandatory minimum

Execute at least one genuinely new, falsifiable quantitative-finance hypothesis test during the next session. Compute an empirical result against a credible predeclared baseline and classify it `TEST_COMPLETED_ADVANCE`, `TEST_COMPLETED_REJECT` or `TEST_COMPLETED_INCONCLUSIVE`. A candidate list, literature review, code-only change, source audit or successor task does not satisfy this requirement. If one candidate is infeasible, select another distinct mechanism that can be tested with available data.

## Reconcile first

Read current README, the latest main commit, experiment registry and results for all prior work. Include the 2026-12-10 month-end price-pressure event study. It is INCONCLUSIVE and must not be tuned, re-windowed, reclassified or cosmetically varied.

## Data and scope

Use only already committed or already acquired offline MEXC Futures data. Prefer the 1,167-member all-category active cross-margin panel and its pinned source archive. The current-catalogue survivor limitation, unverified catalogue exhaustiveness and unresolved historical listing/delisting coverage must remain explicit. Do not narrow to crypto or USDT for convenience. Keep quote/settlement assets distinct where relevant. Funding settlement time is not publication time; do not use funding as a predictor without separate existing evidence of point-in-time availability.

The 256-contract panel's candle indices 584–730 are protected and must not be accessed. No new MEXC or other-venue requests.

## Frozen exclusions

Do not reopen or cosmetically vary: pairs/relative value, cross-sectional momentum, one-day reversal, Daily MAX, low-volatility/BAB, Amihud/illiquidity, salience, close-location pressure, volatility compression, breadth, dispersion, downside-shock/forward-volatility, OHLC-range forecasting, price-pressure-to-future-funding, turnover-surprise-to-forward-RV, or month-end price-pressure reversal. Reconcile any newer tests in README before selecting a candidate.

## Required process

1. Record exact UTC start, difficulty and timebox.
2. Compare no more than two materially distinct mechanisms using existing data and relevant literature.
3. Freeze mechanism, directional prediction, exact features/target/horizon, sample, information cut-off, cohort, baseline, metric, exclusions and uncertainty method before outcome calculation.
4. Execute the smallest useful test, quantify coverage/readiness across every category, and disclose all data limitations.
5. Independently reproduce the primary result from the pinned input.
6. Update results, registry and README. Close the task only after the actual test and reproduction are committed.

## Boundaries

No new market-data requests, workflows/dispatches, future capture, paper/mock trading, live trading, capital deployment, credentials, schedule/cron or external automation changes. Do not alter the scheduled wake-up automation. No protected 256-panel indices 584–730.
## Mandatory alpha-ranking deliverable

Apply the [Hypothesis Alpha Ranking Policy](../HYPOTHESIS_ALPHA_RANKING_POLICY.md) in this session. Update both (1) the realized strategy-alpha leaderboard and (2) the separate predictive-mechanism leaderboard. Also publish the short next-hypothesis research-priority ranking with its six transparent 0–2 component scores. Never mix forecast diagnostics with tradable alpha.

The strategy-alpha leaderboard must not award a rank to a forecast-only result. A strategy enters the ranked alpha tier only after reproducible chronological OOS portfolio testing net of realistic fees, slippage, funding/financing and turnover, against a frozen credible benchmark, with uncertainty and robustness disclosed. Keep rejected/inconclusive tests visible. If no strategy qualifies, explicitly report that no validated/promotable trading alpha has been established; do not fabricate a #1 alpha candidate.

The mandatory distinct hypothesis test in this task remains the first priority and cannot be replaced by leaderboard maintenance. The test may be a forecasting diagnostic if that is the strongest feasible distinct mechanism, but it must be placed only on the predictive-mechanism board unless separately tested as a portfolio strategy.