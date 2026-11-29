# Preregistration — BGCR transaction-rate dispersion and broad equity volatility

**Hypothesis ID:** QFR-2026-11-29-BGCR-DISPERSION-EQUITY-VOL-01  
**Preregistration frozen (UTC):** 2026-11-29T00:38:42Z  
**Timebox start (UTC):** 2026-11-29T00:38:42Z  
**Difficulty:** MEDIUM  
**Difficulty rationale:** Two public data sources, daily release alignment, a fixed forecasting comparison and dependent-error inference; scope is limited to one feature, one target, one baseline and one confirmatory test.  
**Maximum substantive cycles:** 4  
**Implementation deadline (UTC):** 2026-12-01T00:38:42Z  
**Final research conclusion deadline (UTC):** 2026-12-03T00:38:42Z  
**Expiry rule:** If source acceptance, implementation or a reproducible conclusion cannot be completed by the final deadline, close as INCONCLUSIVE/INFEASIBLE. No indefinite retries or specification changes.

## Research question and mechanism

Does the trailing five-observation mean of the daily volume-weighted 99th-minus-1st percentile spread in the U.S. Treasury General Collateral repo rate distribution (BGCR) improve forecasts of the next five U.S. equity-market trading sessions' realized variance, beyond recent realized variance and the average BGCR rate?

A wider transaction-rate distribution may indicate heterogeneous access to secured overnight funding, funding-market segmentation or liquidity frictions that are not visible in the average rate. Those frictions may transmit to broader risk pricing. This is a forecasting hypothesis, not a causal identification claim.

## Novelty screen and relationship to prior work

The literature screen found adjacent work on repo-market segmentation, repo-rate spikes and distributional ambiguity in repo transactions. Therefore, the general idea that funding-market dispersion can matter is not claimed as new. The narrower test is whether the public daily BGCR 99th-minus-1st percentile range adds out-of-sample information about broad equity-market realized variance after controlling for the BGCR level and standard volatility persistence.

This is materially distinct from the earlier crypto funding-dispersion study: the source is a secured U.S. repo transaction-rate distribution, the feature is within-day cross-transaction percentile width, the target is broad equity-market volatility, and the observation/release process is daily. It is also distinct from the prior Treasury-yield-curve and macro-stress hypotheses. No parameter-only variation is being counted as a new hypothesis.

Adjacent references screened:
- New York Fed, Secured Overnight Financing Rates / BGCR reference-rate documentation: https://www.newyorkfed.org/markets/reference-rates/bgcr
- Kahn et al. (2023), research on repo-rate spikes and repo-market segmentation.
- DNB Working Paper (2025), research on transaction-price distributions and ambiguity in the European repo market.

## Data sources and timing

1. **BGCR:** `https://markets.newyorkfed.org/api/rates/secured/bgcr/search.json?startDate=2018-04-02&endDate=2026-11-29&type=rate`
   - Public New York Fed endpoint; no key or secret.
   - Fields used: `effectiveDate`, `percentRate`, `percentPercentile1`, `percentPercentile99`, and `revisionIndicator`. `volumeInBillions` is retained as descriptive provenance when supplied, but is not a model feature.
   - BGCR is published at approximately 08:00 ET for the prior business day's transactions. A market-date feature may use only BGCR observations with `effectiveDate` strictly earlier than that market date. This is a conservative one-session information lag.
   - Exclude rows with a non-empty revision indicator or missing/invalid rate percentiles; report counts. No same-day BGCR observation may enter a same-day feature.
2. **Broad U.S. equity market return:** Kenneth French Data Library daily factors:
   `https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip`
   - Daily market total return is `Mkt-RF + RF`, converted from percent to decimal.
   - This is a reconstructed current-vintage historical series, not an archived point-in-time market-data feed.

