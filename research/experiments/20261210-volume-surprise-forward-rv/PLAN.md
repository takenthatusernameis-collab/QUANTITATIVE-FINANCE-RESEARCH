# Frozen test plan — turnover surprise and forward realized variance

**Experiment:** `20261210-volume-surprise-forward-rv`  
**Status:** FROZEN BEFORE OUTCOME EVALUATION  
**Purpose:** satisfy the per-session empirical-test minimum using the newly imported broad MEXC panel. This is a cohort-specific forecasting diagnostic, not strategy-return or trading-edge validation.

## Hypothesis

A positive abnormal quote-turnover shock at daily close contains incremental information about the next five daily close-to-close realized variance, conditional on the instrument's trailing 20-day realized variance.

**Directional prediction:** the training-sample coefficient on turnover surprise is positive, and adding the feature reduces out-of-sample QLIKE forecast loss relative to the baseline.

## Data and scope

- Input: `data/mexc/research_universes/20261208-active-cross-margin-all-categories/candles_panel.csv.gz`.
- Pin input to the committed broad-panel manifest and its file SHA-256.
- Cross-margin active perpetual cohort selected by Trend Quality's predicate; no additional category, quote/settlement, volume, liquidity or bar-count universe filter.
- This catalogue is a current snapshot, not a historical point-in-time universe. Conclusions are exploratory and conditional on today's observed survivors; no claim of historical-universe representativeness.
- Product and quote/settlement currencies are not pooled as P&L. Turnover surprise is a within-symbol ratio and is dimensionless.
- Decision dates run from 2021-02-01 through 2024-12-01 inclusive. Trailing lookback inputs may extend 20 days before a decision date; forward targets must end by 2024-12-06 inclusive. **No feature, input or target may use any timestamp on or after 2024-12-07**, the start of the separate frozen 256-panel sample window.

## Frozen definitions

For each instrument and decision date (t), require 26 consecutive UTC daily bars covering (t-20) through (t+5), with no missing calendar day.

- **Feature:** (S_{i,t} = \log(Amount_{i,t}/Median(Amount_{i,t-20:t-1}))), where Amount is the MEXC candle quote-turnover field. Require all 21 turnover observations to be finite and strictly positive.
- **Baseline predictor:** (X_{i,t}=\log(RV20_{i,t})), the sum of squared close-to-close log returns over the 20 bars ending at (t).
- **Target:** (Y_{i,t}=RV5_{i,t+1:t+5}), the sum of squared close-to-close log returns over the next five bars. Require (Y>0).
- **Sampling:** choose decision dates on one fixed global five-calendar-day grid anchored at 2023-01-01. This makes five-day target windows non-overlapping across the panel. Exclude any decision date whose five-day target would extend past 2024-12-06.
- **Training:** decision dates 2021-02-01 through 2022-12-31.
- **Out-of-sample evaluation:** decision dates 2023-01-01 through 2024-12-01; the five-day forward target must end no later than 2024-12-06.
- **Model:** pooled linear regression on log target with instrument fixed intercepts. Baseline uses `log(RV20)`; augmented adds `turnover surprise`. Estimate coefficients only on training observations. Retain instruments with at least 20 training observations; apply the same resulting symbol set to both models and OOS evaluation.
- **Forecast:** convert predicted log variance to variance using a training-residual lognormal smearing correction computed once per model.
- **Primary metric:** mean QLIKE over paired OOS forecasts, with (QLIKE(y,\hat y)=y/\hat y-\log(y/\hat y)-1), averaged first within each decision date across instruments and then equally across dates.
- **Uncertainty:** paired moving-block bootstrap over OOS decision dates, block length four decision dates (20 calendar days), 2,000 replicates, fixed seed 20261210. Resample whole date cross-sections to preserve same-date cross-asset dependence.

## Decision criteria

Let `delta = QLIKE_augmented - QLIKE_baseline`.

- `TEST_COMPLETED_ADVANCE` only if the training turnover coefficient is positive, OOS `delta < 0`, and the 95% moving-block bootstrap CI upper bound for `delta` is below zero.
- `TEST_COMPLETED_REJECT` if the training turnover coefficient is non-positive, or if the 95% CI lower bound for `delta` is above zero.
- Otherwise `TEST_COMPLETED_INCONCLUSIVE`.

No feature/target horizons, grid phase, date splits, eligibility, models, metric, bootstrap design or thresholds may be tuned after viewing OOS results. Report all exclusions and the actual number of symbols, observations and dates. This is one predeclared test; do not search variants.