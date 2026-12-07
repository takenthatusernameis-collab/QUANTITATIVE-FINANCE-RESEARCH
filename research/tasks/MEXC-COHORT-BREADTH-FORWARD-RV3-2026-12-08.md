# Next-agent task — MEXC cohort breadth and forward three-day return

**Task ID:** `MEXC-COHORT-BREADTH-FORWARD-RV3-2026-12-08`  
**Priority:** NORMAL — distinct aggregate-market mechanism  
**Difficulty:** MEDIUM  
**Starting main HEAD:** `64d5a7e29fd72967eaa8c4d25a4894dbcde2c3fa`  
**Input cohort:** `data/mexc/strategy_inputs/20261207-data-eligible-crypto-usdt-perps/`  
**Related completed diagnostics:** volatility compression, CLV close pressure and downside-shock/forward-RV3

## Objective

Test whether broad cross-sectional participation contains information about the next three-day equal-weight MEXC cohort return beyond the contemporaneous cohort return, recent cohort momentum and recent cohort volatility.

**Frozen research question:** When a larger-than-usual fraction of the fixed MEXC cohort has a positive daily return, does the equal-weight cohort tend to have a stronger return over the next three daily intervals, conditional on the same-day equal-weight return and the preceding five-day cohort momentum and volatility?

This is an aggregate market-breadth forecasting diagnostic. It is not a directional strategy, portfolio simulation or claim about the full historical MEXC universe.

## Reconciliation and input boundaries

