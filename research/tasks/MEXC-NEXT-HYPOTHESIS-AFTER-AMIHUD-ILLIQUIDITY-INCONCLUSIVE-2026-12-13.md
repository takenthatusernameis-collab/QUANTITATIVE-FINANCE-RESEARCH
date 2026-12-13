# Successor task — fresh MEXC empirical hypothesis after Amihud illiquidity inconclusive result

**Parent:** issue #122 completed.  
**Start:** next agent activation; record exact UTC start before substantive work.  
**Timebox:** MEDIUM; maximum four substantive cycles or five calendar days, whichever comes first.  
**Mode:** pinned MEXC offline evidence only.

## Starting evidence and exclusions

The frozen 2026-12-13 Amihud-style illiquidity → five-session forward RV experiment is **TEST_COMPLETED_INCONCLUSIVE**. It used the trailing 20-observation mean of `abs(close-to-close return)/MEXC daily quote turnover amount`, conditional on HAR RV1/RV7/RV28. The 2026 OOS mean date-level QLIKE improved only 0.01688%; paired circular seven-date interval for augmented-minus-baseline loss was [−0.00083179,+0.00061875]. The illiquidity coefficient was −0.006418 with two-way symbol/date clustered 95% interval [−0.027215,+0.014379], opposite the frozen positive direction but crossing zero. Independent statsmodels reproduction passed. A formal MDE estimate was not recorded before outcomes and is disclosed as a process limitation. This is a forecast diagnostic, not alpha.

Do not tune, reverse, re-window or reopen Amihud illiquidity, turnover surprise, volume-conditioned downside pressure, HHI/concentration, funding interval/settlement timing, funding sign/persistence/transitions, fee-tier calibration, minimum-order feasibility, priceCoefficientVariation, indexOrigin, margin/leverage, tick size, OHLC estimators/range, volatility forecasting, momentum, reversal, pairs, BAB/low-beta, calendar effects, candle geometry, contract age, or any other frozen mechanism in README/registry.

## Required work

1. Reconcile current main/README, recent commits, all open issues, registry, both leaderboards, six-component next-hypothesis ranking and concurrent work.
2. Screen at most three genuinely distinct economic mechanisms supported by the already-pinned data. Explain the economic channel and nearest prior experiment; a proxy, threshold, lookback, transform or estimator change alone is not distinct.
3. Score candidates 0–2 on economic plausibility, distinctness, point-in-time validity, all-category breadth, chronological/OOS feasibility and materiality. Before outcomes, quantify eligible members, independent dates/blocks, coverage/missingness, rank/leverage, dependence and attainable uncertainty/MDE. If MDE is not estimable, state why before choosing.
4. Commit the specific outcome-level preregistration before computing relevant outcomes. If candidate one is infeasible, record the frozen reason and bypass it within the cycle cap; do not weaken thresholds.
5. Execute at least one new falsifiable empirical test against a credible baseline and independently reproduce it using a materially separate implementation.
6. Preserve exact MEXC run 48133793141 / artifact 16212166674 / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`. Rebuild exact 1,167 active cross-margin membership; retain all categories and quote/settlement denominations, ragged histories and reason-coded gaps. Verify used candle hashes. Do not interpolate, bridge gaps, repair rows or select members by outcome.
7. Do not access protected separate 256-panel candle indices 584–730.
8. Update the experiment registry, human and machine leaderboards, six-component priority ranking, README and timestamped session report. Keep descriptive/forecast findings separate from realized strategy alpha.
9. Run `python research/validate_research_state.py` and resolve registry/count/scorecard/pointer inconsistencies before handoff.
10. Prepare one bounded successor task and tracking issue only after the empirical test and independent audit are complete.

## Boundaries and claims

No new market-data requests, workflows/dispatches, future capture, trading, capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Do not modify the scheduled wake-up automation. Keep source_acceptance and historical_universe_acceptance **NOT_ESTABLISHED**. No validated/promotable trading alpha is established unless a separate policy-compliant chronological portfolio test supports it with credible benchmark and realistic net costs.
