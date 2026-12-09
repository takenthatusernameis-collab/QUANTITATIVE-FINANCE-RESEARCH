# Successor task — MEXC cross-sectional return-dispersion volatility forecast

**Task ID:** MEXC-CROSS-SECTIONAL-DISPERSION-VOL-FORECAST-2026-12-09  
**Status:** READY — candidate admitted for source-feasible predictive replication; no outcomes calculated  
**Difficulty:** MEDIUM  
**Timebox:** maximum 4 substantive cycles or 5 calendar days from exact UTC start, whichever expires first  
**Mode:** pinned offline data only; predictive diagnostic, not a trading strategy or causal claim

## Objective

Test whether lagged cross-sectional dispersion of daily MEXC returns contains incremental information for forecasting the next seven-day realized variance proxy of the equal-weight 256-contract cohort, beyond a frozen own-history aggregate-variance baseline.

The economic mechanism is cross-sectional disagreement/heterogeneity: unusually dispersed asset-level returns may reveal market-wide uncertainty not captured by the cohort's own recent aggregate variance. This is a replication-inspired MEXC application, not a claim of novelty or causal disagreement measurement.

## Literature and replication gap

Primary references:
- Connolly & Stivers (2003), *Firm-Level Return Dispersion and the Future Volatility of Aggregate Stock Market Returns*, Journal of Financial Markets: https://papers.ssrn.com/sol3/papers.cfm?abstract_id=142289
- Connolly & Stivers (2005), *Information Content and Other Characteristics of the Daily Cross-Sectional Dispersion in Stock Returns*, Journal of Empirical Finance, DOI 10.1016/j.jempfin.2005.02.001: https://doi.org/10.1016/j.jempfin.2005.02.001
- Niu et al. (2023), *Cross-sectional return dispersion and stock market volatility: Evidence from high-frequency data*, Journal of Forecasting, DOI 10.1002/for.2959: https://doi.org/10.1002/for.2959
- Fei, Liu & Wen (2019), *Cross-sectional return dispersion and volatility prediction*, Pacific-Basin Finance Journal: https://ideas.repec.org/a/eee/pacfin/v58y2019ics0927538x19301830.html

These papers motivate testing dispersion as an incremental volatility predictor. They do not establish transfer to MEXC perpetuals. The distinct question here is whether daily dispersion from a broad fixed MEXC cohort improves a simple aggregate own-history baseline without intraday data.

## Mandatory pre-outcome actions

