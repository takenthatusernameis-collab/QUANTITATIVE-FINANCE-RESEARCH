# Pre-outcome freeze — cross-category MEXC risk transmission

**Experiment ID:** 20261213-type0-to-type2-cross-category-forward-rv  
**Freeze timestamp:** 2026-12-13T10:28:00Z (before target/outcome calculation)  
**Source:** MEXC Futures run 48133793141 / artifact 16212166674  
**Archive SHA-256:** eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de  
**Difficulty:** MEDIUM; maximum four substantive cycles or five calendar days.  
**Claim class:** forecast-only; not trading alpha or causal evidence.

## Mechanism and falsifiable prediction

Test whether the prior-day aggregate squared return of the broad MEXC raw typeLabel=0 cross-margin cohort improves next-day variance forecasts for MEXC raw typeLabel=2 equity/stock-labelled perpetuals beyond each target contract's own HAR-RV information.

Directional prediction: the coefficient on the lagged typeLabel-0 shock is positive, and the augmented model reduces date-first OOS QLIKE versus the frozen own-contract HAR-RV baseline.

This is not described as a pure-crypto factor: raw typeLabel=0 is used literally because category-classifier parity is unresolved. The target cohort is raw typeLabel=2. No inference is made about historical membership or underlying cash-market session alignment.

## Cohort and data integrity

- Verify the exact archive SHA-256 before parsing.
- Rebuild membership using futureType=1, positionOpenType in {2,3}, state=0, apiAllowed not false, and non-empty symbol. Expected 1,167 of 1,180.
- Preserve all categories, quote/settlement denominations, catalogue rows and ragged histories in the audit. Model roles are fixed by raw typeLabel: source=0, target=2. Other types remain in membership and are reported.
- No row repair, interpolation, forward fill or gap bridging. A daily return exists only when exact consecutive UTC daily bars exist.
- Use only the all-category archive; do not read or access the separate protected 256-contract panel or indices 584–730.

## Frozen variables and timing

For each UTC date t:
- Source shock G_t = cross-sectional mean of squared one-day close-to-close simple returns among eligible raw typeLabel=0 contracts with both consecutive validated daily bars on t. Require at least 50 source contracts on a date; otherwise that date has no source signal.
- For each raw typeLabel=2 target contract i, target Y_i,t+1 = squared close-to-close simple return from t to the next UTC daily bar t+1, only when both bars are consecutive calendar days and validated.
- Predictor is log(G_t + 1e-12), available after the t close. It predicts the strictly subsequent t→t+1 return variance.
- Own-history baseline predictors: log RV1, log RV5 and log RV22 computed from consecutive completed daily returns through t. Every window requires all daily returns; no bridging.
- Augmented model adds only the single lagged cross-category shock predictor. No interactions, alternate windows, subgroups or tuning.

## Chronology and eligibility

- Training target dates through 2023-12-31.
- OOS target dates 2024-01-01 through 2026-12-07.
- Purge training targets overlapping the OOS start; all features strictly precede targets.
- Fit separate OLS models per target symbol using training observations only. Model-ready requires at least 100 complete training observations and 20 complete OOS observations. Report eligible, excluded and ready symbols by raw typeLabel, category, quote and settlement denomination.
- OOS is exploratory because the archive and related research have previously been inspected; do not call it pristine holdout.

## Baseline, metric and uncertainty

- Baseline: per-symbol OLS with intercept + log(RV1) + log(RV5) + log(RV22).
- Augmented: identical baseline plus log(G_t + 1e-12).
- Primary metric: date-first mean QLIKE, averaging within each target date before averaging across dates. Lower is better.
- Report both QLIKEs, absolute/relative delta, coefficient distribution, rank/conditioning, date/symbol counts and missingness.
- Uncertainty: 5,000 circular moving-block bootstrap replications of paired date-level loss differences, block length seven dates, fixed seed 20261213; report two-sided 95% percentile interval.
- Advance only if augmented QLIKE improves, the entire interval for augmented-minus-baseline loss is below zero, median fitted shock coefficient is positive and there is no numerical/rank failure. Reject only if the interval is wholly worse or the coefficient is consistently opposite. Otherwise INCONCLUSIVE. Source coverage failure is INFEASIBLE, not economic rejection.

## Reproduction and prohibited actions

Independently reproduce membership, feature timing, sample counts, QLIKE and bootstrap with a materially separate standard-library/NumPy implementation. Verify every included candle-member hash against coverage.csv and report the exact archive hash. Keep source_acceptance and historical_universe_acceptance NOT_ESTABLISHED.

No new MEXC/other-venue requests, workflow edits/dispatches, future capture, paper/mock/live trading, capital deployment, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Do not reopen prior hypotheses or change this specification after viewing outcomes.