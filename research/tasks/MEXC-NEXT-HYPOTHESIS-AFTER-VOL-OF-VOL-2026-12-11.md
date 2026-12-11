# Successor task — fresh MEXC hypothesis discovery and immediate empirical test

**Task ID:** MEXC-NEXT-HYPOTHESIS-AFTER-VOL-OF-VOL-2026-12-11  
**Status:** READY  
**Difficulty/timebox:** MEDIUM; maximum four substantive cycles or five calendar days from recorded start, whichever comes first.  
**Start:** 2026-12-11T14:04:00Z  
**Hard deadline:** 2026-12-16T14:04:00Z  
**Data mode:** already-pinned MEXC artifacts only; no new market-data requests.

## Reconcile first

Read current README, latest main, experiment registry, leaderboard, current task queue and any concurrent work. The previous volatility-of-volatility → forward-RV test is rejected; do not tune, reverse, or reopen it.

Do not repeat or cosmetically vary any prior tested mechanism, including momentum, reversal, pairs, Daily MAX, BAB, low-volatility, Amihud, turnover surprise, HHI/activity concentration, downside breadth, HAR-RV, lagged-return diffusion, peer-volatility spillover, price-to-funding, calendar/weekend effects, close-location pressure, volatility compression, OHLC estimators, month-end pressure, cross-sectional dispersion, stale-bar catch-up, or volatility-of-volatility. Read the README and registry for the full evolving exclusion list.

## Required work

1. Reconcile the category-classifier discrepancy before any category-dependent analysis. Compare exact symbol-level outputs of `research/mexc_data_completion.py::classify_mexc_category` and `research/build_mexc_cross_margin_universe.py::classify_asset_class`; identify why the previously published 776/162 category summary differs from the 401/552 function-defined split. Do not silently rewrite prior results or alter frozen cohort membership.
2. Shortlist no more than three genuinely distinct mechanisms supported by fields already present in the pinned archive. Score each 0–2 on economic plausibility, distinctness, point-in-time defensibility, breadth, OOS feasibility and materiality.
3. Review primary literature and repository history; reject cosmetic variants and mechanisms whose signal/target availability cannot be defended.
4. Freeze signal, target/horizon, universe, chronology, purge, readiness, baseline, metric, uncertainty method and decision thresholds before outcome calculation.
5. Execute at least one real-data test against a credible baseline. If the first candidate is infeasible, choose another from the shortlist; discovery alone is not completion.
6. Independently reproduce the principal result through a separate calculation path and verify deterministic outputs.
7. Update experiment registry, separate strategy-alpha/predictive-mechanism leaderboards and README. Forecast/descriptive findings must never be represented as trading alpha.
8. Prepare one subsequent bounded task only after the actual test.

## Data and integrity constraints

- Use only existing pinned archive run 48133793141 / artifact 16212166674 unless the README explicitly identifies a newer committed immutable input and its hash.
- Verify artifact SHA-256 and ZIP integrity before use.
- Preserve the exact Trend Quality eligibility predicate when a study claims that cohort; do not use category or quote labels as membership filters unless the frozen hypothesis requires them.
- No new MEXC or other-venue requests, workflows/dispatches, future capture, schedule/cron or external automation changes.
- Do not access protected 256-panel candle indices 584–730.
- Never bridge missing daily dates, repair prices, or infer delisting dates from trailing bars.
- Keep source and historical-universe acceptance NOT_ESTABLISHED.

## Completion

A reproducible empirical result and honest disposition are mandatory. Candidate discovery, literature review, source checks, code infrastructure or documentation alone do not satisfy the mandatory per-session test. Negative and inconclusive results are valid outcomes. Do not admit a strategy or claim validated alpha without a separate realistic net-of-cost chronological portfolio test.


## Completed predecessor reconciliation — 2026-12-11

The category-classifier discrepancy has now been audited on the pinned raw catalogue. See [classifier parity audit](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/blob/main/reports/sessions/2026-12-11/2026-12-11T141000Z_classifier-parity-audit.md). The two functions differ in token vocabulary and precedence; 976/1,167 eligible symbols receive different labels. The weekend-lull 401-symbol result remains scoped to the data-completion classifier. The successor must not repeat this audit unless new classifier code or a new pinned source is introduced; it should use the parity report and freeze one classifier version before any category-dependent outcome analysis.