Runner source preflight on 2026-11-29 verified:
- BGCR: 2,161 records; 2,159 valid percentile observations; first 2018-04-02; latest 2026-11-25; 4 calendar days old; zero non-empty revision flags in the retrieved response; SHA-256 `515cc52171b6550a8f116a2ccd4245b03fec9e0ba123bc8f6b9ddd8a924ebdfa`.
- French daily factors: 26,338 observations; 1926-07-01 through 2026-09-30; latest observation 60 calendar days old; SHA-256 `96c23b88e651cbfff3740a53f8225e59ee39893371e96385a1d8125ec2cd9c89`.
- Probe: [GitHub Actions run 46207247064](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46207247064).

These are source-feasibility observations, not evidence for the hypothesis.

## Frozen source-acceptance gates

Do not fit a model unless all conditions pass:

- At least 1,500 BGCR observations with valid rate, 1st percentile and 99th percentile; valid coverage at least 95% of returned BGCR rows.
- No duplicate BGCR effective dates; at least 95% of valid BGCR observations have no revision flag. Flagged rows are excluded.
- First valid BGCR date is no later than 2018-04-05; latest valid BGCR date is no more than 10 calendar days old at retrieval.
- At least 5,000 daily market-factor observations; latest market-factor date is no more than 120 calendar days old.
- At least 1,500 eligible daily forecast observations after information-lag alignment and warm-up.
- At least 800 train, 350 validation and 300 test observations after the fixed chronological split and boundary purge.

If a gate fails, preserve a completed negative feasibility manifest, do not fit a model, and do not count the task as a completed hypothesis backtest.

## Frozen feature and target

For each U.S. equity-market trading date (t):

- Use the five most recent valid BGCR observations whose `effectiveDate < t`.
- `BGCR_level_5` is their mean `percentRate`.
- `BGCR_tail_spread_bps_5` is the mean of (100 \times (p99-p1)), where BGCR percentiles are reported in percentage points.
- The target is the natural logarithm of the sum of squared market total returns over the next five trading sessions, (t+1) through (t+5).
- Baseline predictors: `log(RV5)`, `log(RV21)`, `log(RV63)`, and `BGCR_level_5`, where each realized-variance feature uses market returns through date (t).
- Augmented predictors: all baseline predictors plus `log1p(BGCR_tail_spread_bps_5)`.

No other predictor, alternative percentile range, alternate smoothing window, alternative horizon or parameter sweep is permitted in this hypothesis.

## Model, splits and inference

- Fit ordinary least squares with an intercept. Standardize predictors using training-sample means and standard deviations only.
- Fit baseline and augmented models once on the training sample. Do not refit on validation or test.
- Fixed signal-date splits:
  - Train: 2018-04-02 through 2022-12-30.
  - Validation: 2023-01-03 through 2024-12-31.
  - Test: 2025-01-02 through 2026-09-30.
- Purge observations whose five-session forward target crosses the next split boundary.
- Report RMSE, MAE and out-of-sample (R^2) versus the training-target mean for each split.
- On the test sample, compute paired squared-error reduction as baseline squared error minus augmented squared error. Use a moving-block bootstrap with 20-session blocks, 2,000 replications and seed 20261129.

## Frozen support rule

The hypothesis is a SUPPORTED_FORECAST_SIGNAL only if all four conditions hold:
1. Validation RMSE improvement is at least 1%.
2. Test RMSE improvement is at least 1%.
3. The lower bound of the 95% block-bootstrap interval for mean test squared-error reduction is strictly greater than zero.
4. The standardized coefficient on the BGCR percentile-spread feature is positive.

If any condition fails after an accepted-source backtest, reject the frozen specification. Do not tune it, change its horizon or reuse the test sample for a revised model. A positive forecast result is not a trading strategy and is not independently validated by this single test.

## Limitations and safeguards

- The percentile range can reflect transaction composition, collateral and counterparty mix as well as funding frictions; it is not a pure liquidity-stress measure.
- The NY Fed endpoint exposes a revision indicator, but does not provide a complete historical first-release archive. Report the retrieved flags and do not claim perfect point-in-time reconstruction.
- The French market factor is reconstructed current-vintage history and may be revised.
- This is a broad-market volatility forecast test, not a strategy, PnL, execution or profitability test.
- No live trading, private endpoints, paid data, credentials or capital deployment.
