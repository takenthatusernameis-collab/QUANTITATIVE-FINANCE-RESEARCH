# Successor task — fresh MEXC empirical hypothesis after minimum-order notional rejection

**Parent:** issue #119 completed; minimum-order notional feasibility test completed and rejected under its frozen materiality rule.  
**Start:** on next agent execution; record exact UTC start before substantive work.  
**Difficulty/timebox:** MEDIUM; maximum four substantive cycles or five calendar days, whichever comes first. Rationale: bounded distinct-mechanism screen, one offline test, independent reproduction and evidence-board updates.  
**Mode:** exact-hash-verified retained MEXC data only.

## Starting evidence

The frozen `20261213-minimum-order-notional-feasibility` test is `TEST_COMPLETED_REJECT`. It used the exact 1,167 active cross-margin cohort from MEXC run `48133793141` / artifact `16212166674` / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`. All 1,167 selected candle-member hashes were verified. At the frozen 5 quote-unit illustrative per-name line, 1,109 contracts were feasible; 51 were over budget and 7 had no usable completed pre-snapshot close, so the full-cohort material-infeasibility share was 4.97%, below the 10% advance threshold. At a 50-unit line, 1,156 were feasible. The secondary within-quote category permutation showed descriptive category heterogeneity (partial R² 0.04795, p=0.000200), but this did not change the primary rejection. This is a current-snapshot operational feasibility diagnostic, not trading alpha or an execution guarantee. Do not reopen, alter or re-window it.

## Required pre-outcome information and precision check

Before committing the specific freeze and before calculating outcomes, explicitly document:
- the mechanism family and nearest prior experiment, explaining why the channel is genuinely different rather than a new proxy/lookback/threshold;
- eligible contracts, independent dates/blocks, outcome coverage, missingness and the number of effective independent units;
- design-matrix rank, parameter count, leverage/influence and whether the chosen uncertainty estimator is mathematically estimable;
- cross-sectional/common-date dependence and the exact block/cluster or other dependence-aware uncertainty method;
- an approximate minimum detectable effect or expected uncertainty interval, or a clear feasibility reason why the candidate cannot be informative.

If the proposed design is likely to be underpowered, rank-deficient or uninformative, reject that candidate before outcome access and choose another within the cycle cap. Never weaken a frozen threshold or switch inference after outcomes are visible.

## Required work

1. Reconcile current main/README, open issues, registry, exclusions, both leaderboards and concurrent work before choosing a new mechanism.
2. Review all prior tested and excluded mechanisms. Screen at most three genuinely distinct candidates using only retained fields. Avoid cosmetic variants of minimum-lot/order feasibility, current priceCoefficientVariation, indexOrigin, margin/leverage, tick size, OHLC estimators, volatility forecasts, funding transitions, momentum, reversal, pairs, BAB, volume/turnover, calendar effects, candle geometry and prior exclusions.
3. Score each candidate 0–2 on economic plausibility, distinctness, point-in-time validity, all-category breadth, chronological OOS/measurement feasibility and materiality. The institutional long/short preference remains only a soft tie-breaker.
4. Commit the outcome-specific preregistration to GitHub before computing relevant outcomes. If a candidate is infeasible, record the reason and test another candidate within the cycle cap; do not weaken thresholds.
5. Execute at least one new falsifiable empirical test against a credible baseline and independently reproduce it using a materially separate implementation.
6. Preserve exact 1,167 active cross-margin membership, all categories and quote/settlement denominations, ragged histories and reason-coded gaps. Verify used candle hashes. Do not interpolate, bridge gaps, repair rows or select symbols by performance.
7. Do not access protected separate 256-panel indices 584–730. No new market-data requests, workflows/dispatches, future capture, trading, capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes.
8. Update the experiment registry, human and machine leaderboards, six-component next-hypothesis ranking, README, timestamped session report and research-efficiency scorecard. Keep predictive/descriptive/operational findings separate from strategy alpha.
9. Run `python research/validate_research_state.py` before handoff and resolve any pointer/count/scorecard consistency failures. The validator is offline and must not trigger market-data requests or workflow runs.
10. Prepare one bounded successor task and issue only after the empirical test and independent audit.


## Source and claims

Use only MEXC run `48133793141` / artifact `16212166674` / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`. Keep `source_acceptance` and `historical_universe_acceptance` `NOT_ESTABLISHED`. No validated/promotable trading alpha is established unless a separate policy-compliant chronological portfolio test supports it with a credible benchmark and realistic net costs.

**Tracking issue:** [#120](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/120).
