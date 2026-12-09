# Session report — Daily MAX reconciliation and dispersion forecast handoff

**Date:** 2026-12-09  
**Audited main HEAD before this handoff:** `9d266b328bc3c6524da36f57dfa9a98e47db0249`  
**Previous execution assignment:** `MEXC-DAILY-MAX-LS-EXECUTION-2026-12-09`  
**Current completed experiment:** `MEXC-CROSS-SECTIONAL-DISPERSION-VOL-FORECAST-2026-12-09`

## 1. Starting-state reconciliation

The previous handoff's Daily MAX execution was already completed and published before this session. Its frozen 256-contract offline experiment reports **INCONCLUSIVE — no promotion**:

- 58 development weekly observations; net at 5 bp slippage: -0.599790 initial-NAV units.
- 20 exploratory validation observations; net at 5 bp: +0.006407.
- Validation HAC lag-2 p-value: 0.9618; bootstrap 95% CI for mean weekly net: [-0.011823, +0.014642].
- High-MAX long leg net -0.169272; low-MAX short leg net +0.175679.
- The result is not a robust two-sided edge. The final 147 bars were excluded. Source and historical-universe acceptance remain NOT_ESTABLISHED.

The current README and repository history had advanced beyond that handoff. The most recent completed admitted task was the cross-sectional return-dispersion volatility forecast (issue #71), with results committed at main HEAD `9d266b3`.

## 2. Completed dispersion experiment — reconciliation

Verified the original task, preregistration, source manifest, implementation, seven deterministic tests, RESULTS.md and RESULTS.json.

Frozen design:
- 256-contract current-catalogue survivor cohort.
- Predictor: population variance of all 256 same-day close-to-close simple returns.
- Baseline: aggregate RV1, RV7 and RV28; augmented model adds only dispersion.
- Target: next-seven-day sum of squared equal-weight cohort returns.
- Development origins 28–430 (403 observations); validation origins 438–576 (139 observations); target outcomes end by index 583.
- Source panel hashes and cohort digest are pinned. Funding is not used.
- Source and historical-universe acceptance remain NOT_ESTABLISHED.

Reported validation:
- Baseline QLIKE 0.397969; augmented QLIKE 0.399661.
- Paired QLIKE improvement -0.001692; seven-day block-bootstrap 95% interval [-0.006476, +0.003125].
- Augmented log-RMSE 1.105134 versus baseline 1.106194.
- QLIKE improves on 49/139 validation dates.
- Disposition: INCONCLUSIVE — NOT ADVANCED.

## 3. Material reporting issue identified for independent audit

The committed implementation computes:

`1 - SSE(y_validation, mean(y_development)) / SSE(y_validation, mean(y_validation))`

and reports it as pooled model OOS R-squared versus the development-mean target. This expression does not use either model's validation forecasts. It is not the conventional model OOS R-squared relative to the development-mean benchmark.

The correct model-specific calculation should be:

`1 - SSE(y_validation, model_forecast_validation) / SSE(y_validation, mean(y_development))`

for both baseline and augmented model. The reported -5.599305 therefore appears mislabeled. This does not by itself establish that the experiment's primary QLIKE result is wrong; it does mean the OOS-R² number and one decision rationale require independent reconstruction.

The original task also requested a daily-level result file. The committed experiment directory currently contains PREREGISTRATION.json, SOURCE_MANIFEST.json, RESULTS.json and RESULTS.md, but no daily-level CSV. The existing seven tests include toy arithmetic and source-string assertions; the next audit should add tests against the actual model contract and publish daily forecasts/targets if reproducible.

No original result was overwritten. The experiment remains INCONCLUSIVE — NOT ADVANCED pending the independent audit.

## 4. Handoff prepared

Created [MEXC-CROSS-SECTIONAL-DISPERSION-INDEPENDENT-AUDIT-2026-12-09.md](../../tasks/MEXC-CROSS-SECTIONAL-DISPERSION-INDEPENDENT-AUDIT-2026-12-09.md), tracked by [issue #72](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/72).

The LOW-difficulty audit is capped at two substantive cycles or two calendar days. It must:
- verify exact pinned input hashes and cohort;
- independently reproduce the target, predictors, development-only OLS, forecasts, QLIKE, log-RMSE and block bootstrap;
- correctly calculate model OOS R-squared against the development-mean forecast;
- test final-segment sentinel isolation;
- add substantive deterministic tests and a daily-level audit output;
- preserve the original result and no-promotion decision.

Issue #71 was closed as completed after the result was verified. No new market-data requests, workflows, future capture, paper/mock trading, live trading, capital deployment, credentials, or external automation/schedule changes were made.