1. Reconcile exact current main HEAD, README, this task, source-gate closure, prior peer-volatility and OHLC forecast results, and shared loader.
2. Record exact UTC start, four-cycle maximum, hard five-day deadline, frozen specification, code/config hash plan and validation limits before calculating any candidate outcomes.
3. Verify pinned input hashes and 256-symbol digest using the canonical shared loader. Expected:
   - Recovery ZIP SHA-256: `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`
   - Coverage SHA-256: `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f`
   - Candle panel SHA-256: `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24`
   - Funding panel SHA-256: `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed`
   - Sorted 256-symbol digest: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`
4. Use only already-pinned offline inputs. No MEXC or other-venue requests, new artifacts, or data capture.

## Frozen cohort and chronology

- Exactly the pinned 256-contract current-catalogue survivor cohort; no ranking-based exclusion, top-N, volume, market-cap, familiarity or category filter.
- 731 daily bars; use only indices 0–583.
- Development origins: 28–430 inclusive, with each seven-day target ending no later than index 437.
- Exploratory validation origins: 438–576 inclusive, with each seven-day target ending no later than index 583.
- Never access, summarize, hash, inspect or use indices 584–730 in outcome code or analysis.
- The panel has prior repository exposure; validation is exploratory, not pristine OOS.
- Historical listing/delisting completeness, source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.

## Frozen variables and model

At each completed UTC daily close t:

1. Compute each symbol's close-to-close simple return ending at t from the pinned close series.
2. Compute cross-sectional dispersion (D_t) as the population variance (ddof=0) of the 256 contemporaneous asset returns. Require all 256 returns finite; otherwise the date is invalid and must not be silently reduced to a smaller cross-section.
3. Compute equal-weight cohort daily return (R_t) as the arithmetic mean of those 256 returns.
4. Target (Y_{t,7}): sum of the next seven squared equal-weight cohort daily returns, (\sum_{j=1}^{7} R_{t+j}^2). This is a daily squared-return variance proxy, not intraday realized variance.
5. Baseline predictors: aggregate cohort RV1, RV7 and RV28, defined as trailing sums of squared equal-weight cohort returns through t, with all windows ending at t.
6. Augmented model adds exactly one predictor: (D_t). No asymmetric components, alternative dispersion estimators, nonlinearities, lags, interactions or feature searches.
7. Require every target (Y_{t,7}) to be finite and strictly positive; otherwise exclude the date with an explicit reason before fitting and report the count. Fit pooled OLS models to log(Y_{t,7}) on development only: baseline with an intercept and RV1/RV7/RV28, augmented with the same predictors plus (D_t). Standardize predictors using development-only means/standard deviations; no validation refit. Convert each predicted log target to a positive forecast with the natural exponential, with no smearing correction, clipping or post-hoc floor. If exponentiation overflows, underflows to zero, or yields a non-finite value, fail closed and report it; do not silently drop such validation dates. If a predictor scale is zero or non-finite, fail closed.
8. No use of funding data: funding publication availability is unknown.

## Baselines, metrics and inference

Report development and validation separately:
- mean QLIKE for baseline and augmented forecasts, using QLIKE(y,f)=y/f-log(y/f)-1 for positive target y and positive forecast f; forecasts are exponentiated fitted log-target predictions with no smearing correction or clipping;
- log-RMSE where defined;
- pooled OOS R² versus the development-mean target benchmark;
- paired date-level QLIKE improvement (baseline minus augmented);
- deterministic circular seven-date block bootstrap, 5,000 replicates, seed 20261209, two-sided 95% percentile interval;
- date-level and cross-sectional coverage counts, missing dates and invalid rows;
- coefficient sign/magnitude and predictor scaling;
- forecast distribution, finite-value checks and influence/concentration diagnostics.

Do not interpret the bootstrap as independent asset-level replication: the unit is the daily cohort forecast. No tuning on validation, no alternative block length/seed, and no subgroup fishing.

## Decision criteria

Disposition must be ADVANCE, REJECT or INCONCLUSIVE. Advance only if:
- validation mean QLIKE improves versus baseline and its frozen block-bootstrap 95% interval excludes zero in the favorable direction;
- log-RMSE does not materially deteriorate;
- pooled OOS R² versus development-mean benchmark is positive;
- improvement is not dominated by a small number of dates or a small number of constituent returns;
- all timing, coverage, hash and reproducibility checks pass.

Otherwise close honestly; do not rescue with asymmetric dispersion, clipping, alternative horizons, asset subsets or another variance estimator. This is a predictive diagnostic only and cannot be called a causal disagreement effect or tradable strategy.

## Implementation and outputs

Use existing dependencies and canonical loader. No new workflow or framework.

Suggested:
- `research/mexc_cross_sectional_dispersion_vol_forecast.py`
- `tests/test_mexc_cross_sectional_dispersion_vol_forecast.py`
- `research/experiments/20261209-cross-sectional-dispersion-vol-forecast/RESULTS.md`
- `research/experiments/20261209-cross-sectional-dispersion-vol-forecast/RESULTS.json`
- `research/experiments/20261209-cross-sectional-dispersion-vol-forecast/DAILY_RESULTS.csv`

Tests: exact hashes/cohort; 256-return complete cross-section; population variance; target alignment; trailing baseline windows; strict no-lookahead and final-index boundary; development-only scaling/fit; positive forecast requirements; deterministic bootstrap; concentration diagnostics; byte-identical regeneration.

Capture implementation/config hash before first outcome run. Independently regenerate all outputs byte-for-byte. Use existing deterministic CI only if an already-authorized path exists.

## Boundaries

No new MEXC/other-venue requests, new Actions workflows, future capture, paper/mock trading, live orders, capital deployment, credentials, schedule changes or external automation modifications. Do not alter source data, cohort membership, or prior experiment results. Keep source and historical-universe acceptance NOT_ESTABLISHED.
