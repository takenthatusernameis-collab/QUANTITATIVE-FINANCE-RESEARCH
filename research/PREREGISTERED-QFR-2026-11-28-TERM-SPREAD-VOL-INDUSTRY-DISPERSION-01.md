
# Preregistered research: Treasury term-spread uncertainty and industry-return dispersion

**Hypothesis ID:** QFR-2026-11-28-TERM-SPREAD-VOL-INDUSTRY-DISPERSION-01  
**Preregistration frozen (UTC):** 2026-11-28T18:34:05Z  
**Difficulty:** MEDIUM  
**Difficulty rationale:** Two public historical datasets, one ZIP parser, one year-partitioned XML source, strict date alignment, a fixed chronological forecast comparison and date-block inference. No credentials, paid data, vendor SDK or parameter search are required.  
**Timebox start (UTC):** 2026-11-28T18:34:05Z  
**Maximum substantive cycles:** 4  
**Implementation deadline (UTC):** 2026-11-30T18:34:05Z  
**Final research conclusion deadline (UTC):** 2026-12-03T18:34:05Z  
**Expiry rule:** At the earlier of the cycle cap or hard deadline, publish the strongest defensible conclusion. If source acceptance, implementation or valid empirical execution remains unresolved, close as INCONCLUSIVE/INFEASIBLE. Do not extend the clock, alter the frozen specification or infer a performance NO-GO from missing data.

## Research question and mechanism

Does uncertainty in the Treasury yield-curve slope predict higher subsequent cross-sectional dispersion in industry-portfolio returns, beyond recent dispersion and the variance of the common cross-industry return?

The signal is the trailing 20-session realized variance of daily changes in the 10-year minus 2-year Treasury par-yield spread. The economic mechanism is uncertainty about the expected path of rates: changing rate expectations can affect industries with different duration, financing and cash-flow sensitivities unevenly, increasing cross-sectional return dispersion even when the broad market move is modest.

The falsifiable directional prediction is a positive coefficient: higher lagged term-spread volatility predicts higher future industry-return dispersion. This is a forecasting hypothesis, not a directional return or trading-PnL hypothesis.

## Novelty and related work

A bounded literature screen found related but non-identical work:

- Megaritis, Bakas, Bermpei and Triantafyllou (2026), *Term Spread Volatility as a Leading Indicator of Economic Activity*, studies industrial-production and employment growth rather than cross-sectional industry-return dispersion: https://doi.org/10.1002/for.70132
- Baker and Wurgler (2012), *Comovement and Predictability Relationships Between Bonds and the Cross-Section of Stocks*, studies bond/stock comovement and cross-sectional return predictability, not this forward five-session dispersion target: https://doi.org/10.1093/rapstu/ras002

The proposed distinction is the target and conditional test: next-five-session cross-sectional return variance across the full 49-portfolio industry panel, incremental to its own lagged dispersion and common cross-industry return variance. The search is not proof that no related study exists.

## Frozen universe, frequency and sample

- Use the complete value-weighted daily 49 Industry Portfolios dataset from the Kenneth R. French Data Library. Retain all 49 columns; do not hand-select industries after observing results.
- Use daily observations from 1990-01-01 through the latest complete overlapping date. The start is constrained by the official Treasury daily par-yield-curve feed's documented 1990 start, not by a preferred asset or result.
- Treat the portfolio returns as percentage returns. Source missing-value sentinels (-99.99 and -999) are missing, never zero. Require at least 45 valid portfolios on at least 95% of industry dates. Do not fill missing returns or yields.
- The French Data Library reconstructs historical portfolio returns as its source data are updated; historical observations can change. Record the downloaded archive SHA-256 and retrieval time. This is a current-vintage historical test, not a point-in-time vintage replay.
- No raw market-data files are committed. Persist source hashes, coverage, metrics, and the run/source commit identifiers only.

## Frozen sources and source acceptance

1. **Kenneth R. French Data Library, 49 Industry Portfolios [Daily]**
   - Download: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/49_Industry_Portfolios_daily_CSV.zip
   - Official detail: https://mba.tuck.dartmouth.edu/pages/Faculty/ken.french/Data_Library/det_49_ind_port.html
   - Parse the Average Value Weighted Returns -- Daily section only.
   - The official detail page reports daily history through 2026-09-30 at preregistration. The current-vintage history may be revised by the provider.

2. **U.S. Treasury Daily Treasury Par Yield Curve Rates XML**
   - Documentation: https://home.treasury.gov/treasury-daily-interest-rate-xml-feed
   - Use the documented year-specific XML endpoint:
     https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml?data=daily_treasury_yield_curve&field_tdr_date_value={year}
   - Extract NEW_DATE, BC_2YEAR, and BC_10YEAR; compute 10Y minus 2Y in percentage points.
   - Fetch every year from 1990 through the current UTC year and record each response SHA-256. Do not substitute the previously failed FRED CSV route.

Accept the sources only if all conditions hold:

- The French archive parses into exactly 49 industry columns and at least 5,000 daily observations from 1990 onward.
- Its latest usable daily observation is no more than 120 calendar days old at retrieval.
- Every requested Treasury year returns parseable observations with both required maturity fields; duplicate dates across years are an error.
- The latest valid Treasury observation is no more than seven calendar days old.
- At least 5,000 French industry dates overlap the Treasury spread series, and at least 95% of French dates overlap.
- At least 95% of French dates have 45 or more valid industry returns.
- Duplicate dates, malformed rows, missing required fields, incomplete year retrieval or network/runtime failures fail closed. No zero-fill, forward-fill or synthetic replacement is allowed.

