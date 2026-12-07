# Next-agent task — MEXC cross-sectional dispersion and forward market volatility

**Task ID:** \`MEXC-CROSS-SECTIONAL-DISPERSION-FORWARD-MARKET-RV3-2026-12-08\`  
**Priority:** NORMAL — distinct cross-sectional disagreement mechanism  
**Difficulty:** MEDIUM  
**Starting main HEAD:** \`81af4ca4091f9495f9c0c49f3b835ef18f23f3dd\`  
**Input cohort:** \`data/mexc/strategy_inputs/20261207-data-eligible-crypto-usdt-perps/\`

## Objective

Test whether cross-sectional dispersion in the fixed MEXC cohort's completed daily returns predicts the next three-day realized volatility of the cohort-level equal-weight return, beyond the same-day cohort return and recent cohort momentum and volatility.

**Frozen research question:** When constituent returns are more dispersed than usual on a completed UTC day, does the equal-weight cohort's market-level return volatility increase over the next three daily intervals, conditional on the same-day cohort return, prior five-day cohort momentum and prior five-day cohort volatility?

This is a time-series forecast diagnostic for an aggregate cohort statistic. It is not a strategy, portfolio simulation or claim about the full historical MEXC universe.

## Novelty and admission gate

The mechanism is cross-sectional disagreement: dispersion measures the spread of constituent returns around the cohort mean, whereas positive breadth measures the fraction of constituents with positive returns. The preceding breadth study tested a different target (forward cohort return), and the downside-shock / volatility-compression studies tested constituent-level future volatility. This task instead tests whether cross-sectional dispersion predicts future **cohort-level** realized volatility.

Before execution, compare this exact mechanism and target against every current experiment on \`main\`. If it is materially redundant, do not run it; document the overlap and prepare a genuinely distinct alternative.

## Reconciliation and input boundaries

1. Read the current README, the completed cohort-breadth task/results, the downside-shock results and this task.
2. Fetch the exact latest \`main\` HEAD before writing; the recorded starting SHA is a reference, not permission to overwrite later work.
3. Reuse the shared hash-verifying panel loader and the committed MEXC-only input cohort. No new market-data requests, other-venue substitution or cohort re-selection.
4. Preserve all 256 pinned symbols at every observation. The panel is a current-catalogue survivor cohort, not an accepted or historically complete MEXC universe.
5. Verify the source-manifest SHA-256 \`f481853abf61364959b835c7ea42c8d69760b1f1b5d137e2ee532b7088ce7c5f\`, candle-panel SHA-256 \`82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24\`, and the exact 731-bar UTC calendar from 2024-12-07 through 2026-12-07.
6. Source acceptance and historical-universe acceptance remain \`NOT_ESTABLISHED\`.

## Freeze the hypothesis before computing forward targets

Create a concise preregistration in a new experiment directory before calculating any forward-target outcomes. Do not tune the definitions below after outcome inspection.

### Daily cohort variables

For each symbol \(i\) and UTC day \(t\):

\`r[i,t] = log(close[i,t] / close[i,t-1])\`

For each day with all 256 cohort members:

- **Cohort return:** \`m[t] = mean_i(r[i,t])\`.
- **Cross-sectional dispersion:** \`D[t] = sqrt(mean_i((r[i,t] - m[t])^2))\`, using population standard deviation across all 256 symbols.
- **Prior five-day cohort momentum:** \`M5[t] = sum(m[t-5], ..., m[t-1])\`.
- **Prior five-day cohort volatility:** \`RV5[t] = sqrt(sum(m[u]^2 for u=t-5..t-1))\`.

The prior momentum and volatility exclude the current signal-day return.

### Information-time-safe predictor scaling

At each signal day \(t\), standardize each predictor using only its prior 60 daily observations \(t-60\) through \(t-1\), with population standard deviation:

- \`z_D[t]\` from prior 60 values of cross-sectional dispersion;
- \`z_m[t]\` from prior 60 values of cohort return;
- \`z_M5[t]\` from prior 60 values of the prior-momentum series;
- \`z_RV5[t]\` from prior 60 values of the prior-volatility series.

Exclude the current observation from its own scaling window. Fail closed and retain an explicit invalid reason if a feature is unavailable, non-finite or has zero historical standard deviation. Do not impute values or drop cohort members.

Start the first signal at common-calendar index 66.

### Forward target and event schedule

- **Target:** \`forward_market_RV3[t] = sqrt(m[t+1]^2 + m[t+2]^2 + m[t+3]^2)\`.
- The target uses only the next three completed cohort returns, strictly after the signal-day close.
- Sample at non-overlapping three-day intervals: signal indices \`66, 69, 72, ...\` through the final index with all three forward returns (expected 726 on a 731-bar calendar).
- Keep every scheduled event in the event file. Preserve explicit invalid reasons rather than silently dropping events.

This target is a volatility measure of the cohort's equal-weight mean return. It is not the average of individual constituent volatilities.

## Primary model and baseline

Estimate a time-series OLS model on valid scheduled events:

\`log1p(forward_market_RV3[t]) = alpha + beta_D*z_D[t] + beta_m*z_m[t] + beta_M5*z_M5[t] + beta_RV5*z_RV5[t] + error[t]\`

The primary parameter is \`beta_D\`. A positive coefficient supports the preregistered positive dispersion/forward-volatility association; a non-positive coefficient does not. This is an association, not causation.

Use the nested baseline without dispersion:

\`log1p(forward_market_RV3[t]) = alpha + beta_m*z_m[t] + beta_M5*z_M5[t] + beta_RV5*z_RV5[t] + error[t]\`

Use a deterministic least-squares method with explicit rank and finite-value checks. No external statistical dependency is required. Do not add predictors, thresholds, horizons, model variations or parameter searches after seeing results.

## Chronological assessment

- Sort valid events chronologically.
- Use the first floor(70% of valid scheduled events) for development and the remaining events for a chronological holdout.
- Fit full and baseline coefficients on development events only; evaluate both on holdout without refitting or tuning.
- Report holdout RMSE, MAE and paired change in squared prediction error (baseline loss minus full-model loss).
- Also report full-sample, development and holdout-only descriptive \`beta_D\` estimates when estimable; distinguish these from the development-fitted holdout forecast.
- Use a circular moving-block bootstrap over chronological event rows, block length five events, 2,000 replications and fixed seed \`20261211\`, for descriptive uncertainty around full-sample \`beta_D\`. Use a paired five-event block bootstrap for the holdout loss difference if sufficient holdout events exist.
- Bootstrap intervals are descriptive, not automatic promotion gates.
- Do not claim pristine independent OOS history: the panel has prior repository exposure. The chronological holdout is hypothesis-specific exploratory validation.

## Tests and implementation

Add focused deterministic tests for:

1. Exact population cross-sectional dispersion and equal-weight mean-return calculation.
2. Complete 256-symbol cohort enforcement and missing-day rejection.
3. Prior five-day momentum/volatility indexing and exclusion of signal-day values.
4. Forward market-RV3 target timing and strict separation from predictor dates.
5. Prior-60-day standardization that excludes the current observation.
6. Event cadence, earliest valid index and final complete target index.
7. Zero-variance and rank-deficiency fail-closed behavior.
8. OLS coefficient recovery on synthetic data with known coefficients.
9. Development-only fitting and unchanged holdout predictions.
10. Deterministic circular and paired block-bootstrap behavior.
11. Invalid scheduled-event retention and reproducible output generation.

Produce \`PREREGISTRATION.json\`, \`RESULTS.json\`, \`RESULTS.md\` and \`EVENT_RESULTS.csv\`. Add a per-symbol file only if it answers a distinct question; do not create one to satisfy a template. Include code/data hashes, dates, counts, invalid observations, model coefficients, baseline comparison, holdout metrics, bootstrap intervals and limitations.

Use the existing deterministic strategy-test workflow or the lightest appropriate extension. Run the study once after tests pass, repair real implementation defects without weakening tests, and commit all inspectable evidence to \`main\` with fast-forward/rebase-safe persistence. Independently regenerate outputs byte-for-byte and verify the exact final HEAD.

## Boundaries and interpretation

- No new MEXC requests, other-venue data, funding feature, strategy parameter search, paper/mock trading, portfolio simulation, future-data capture, live orders or capital deployment.
- No claims of causation, profitability, a complete historical MEXC universe or pristine untouched OOS.
- No modifications to previous experiment definitions/results or the separate ChatGPT/app schedule, prompts, connected services, permissions or secrets.
- Report negative or inconclusive evidence honestly.

## Handoff

Report the exact audited commit, CI run, verified input hashes, event counts, full/development/holdout dispersion coefficient, bootstrap interval, holdout RMSE/MAE for full and baseline models, paired forecast-loss change, invalid events and limitations. Prepare one further distinct MEXC-native historical hypothesis only after checking novelty and data feasibility; do not automatically start another candidate.