1. Read the current README, the completed downside-shock preregistration/results and this task.
2. Fetch the exact latest `main` HEAD before writing; the recorded starting SHA is a reference, not permission to overwrite later work.
3. Reuse the exact hash-verifying shared panel loader and the committed MEXC-only input cohort. No new market-data requests, other-venue substitution or cohort re-selection.
4. Preserve all 256 pinned symbols at every observation. The panel is a current-catalogue survivor cohort, not an accepted or historically complete MEXC universe.
5. The common candle calendar is expected to contain 731 UTC daily bars from 2024-12-07 through 2026-12-07. Verify the panel hashes and exact calendar before analysis.
6. Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`.

## Freeze the hypothesis before computing targets

Create a concise preregistration in the new experiment directory before calculating the forward-target results. The following definitions are fixed; do not tune them after outcome inspection.

### Daily cohort variables

For each symbol (i) and UTC day (t), calculate the completed close-to-close log return:

`r[i,t] = log(close[i,t] / close[i,t-1])`.

For each day with all 256 members:

- **Positive breadth:** `B[t] = count_i(r[i,t] > 0) / 256`. Exactly zero returns are not positive.
- **Equal-weight cohort daily return:** `m[t] = mean_i(r[i,t])`. This is a fixed-cohort cross-sectional summary of log returns, not a simulated account.
- **Prior five-day cohort momentum:** `M5[t] = sum(m[t-5], ..., m[t-1])`. Exclude the current signal-day return.
- **Prior five-day cohort volatility:** `RV5[t] = sqrt(sum(m[u]^2 for u=t-5..t-1))`. Exclude the current signal-day return.

### Information-time-safe predictor scaling

At each signal day (t), standardize each predictor using only its prior 60 daily observations, `t-60` through `t-1`, with population standard deviation:

- `z_B[t]` from the prior 60 values of `B`;
- `z_m[t]` from the prior 60 values of `m`;
- `z_M5[t]` from the prior 60 values of the prior-momentum series;
- `z_RV5[t]` from the prior 60 values of the prior-volatility series.

Do not include the current value in its own scaling window. Fail closed and record an invalid observation if a feature is unavailable, non-finite or has zero historical standard deviation. Do not silently drop members or fill values.

Start the first signal at common-calendar index 66, so every predictor has the required 60-day pre-signal history, including the earliest prior-momentum and prior-volatility observations.

### Forward target and event schedule

- **Target:** `forward_m[t] = sum(m[t+1], m[t+2], m[t+3])`. This is the next-three-daily-interval cumulative equal-weight cohort log-return summary.
- Sample at non-overlapping three-day intervals: signal indices `66, 69, 72, ...` through the final index for which all three forward daily cohort returns exist (expected 726 on a 731-bar calendar).
- Keep every scheduled event in the event file. Preserve an explicit invalid reason rather than silently dropping an event.
- Do not use any target-day value to calculate breadth, controls or scaling at the signal date.

## Primary model and baseline

Estimate a time-series OLS model on the event sample:

`forward_m[t] = alpha + beta_B*z_B[t] + beta_m*z_m[t] + beta_M5*z_M5[t] + beta_RV5*z_RV5[t] + error[t]`.

The primary parameter is `beta_B`. A positive coefficient supports the preregistered breadth-confirmation hypothesis after the stated controls; a non-positive coefficient does not. This is an association and not causation.

Use a nested baseline without breadth:

`forward_m[t] = alpha + beta_m*z_m[t] + beta_M5*z_M5[t] + beta_RV5*z_RV5[t] + error[t]`.

Use a deterministic least-squares method with explicit rank and finite-value checks. No external statistical dependency is required. Do not add predictors, thresholds, horizons, model variations or parameter searches after seeing the results.

## Chronological assessment

- Sort valid events chronologically.
- Use the first floor(70% of valid scheduled events) for development and the remaining events for a chronological holdout.
- Fit the full and baseline regression coefficients on development events only; evaluate both models on the holdout without refitting or tuning.
- Report holdout RMSE, MAE and the paired change in squared prediction error (baseline loss minus full-model loss). Positive improvement means the model including breadth performed better.
- Also report full-sample, development and holdout descriptive `beta_B` estimates when estimable; clearly distinguish the development-fitted holdout forecast from descriptive holdout-only regression.
- Use a circular moving-block bootstrap over chronological event rows, block length five events, 2,000 replications and fixed seed `20261210`, for descriptive uncertainty around the full-sample `beta_B`. Use a paired five-event block bootstrap for the holdout loss difference if sufficient holdout events exist. Treat intervals as descriptive, not automatic promotion gates.
- Do not claim pristine independent OOS history: the underlying panel has already been used for several repository studies. The chronological holdout is hypothesis-specific exploratory validation.

## Tests and implementation

Add focused deterministic tests for:

1. Exact positive-breadth calculation, including zero-return treatment and complete 256-symbol cohort enforcement.
2. Equal-weight mean log-return construction.
3. Prior five-day momentum/volatility indexing and exclusion of signal-day values.
4. Three-day forward target timing, with no overlap into any predictor.
5. Prior-60-day standardization that excludes the current observation.
6. Event cadence, earliest valid index and final complete target index.
7. Zero-variance and rank-deficiency fail-closed behavior.
8. OLS coefficient recovery on synthetic data with known coefficients.
9. Development-only fitting and unchanged holdout predictions.
10. Deterministic paired block-bootstrap behavior.
11. Missing-day and incomplete-cohort rejection.
12. Byte-for-byte output regeneration.

Produce `PREREGISTRATION.json`, `RESULTS.json`, `RESULTS.md`, `EVENT_RESULTS.csv` and `PER_SYMBOL_RESULTS.csv` only if a per-symbol diagnostic adds value; do not create a per-symbol output merely to match a template. Include code/data hashes, dates, counts, invalid observations, model coefficients, baseline comparison, holdout metrics, bootstrap intervals and limitations.

Use the existing deterministic strategy-test workflow or the lightest appropriate extension. Run the study once after tests pass, repair real implementation defects without weakening tests, and commit all inspectable evidence to `main` with fast-forward/rebase-safe persistence. Independently verify the committed outputs and exact current HEAD.

## Research interpretation and boundaries

- A positive breadth coefficient alone does not establish a profitable strategy; this task has no P&L, portfolio, cost model, funding predictor or execution claim.
- The cohort uses current-catalogue survivor instruments; do not claim a complete or historically representative MEXC universe.
- No new MEXC requests, other-venue data, funding feature, strategy parameter search, paper trading, mock account, live-updating simulated equity, live orders or capital deployment.
- No future-data capture or new recurring workflow is required.
- Report negative or inconclusive evidence honestly.
- Do not modify previous experiment definitions/results or the separate ChatGPT/app schedule, prompts, connected services, permissions or secrets.

## Handoff

Report the exact audited commit, CI run, verified input hashes, event counts, full/development/holdout breadth coefficient, block-bootstrap interval, holdout RMSE/MAE for full and baseline models, paired forecast-loss change, invalid events and limitations. Then prepare one further distinct MEXC-native historical hypothesis for the subsequent agent; do not automatically start another candidate without first checking novelty against current experiments and the remaining data-feasibility constraints.