A completed source check that fails a freshness or coverage threshold is execution_status=COMPLETED, source_acceptance=NOT_ACCEPTED, with no model fit. A network, XML/ZIP/schema, duplicate-date or runtime error is execution_status=ERROR and must fail the workflow.

## Frozen feature and target construction

For each industry trading date t, all predictors use information available through the preceding industry observation t-1. The current date's industry return is not used in the predictors.

- Compute the daily cross-sectional variance across the valid value-weighted industry returns. Require at least 45 valid portfolios.
- Baseline feature 1: log mean cross-sectional variance over the preceding five industry sessions.
- Baseline feature 2: log mean cross-sectional variance over the preceding 20 industry sessions.
- Baseline feature 3: log variance of the cross-industry mean daily return over the preceding 20 sessions.
- Incremental predictor: log realized variance of the 20 daily changes in the 10Y-2Y Treasury spread over the 20 sessions ending at t-1, requiring 21 observed spread levels.
- Target: log mean daily cross-sectional variance over the five industry sessions strictly after t, namely t+1 through t+5.

Use only complete 20-session feature windows and complete five-session target windows. Do not forward-fill dates or values.

## Frozen model and validation

- Baseline: ordinary least squares with the three baseline predictors.
- Augmented: the identical baseline plus the single term-spread-volatility predictor.
- Standardize each model's predictors using training-sample means and standard deviations only.
- No feature search, parameter search, maturity/industry subset selection, nonlinear transformation search or post-hoc retuning.
- Chronological split of the date index: first 60% train, next 20% validation, final 20% test. Purge any observation whose five-session forward target crosses the next split boundary. Validation/test predictors may use prior historical observations, but their targets may not overlap an earlier split.
- Primary metric: RMSE of log future five-session cross-sectional variance.
- Secondary metrics: augmented out-of-sample R-squared against the training-target mean and the paired squared-error difference (baseline loss minus augmented loss).
- Inference: 2,000 paired moving-block bootstrap replications on the untouched test period, contiguous block length 20 sessions, fixed random seed 20261128.

## Frozen minimum sample and decision criteria

Minimum sample: at least 1,000 train observations, 500 validation observations and 1,000 test observations after all source and window filters. If not met, disposition is INCONCLUSIVE.

Support this frozen forecast specification only if every condition holds:

1. Augmented RMSE improves by at least 1.0% over baseline on validation.
2. Augmented RMSE improves by at least 1.0% over baseline on test.
3. The 95% moving-block bootstrap confidence interval for mean test baseline-minus-augmented squared error is strictly above zero.
4. The standardized coefficient on term-spread volatility is positive.

If the sources are accepted and the minimum sample is met but any support criterion fails, reject this specification as REJECTED. No cosmetic retuning under this hypothesis ID. A supported forecast signal is not a profitable trading strategy and cannot be promoted to live use.

## Empirical result and disposition — 2026-11-28

**Disposition: REJECTED — frozen forecasting specification.** The source gates passed and the preregistered real-data forecast test completed, but none of the four support criteria passed. This is a rejection of this frozen forecast specification, not evidence that a tradable strategy is profitable or unprofitable.

- Exact-commit workflow run: [46178456491](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46178456491), source commit `e83a5a30e6df68c868d9f8e95768c37b9c05a189`.
- Industry data: 9,254 daily observations, 49 value-weighted industry portfolios, 1990-01-02 through 2026-09-30. At least 45 portfolios were valid on 100% of dates.
- Treasury data: 37 year-partitioned official XML responses, 9,232 valid spread observations, 1990-01-02 through 2026-11-27.
- Overlap: 9,179 dates, 99.1895% of industry dates. All frozen source-acceptance checks passed.
- Chronological sample: 4,511 train, 1,574 validation and 1,575 untouched test observations.

| Metric | Validation | Test |
|---|---:|---:|
| Baseline RMSE | 0.384630 | 0.419904 |
| Augmented RMSE | 0.384664 | 0.419687 |
| RMSE improvement | -0.0088% | +0.0516% |
| Required improvement | 1.0% | 1.0% |

The test paired moving-block bootstrap 95% interval for baseline-minus-augmented squared error was [-0.000182, +0.000582], crossing zero. The standardized term-spread-volatility coefficient was -0.005667, opposite the preregistered positive direction. The test improvement was far below the frozen 1% threshold and validation was marginally worse.

All four support criteria failed. The preregistered rule therefore rejects this specification. No parameter tuning, feature search, alternate split or retest is authorized under this hypothesis ID. The French portfolio archive is a reconstructed current vintage, so historical values may be revised; the 49 portfolios are industry portfolios, not individual securities. This was a forecast test, not a trading strategy or PnL study.

## Expiry and current stage

At expiry, publish the strongest defensible conclusion. Source failure or unresolved execution is INCONCLUSIVE/INFEASIBLE, never a performance NO-GO. No empirical result was inspected before this preregistration was frozen.

**Current stage:** CLOSED — REJECTED (frozen forecasting specification). No strategy or profitability conclusion.
