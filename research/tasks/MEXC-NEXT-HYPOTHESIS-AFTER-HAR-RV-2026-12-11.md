# Next task — mandatory distinct MEXC hypothesis test after HAR-RV diagnostic

**Task ID:** `MEXC-NEXT-HYPOTHESIS-AFTER-HAR-RV-2026-12-11`  
**Status:** READY FOR NEXT AGENT  
**Priority:** HIGH — mandatory empirical test in the next session  
**Timebox:** maximum 4 substantive cycles or 5 calendar days from exact UTC start  
**Mode:** already-acquired MEXC Futures data only; no new market-data requests

## Mandatory minimum

Execute at least one genuinely new, falsifiable quantitative hypothesis test using existing repository data. Compute an empirical result against a credible predeclared baseline and classify it `TEST_COMPLETED_ADVANCE`, `TEST_COMPLETED_REJECT` or `TEST_COMPLETED_INCONCLUSIVE`. Literature review, ranking maintenance, source audit, code-only changes or a successor task do not satisfy the requirement. If one candidate is infeasible, bypass it and test another distinct mechanism.

## Reconcile first

Read current README, latest main HEAD, open issues, experiment inventory, both alpha leaderboards and the 2026-12-11 HAR-RV result. The HAR-RV multi-horizon volatility-memory experiment is `TEST_COMPLETED_INCONCLUSIVE`; do not tune, re-window, change model form, alter thresholds or reclassify it. The stale-bar catch-up preflight had no training events and is infeasible; do not reuse it.

## Data and scope

Use the existing pinned MEXC acquisition archive and/or committed 1,167-contract all-category panel. Keep all categories and quote/settlement denominations in the catalogue. Separate universe membership, data readiness and model eligibility. Current-catalogue survivorship, incomplete catalogue-exhaustiveness evidence and historical listing/delisting uncertainty remain explicit. Source and historical-universe acceptance remain `NOT_ESTABLISHED`.

Do not use funding as a predictor: settlement time is not publication time. Do not access protected candle indices 584–730 of the separate 256-contract panel. No new MEXC or alternate-venue market-data requests.

## Frozen exclusions

Do not repeat or cosmetically vary: pairs/relative value, cross-sectional momentum, daily reversal, Daily MAX, low-volatility/BAB, Amihud/illiquidity, salience, close-location pressure, volatility compression, cohort breadth, cross-sectional dispersion, downside-shock/forward-volatility, OHLC-range forecasting, price-pressure-to-future-funding, turnover-surprise-to-forward-RV, month-end price-pressure reversal, or HAR-RV multi-horizon volatility memory.

## Required process

1. Record exact UTC start, difficulty and timebox.
2. Compare no more than two materially distinct mechanisms using available fields and relevant primary literature.
3. Score candidates on the six 0–2 policy components (plausibility, distinctness, point-in-time fields, all-category breadth, OOS feasibility, economic materiality); disclose totals and uncertainties.
4. Freeze mechanism, directional prediction, features/target/horizon, sample, information cutoff, cohort, baseline, primary metric, missing-data treatment and uncertainty method before outcome calculation. State if the freeze is not independently preregistered.
5. Execute the smallest useful test, quantify readiness by category and perform timestamp/leakage checks.
6. Independently reproduce the primary result from the pinned input.
7. Update both alpha leaderboards, the candidate-priority ranking, experiment registry and README. Forecast-only results belong only on the predictive-mechanism board.
8. Close the task only after result, reproduction and disposition are committed.

## Mandatory alpha-ranking deliverable

Maintain separate realized strategy-alpha and predictive-mechanism boards. Only reproducible chronological OOS portfolio tests net of realistic costs versus a frozen benchmark can qualify for strategy-alpha ranking. Forecast improvements must never be called trading alpha. Keep rejected and inconclusive results visible. If no strategy qualifies, explicitly state that no validated/promotable trading alpha has been established.

## Boundaries

No new market-data requests, workflows/dispatches/edits, future capture, paper/mock trading, live trading, capital deployment, credentials, schedule/cron changes, wake-up automation or external prompt changes. Research only.
