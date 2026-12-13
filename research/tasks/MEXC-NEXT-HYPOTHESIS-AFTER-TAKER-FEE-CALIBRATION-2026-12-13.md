# Successor task — fresh MEXC empirical hypothesis after taker-fee calibration association

**Parent:** issue #120 completed.  
**Scheduled next start:** 2026-12-14T13:00:00Z. Record actual UTC start before substantive work; if execution begins later, preserve the scheduled start as planned and record actual start separately.  
**Hard deadline:** 2026-12-19T13:00:00Z.  
**Difficulty/timebox:** MEDIUM; maximum four substantive cycles or five calendar days, whichever comes first.  
**Mode:** exact-hash-verified retained MEXC archive only.

## Starting evidence

The 2026-12-13 current taker-fee tier → trailing RV30 calibration test is TEST_COMPLETED_ADVANCE **for descriptive calibration only**. On the exact 1,167 active cross-margin cohort, 1,100 symbols had 31 consecutive closes from 2026-11-07 through 2026-12-07. The transformed current snapshot fee feature coefficient was −0.707082, HC3 95% interval [−0.959960, −0.454204], adjusted R² −0.002062 → +0.031805, and 5,000 within-typeLabel × quoteCoin residualized-feature permutations gave one-sided p=0.000200 across five eligible strata (n=1,087; 13 small-stratum observations unpermuted). Leave-one-out coefficients remained negative. The feature is only the 2026-12-08 current catalogue snapshot; historical fee schedules, causal identification, actual trading intensity and execution are unavailable. This is not a forecast or trading alpha. Do not reopen, alter or extend this fee-tier experiment.

The squared-return contribution concentration candidate was not selected: only 94 dates met its frozen 80% coverage rule, leaving thin chronological OOS support for the five-session target and seven-date block uncertainty design. No target outcomes were calculated. Do not revive it by changing the coverage threshold or horizon.

## Required work

1. Reconcile current main/README, open issues, registry, prior exclusions, both leaderboards and concurrent work.
2. Screen at most three genuinely distinct mechanisms using only the pinned offline data. Explicitly exclude cosmetic variants of current fee-tier/metadata calibration, minimum-order feasibility, priceCoefficientVariation, indexOrigin, margin/leverage, tick size, OHLC estimators, volatility forecasts, funding transitions, momentum, reversal, pairs, BAB, volume/turnover, calendar effects, candle geometry, squared-return concentration and all prior frozen tests.
3. Score candidates 0–2 on economic plausibility, distinctness, point-in-time validity, all-category breadth, chronological OOS/measurement feasibility and materiality. Before freeze, document eligible contracts, independent dates/blocks, outcome coverage, missingness, design rank, parameter count, leverage/influence, dependence structure and an approximate minimum detectable effect or expected uncertainty interval (or explain why it cannot be estimated). The institutional long/short preference is only a soft tie-breaker.
4. Commit an outcome-specific preregistration before computing the relevant outcomes. If infeasible, document the exact frozen reason and test another candidate within the cycle cap; never weaken thresholds.
5. Execute at least one new falsifiable empirical test against a credible baseline and independently reproduce it using a materially separate implementation.
6. Preserve exact 1,167 active cross-margin membership, all categories and quote/settlement denominations, ragged histories and reason-coded gaps. Verify used candle hashes. Do not interpolate, bridge gaps, repair rows or select symbols by performance.
7. Do not access protected separate 256-panel indices 584–730. No new market-data requests, workflows/dispatches, future capture, trading, capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes.
8. Update the experiment registry, human and machine leaderboards, six-component next-hypothesis ranking, README and timestamped session report. Keep predictive/descriptive findings separate from strategy alpha.
9. Run `python research/validate_research_state.py` before handoff; resolve any registry/count/scorecard/pointer inconsistencies. The validator is offline and must not trigger market-data or workflow actions.
10. Prepare one bounded successor task and tracking issue only after the empirical test and independent audit.

## Source and claims

Use only MEXC run 48133793141 / artifact 16212166674 / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`. Keep source_acceptance and historical_universe_acceptance NOT_ESTABLISHED. No validated/promotable trading alpha is established unless a separate policy-compliant chronological portfolio test supports it with credible benchmark and realistic net costs.

**Tracking issue:** [#121](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/121).
