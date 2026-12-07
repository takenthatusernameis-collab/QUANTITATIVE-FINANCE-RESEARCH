# Next-agent task — MEXC downside-shock and forward volatility asymmetry

**Task ID:** `MEXC-DOWNSIDE-SHOCK-FORWARD-RV3-2026-12-08`  
**Priority:** NORMAL — distinct historical hypothesis  
**Difficulty:** MEDIUM  
**Starting main HEAD:** `1c74f0c5ef2931d0b30eee21bd8e27a8a95a2987`  
**Input cohort:** `data/mexc/strategy_inputs/20261207-data-eligible-crypto-usdt-perps/`  
**Prior experiment:** `research/experiments/20261208-volatility-compression/`

## Objective

Test a different volatility mechanism after the compression hypothesis produced the opposite of its expected direction:

**Does a negative daily return predict higher forward three-day realized volatility than an equally large positive return, after controlling for the absolute size of the signal-day move and recent five-day realized volatility?**

This is a volatility-asymmetry / downside-shock forecasting question. It is not a directional strategy or trading simulation.

## Fixed inputs and boundaries

- Use the exact 256-symbol cohort in the committed source manifest; do not select symbols by performance, volume, familiarity or outcome.
- The cohort remains a current-catalogue survivor cohort, not an accepted or historically complete MEXC universe.
- Reuse the shared hash-verifying panel loader and the exact committed candle panel. Do not fetch new data or substitute another venue.
- Expected common candle calendar: 731 UTC daily bars from 2024-12-07 through 2026-12-07.
- Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`.
- The same underlying panel has already been used for the trend/HODL, CLV and volatility-compression studies. Any chronological holdout is hypothesis-specific exploratory validation, not pristine untouched market history.

## Frozen definitions

For every symbol and signal day (t), using completed daily closes only:

1. Daily log return:
   `r[t] = log(close[t] / close[t-1])`.
2. Downside indicator:
   `down[t] = 1 if r[t] < 0, otherwise 0`.
3. Absolute signal move:
   `abs_move[t] = abs(r[t])`.
4. Trailing realized volatility control:
   `prior_RV5[t] = sqrt(sum(r[d]^2 for d=t-4..t))`.
   This includes the signal-day close-to-close return and therefore controls for the magnitude of the same move whose sign is being tested.
5. Forward target:
   `forward_RV3[t] = sqrt(sum(r[d]^2 for d=t+1..t+3))`.
   This begins strictly after the signal-day close.

Sample every three common UTC daily bars. Use the same non-overlapping event schedule as the preceding RV3 research where all 256 contracts have the required five-day history and three forward returns. Require full-cohort membership at every event; no gaps, imputation or silent symbol dropping.

## Primary statistic

For each event independently, fit the cross-sectional ordinary least squares model:

`log1p(forward_RV3) = intercept + beta_down * down + beta_abs * zscore(abs_move) + beta_prior * zscore(prior_RV5) + error`.

- Standardize the two continuous predictors within each event using population standard deviation. If a predictor has zero variance or the design matrix is rank deficient, mark the event invalid with an explicit reason; do not change the model.
- The primary statistic is the event-average `beta_down`. A positive coefficient supports downside-associated forward volatility after controlling for absolute move and trailing RV5; a zero or negative coefficient does not.
- Report event coefficient distribution, median, standard deviation, valid/invalid event counts and the event-level result across all dates.

Secondary diagnostics:
- Report the raw difference in mean and median forward RV3 between negative- and positive-return symbols, with counts.
- Report the same negative-versus-positive comparison within event-level absolute-return quintiles, with deterministic symbol-ascending tie-breaks. Report cell coverage; do not impute empty cells.
- Report coefficient stability across chronological development/holdout segments and across event dates.
- Use a circular moving-block bootstrap over the event-level beta series (block length five events, 2,000 replications, fixed seed 20261209) as descriptive uncertainty only.
- No parameter search, threshold optimization, alternative horizons, post-result model changes or strategy P&L.

## Chronological assessment

Use the first floor(70% of valid scheduled events) as a descriptive development segment and the remaining events as a descriptive chronological holdout. Do not fit or tune on either segment. Explicitly state that the underlying dataset has prior research exposure; do not claim independent confirmation.

## Implementation and tests

1. Read the current README, the previous compression preregistration/results and shared loader. Reconcile latest `main` before writing.
2. Freeze this hypothesis and definitions in a concise preregistration before computing outcomes.
3. Implement an offline deterministic historical test. Use stdlib-only OLS or a small independently tested helper; do not add dependencies without justification.
4. Add focused tests for log-return timing, prior-RV5 and forward-RV3 non-overlap, event cadence, predictor standardization, rank-deficiency fail-closed behavior, OLS coefficient recovery on synthetic data, negative/positive sign interpretation, quintile tie-breaks, block-bootstrap reproducibility, common-calendar gap rejection and byte-for-byte result regeneration.
5. Produce `RESULTS.md`, `RESULTS.json`, `EVENT_RESULTS.csv` and `PER_SYMBOL_RESULTS.csv`, including code/data hashes, dates, counts, invalid-event reasons, limitations and the actual sign of the primary estimate.
6. Run the study only once after deterministic tests pass; fix actual implementation defects rather than weakening assertions.
7. Reuse the existing strategy-test Actions workflow or local runner where appropriate. Do not add a separate workflow or a future-data capture process solely for this hypothesis.
8. Commit implementation, preregistration and results to `main` with fast-forward/rebase retries only; independently verify the committed outputs.

## Research principles and boundaries

- OOS is a development principle, not a workflow mandate. Use chronological reporting proportionate to this question and disclose prior data exposure.
- Prefer historical analysis. No forward paper/mock trading, positions, ledgers, live-updating simulated equity, mock accounts, live orders or capital deployment.
- No funding predictor, execution proxy, trading-cost model or portfolio simulation is needed.
- Negative or inconclusive results are valid outcomes.
- Do not modify the prior experiments or the separate ChatGPT/app schedule, prompts, connected services, permissions or secrets.

## Handoff

Report the exact audited commit, CI run, event counts, average and median downside coefficient, descriptive bootstrap interval, raw and magnitude-conditioned comparisons, invalid events and limitations. Then prepare one further distinct historical MEXC-native hypothesis for the subsequent agent; avoid re-running or retuning the compression and CLV experiments.
