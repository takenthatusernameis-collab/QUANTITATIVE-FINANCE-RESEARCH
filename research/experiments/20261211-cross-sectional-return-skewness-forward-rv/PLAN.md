# Frozen exploratory plan — cross-sectional left-skewness and forward realized variance

**Experiment:** `20261211-cross-sectional-return-skewness-forward-rv`  
**Status:** frozen in-session before evaluating this candidate's outcomes; exploratory, not confirmatory.  
**Claim class:** forecast diagnostic only.

## Hypothesis

A more negative cross-sectional distribution of volatility-standardized one-day MEXC perpetual returns (left-skewness) predicts higher next-five-session cross-sectional median realized variance, incremental to the current cross-sectional median RV20.

Economic mechanism: asymmetric market-wide downside participation may indicate a fragile cross-section in which adverse repricing is concentrated in a subset of instruments. This is a third-moment distribution-shape statistic, not the fraction of negative returns (downside breadth), a second-moment dispersion statistic, or same-category peer-return diffusion.

## Frozen definitions

- Universe: exact 1,167-symbol Trend Quality active cross-margin perpetual cohort from the pinned 1,180-row MEXC catalogue; no asset-category, quote, settlement, age, liquidity or familiarity filter.
- Input: run 48133793141, artifact 16212166674, ZIP SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.
- Exclude only exact timestamp rows in the source quarantine; never repair or interpolate.
- At each symbol/date t, require 20 consecutive daily close-to-close return intervals through t and five consecutive forward intervals t+1…t+5.
- Standardize r(i,t) by the root mean square of the preceding 19 contiguous daily returns r(i,t-19)…r(i,t-1).
- Cross-sectional predictor S(t) is the negative unbiased sample skewness of those standardized returns across all model-ready eligible symbols on date t. Positive S means a more left-skewed cross-section.
- Baseline target predictor: cross-sectional median RV20 across the same ready symbols. Target: cross-sectional median sum of squared returns over t+1…t+5, using the same ready symbols. Require at least 100 symbols on each date.
- Train dates: 2021-02-01 through 2023-12-26. OOS dates: 2024-01-01 through 2026-12-01. The five-day boundary purge prevents overlap from training targets into OOS.
- Baseline: OLS log(RV5) on intercept and log(RV20). Augmented: add S(t). Estimate coefficients and lognormal smearing on training only.
- Primary metric: mean OOS QLIKE. Delta = augmented minus baseline; negative favors augmented.
- Uncertainty: paired circular moving-block bootstrap, 5,000 draws, block length seven eligible decision observations, seed 20261211.
- Advance only if training coefficient on S is positive, OOS delta is negative, and the 95% interval upper bound is below zero. Reject if coefficient is non-positive or interval lower bound is above zero; otherwise inconclusive.

No post-outcome tuning, alternative skew definitions, category relabeling, horizon search or parameter sweep. This is a single exploratory test; the in-session freeze is not an ex-ante preregistration.
