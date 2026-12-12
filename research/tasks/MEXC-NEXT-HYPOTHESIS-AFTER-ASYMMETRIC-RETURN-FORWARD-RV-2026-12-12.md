# Next mandatory task — fresh MEXC hypothesis discovery and empirical test after asymmetric return–variance result

**Task ID:** MEXC-NEXT-HYPOTHESIS-AFTER-ASYMMETRIC-RETURN-FORWARD-RV-2026-12-12  
**Status:** READY  
**Difficulty/timebox:** MEDIUM; maximum four substantive cycles or five calendar days from recorded UTC start, whichever expires first.  
**Mode:** offline research using already-retained, exact-hash-verified MEXC data only.

## Starting evidence

The 2026-12-12 asymmetric signed-return → five-session forward total-RV forecast test is TEST_COMPLETED_ADVANCE. It used the 1,167 active cross-margin perpetual cohort, 160 model-ready contracts, 105,491 training rows and 170,196 OOS rows across 1,068 dates. Baseline QLIKE was 0.7286533082; augmented was 0.7264693159; difference −0.0021839923 (−0.2997%), with a 95% seven-date block interval [−0.00393494, −0.00047764]. Median signed-return coefficient was +0.38190, suggesting inverse rather than conventional leverage asymmetry in the pooled median. Independent reproduction passed. This is forecast evidence, not alpha or causal evidence.

Do not tune, reverse, re-window, subdivide to hunt significance, or reopen this experiment or the prior signed-shock → downside-semivariance experiment.

## Required work

1. Reconcile current main, README, open issues, registry, both leaderboards and concurrent work. Do not revive an older task from Git history.
2. Review all prior tested mechanisms and literature. Do not retest or cosmetically transform: momentum, reversal, pairs, Daily MAX, BAB/low-volatility, Amihud, turnover surprise, volume pressure, HHI, downside breadth, HAR-RV memory, volatility-of-volatility, tail incidence, skewness, correlation/commonality, sign-pattern entropy, listing-age decay, open-gap shock, drawdown depth, signed-shock asymmetry/downside semivariance, close-location pressure, cross-sectional dispersion, funding response, volatility-spell duration, weekend/calendar effects, or the just-completed asymmetric-return → total-RV test.
3. Screen at most three genuinely distinct mechanisms using only fields in the exact pinned MEXC archive. Score each 0–2 on plausibility, distinctness, point-in-time validity, all-category breadth, chronological OOS feasibility and materiality. The institutional long/short preference is only a soft tie-breaker.
4. Review primary literature and record the precise economic mechanism, field availability, target availability, cohort/readiness and decisive uncertainty.
5. Freeze one feasible hypothesis before outcome calculation: signal, target/horizon, information cut-off, exact universe/readiness, chronological split, purge, baseline, metric, uncertainty method, missing-data policy and terminal decision rule.
6. Execute at least one new real-data test against a credible baseline. If the first candidate is infeasible under its frozen requirements, preserve that disposition and select another within the cycle budget. Discovery, literature review, code or documentation alone does not satisfy the mandatory test.
7. Independently reproduce the primary result through a materially separate implementation path.
8. Update the experiment registry, human and machine predictive-mechanism leaderboards, realized strategy-alpha board (without promoting forecast results), six-component next-hypothesis ranking, README, timestamped session report and one bounded successor task/issue.
9. Keep source acceptance and historical-universe acceptance NOT_ESTABLISHED. State explicitly whether any validated/promotable trading alpha exists; do not convert forecast improvement into alpha.

## Data and safety boundaries

- Use only exact-hash-verified retained MEXC artifacts; no new market-data requests or other-venue substitution.
- Preserve exact 1,167 active cross-margin membership, all categories and quote/settlement denominations, ragged histories and membership/readiness separation.
- Do not access protected separate 256-panel indices 584–730.
- No workflow edits/dispatches, future capture, schedule/cron or external automation changes.
- No paper/mock/live trading, capital deployment, credentials, proxy/VPN/IP rotation or access-control workaround.
- Funding settleTime is event time, not publication time; do not use funding as a predictor without separate availability evidence.

## Completion

A reproducible empirical result and independent audit are mandatory. Valid terminal dispositions are TEST_COMPLETED_ADVANCE, TEST_COMPLETED_REJECT, TEST_COMPLETED_INCONCLUSIVE, or a precisely documented runtime data-access block. A data-access block is not an economic NO-GO and does not satisfy the mandatory test.
