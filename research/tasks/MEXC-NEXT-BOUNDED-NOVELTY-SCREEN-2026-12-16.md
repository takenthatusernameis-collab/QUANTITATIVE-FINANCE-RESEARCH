# Next research task — bounded novelty and feasibility screen

**Task ID:** MEXC-NEXT-BOUNDED-NOVELTY-SCREEN-2026-12-16  
**Status:** prepared successor to completed issue #139  
**Data source:** exact pinned offline MEXC run 48133793141 / artifact 16212166674 / SHA-256 eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de.

## Objective

Determine whether one genuinely distinct, point-in-time-valid empirical mechanism remains testable in the already-retained historical archive. Screen no more than three candidates. Execute at most one new backtest, only if a candidate passes every novelty, readiness, independence and attainable-uncertainty check. A documented no-go is a valid completion; do not manufacture a strategy variant or engineering-only task to keep the queue active.

This is a research backtest assignment, not a forward paper simulation, paper trading, live trading or capital deployment.

## Mandatory first steps

1. Read the current README, experiment registry, operational evidence board, predictive-mechanism leaderboard, alpha leaderboard, scorecard, all relevant preregistrations/results, and the task history. Verify current main and the latest validator result before proposing a mechanism.
2. Build an exclusion map from prior tested and rejected/inconclusive work. Do not re-test or cosmetically rename any of these families:
   - HAR/RV, volatility memory, volatility-of-volatility, volatility-spell duration, Parkinson/range variance, return asymmetry and wick/rejection signals;
   - volume/notional/activity surprise, downside pressure, zero-volume/activity clustering and category activity concentration;
   - idiosyncratic volatility and cross-sectional peer-beta;
   - intraday body, candle-shape, calendar/weekend/month-end and cross-asset lagged-return diffusion;
   - momentum/reversal, pairs/convergence, funding-event response and current-snapshot contract metadata;
   - cross-label lead-lag, daily extreme-perpetual winner/loser events, openingTime/history-coverage metadata;
   - any other mechanism already represented in the registry, operational evidence board or task history.
3. Screen at most three genuinely distinct mechanisms. For each, score the repository's six hypothesis-priority components, cite the closest prior experiments/literature, and assess point-in-time availability, usable dates, independent units, cross-sectional/category coverage, missingness, design rank/leverage, dependence, multiple-testing exposure and attainable confidence-interval width.
4. Reject candidates that depend on post-outcome labels, current-snapshot metadata as historical predictors, survivorship-blind eligibility, hidden future information, unavailable data, manual uploads or human intervention.

## Execution rule

- If no candidate survives, write a concise no-go report with the exclusion map, evidence and reason the queue should remain paused. Do not execute a weak substitute and do not create another successor issue.
- If one candidate survives, freeze the full specification and code before reading outcome metrics. Use a credible simple baseline, chronological out-of-sample evaluation where the target permits it, date-block uncertainty, appropriate multiplicity control, and an independent raw-archive reproduction.
- Keep the analysis deterministic and reproducible. Use all applicable members of the 1,167 active cross-margin cohort without arbitrary asset/category/quote/settlement restrictions. Preserve ragged histories and readiness/membership distinctions.
- The result may be ADVANCE, REJECT, INCONCLUSIVE or INFEASIBLE. A forecast-only result is not trading alpha; descriptive/operational evidence must remain in its own claim class.
- Integrate results into the canonical registry and the correct board only after the test and independent reproduction pass. Never place operational/source-coverage evidence on the predictive or alpha board.

## Source and safety boundaries

- Use only the exact pinned offline archive above and already-retained, exact-hash-verified evidence. No fresh MEXC requests, API probes, future capture or external market-data acquisition.
- Do not access protected separate 256-panel indices 584–730.
- Preserve source_acceptance and historical_universe_acceptance as NOT_ESTABLISHED unless a separate, independently supported acceptance task establishes otherwise.
- No workflow schedule changes, dispatches, cron, credentials, proxy/VPN/IP rotation, trading, paper/mock/live simulation or capital deployment.
- Do not alter the separate scheduled wake-up automation.
- Agents must find autonomous implementation alternatives wherever a proposed method would otherwise require human intervention. Do not ask the user to upload files, run commands, repair connectivity or manually operate a workflow.
- A narrowly scoped push-triggered offline Actions workflow is permitted only if required for reproducible computation or validation; it must use pinned evidence and have no external data-acquisition or trading side effects.

## Completion and handoff

Complete within at most four substantive cycles or five calendar days. Record the frozen specification before outcome inspection. If the no-go path is selected, close this issue with the no-go evidence and leave the research queue paused. If a valid test is executed, independently reproduce it, update the canonical state, run the exact validator in an authorized Actions checkout, verify post-commit main, and prepare one bounded successor only if a genuinely distinct next hypothesis is admitted.

No validated/promotable trading alpha is presumed or implied.
