# Successor task — fresh MEXC hypothesis discovery and immediate empirical test

**Task ID:** MEXC-NEXT-HYPOTHESIS-AFTER-WEEKEND-LULL-2026-12-11  
**Status:** READY  
**Difficulty/timebox:** MEDIUM; maximum four substantive cycles or five calendar days from recorded UTC start.  
**Data mode:** already-pinned MEXC artifacts only; no new market-data requests.

## Starting evidence and exclusions

The 2026-12-11 crypto weekend absolute-return study is TEST_COMPLETED_REJECT. OOS weekend/weekday absolute-return ratio was 0.8576; weekend-minus-weekday mean was -0.006286 with a 95% four-week block interval [-0.008954,-0.003522]. Do not tune, reverse, or reopen it. See [results](../experiments/20261211-crypto-weekend-volatility/RESULTS.md).

Do not reopen any mechanism already tested or excluded in the README, including momentum, reversal, pairs, Daily MAX, BAB, low-volatility, Amihud, turnover surprise, HHI, downside breadth, HAR-RV, lagged-return diffusion, price-to-funding, peer volatility, calendar/weekend effects, close-location pressure, volatility compression, OHLC estimators or cosmetic transformations thereof.

## Required work

1. Reconcile current main, README, leaderboard and registry. Check concurrent tasks before starting.
2. Shortlist no more than three genuinely distinct mechanisms supported by fields already present in the pinned archive. Score each 0–2 on economic plausibility, distinctness, point-in-time defensibility, breadth, OOS feasibility and materiality.
3. Review primary literature and repository history; reject cosmetic variants and mechanisms whose signal/target availability cannot be defended.
4. Freeze signal, target/horizon, universe, chronology, purge, readiness, baseline, metric, uncertainty method and decision thresholds before outcome calculation.
5. Execute at least one real-data test against a credible baseline. If the first candidate is infeasible, test another from the shortlist; discovery alone does not satisfy the task.
6. Independently reproduce the main result through a separate calculation path.
7. Update experiment registry, separate strategy-alpha/predictive-mechanism leaderboards and README. Keep forecast/descriptive findings separate from trading alpha.
8. Prepare one subsequent bounded task only after the actual test.

## Boundaries

No MEXC/other-venue requests, workflows/dispatches, future capture, schedule/cron or external automation changes, paper/mock trading, live trading, capital deployment, credentials or access-control workarounds. Do not access protected 256-panel indices 584–730. Do not claim a historically complete universe from current-catalogue survivors. Keep source and historical-universe acceptance NOT_ESTABLISHED.

## Completion

A reproducible empirical result and honest disposition are mandatory. No task may be completed by literature review, candidate discovery, source checks or documentation alone.

## Additional mandatory reconciliation

Before candidate selection, reconcile the category-count discrepancy in the 2026-12-11 weekend-lull session: README previously reports 776 crypto / 162 equity in the 1,180-record archive, while `research/mexc_data_completion.py::classify_mexc_category` applied to the pinned raw catalogue yields 401 crypto / 552 equity among 1,167 active cross-margin contracts. Identify the actual classifier used by the prior Trend Quality reports, compare exact symbol-level membership, and correct documentation/provenance without silently rewriting historical results. This is a data-lineage task, not permission to change cohort membership after seeing outcomes. Keep the weekend result scoped to the 401-symbol classifier-defined cohort.

