# Successor task — independent audit of MEXC cross-sectional dispersion forecast

**Task ID:** `MEXC-CROSS-SECTIONAL-DISPERSION-INDEPENDENT-AUDIT-2026-12-09`  
**Status:** READY — independent verification only; no hypothesis reopening  
**Difficulty:** LOW  
**Start:** 2026-12-09T21:09:28Z  
**Implementation deadline:** 2026-12-10T21:09:28Z  
**Final conclusion deadline:** 2026-12-11T21:09:28Z  
**Hard cap:** two substantive cycles or two calendar days, whichever occurs first  
**Mode:** offline historical audit; research-only

## Objective

Independently audit the completed [MEXC cross-sectional return-dispersion volatility forecast](../experiments/20261209-cross-sectional-dispersion-vol-forecast/RESULTS.md). Verify the frozen calculations, result metrics, source integrity, chronological boundary and reproducibility. Do not tune, extend, or reopen the hypothesis.

The current disposition is **INCONCLUSIVE — NOT ADVANCED**. The audit may correct a reporting/calculation defect, but it must not convert this into a new model search or use the excluded final segment.

## Starting evidence and exact inputs

Reconcile current `main`, the README, the original task, preregistration, implementation, tests, source manifest, results Markdown/JSON, and issue #71.

Use only the already committed offline panel directory:

`data/mexc/strategy_inputs/20261207-data-eligible-crypto-usdt-perps/`

Expected hashes:
- Candle panel SHA-256: `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24`
- Funding panel SHA-256: `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed`
- Cohort manifest SHA-256: `bc72e39ddf082af838c317861c5818d746b50ead` (Git blob SHA is not a content SHA-256; recompute file bytes).
- Sorted 256-symbol cohort digest: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`

The 256 instruments are a current-catalogue survivor cohort. Source and historical-universe acceptance remain `NOT_ESTABLISHED`.

## Frozen model to audit — do not alter

- Daily close-to-close simple returns for exactly 256 symbols.
- Predictor: cross-sectional population variance (ddof=0) of all 256 returns ending at signal close t.
- Baseline predictors: equal-weight cohort RV1, RV7 and RV28 through t.
- Augmented model: baseline plus the single cross-sectional dispersion predictor.
- Target: sum of the next seven squared equal-weight cohort daily returns, strictly after t.
- Pooled OLS on log target, development-only predictor scaling and fitting, no validation refit, no clipping or smearing correction.
- Development origins 28–430 inclusive; validation origins 438–576 inclusive. Each target ends by index 583.
- Indices 584–730 must not enter signal, target, model, diagnostic, bootstrap or reported outcome calculations. Source-file byte hashing for integrity is separate from outcome access; do not parse or use final-segment price values.
- No funding data or predictive funding feature.

## Priority audit finding to resolve

The committed implementation currently computes:

`r2 = 1 - sum((y_validation - mean(y_development))**2) / sum((y_validation - mean(y_validation))**2)`

This is not the conventional model OOS R-squared versus the development-mean benchmark described in the report. It measures the development-mean forecast's squared error relative to validation-mean variation; it does not use either model's validation predictions.

Independently calculate, for both baseline and augmented model:

`R2_OOS = 1 - SSE(model_validation_predictions) / SSE(validation_actuals - mean(development_actuals))`

Also report the development-mean benchmark itself. Clearly distinguish:
1. model OOS R-squared versus the frozen development-mean forecast;
2. QLIKE skill versus the baseline model;
3. log-RMSE for each model.

Quantify whether the existing `-5.599305` is mislabeled and publish the corrected values. Do not silently overwrite the original historical output. Preserve the original result and put any correction in a separately named independent-audit artifact.

## Other required checks

1. Reconstruct the 584-bar outcome matrix and verify exact 256-symbol membership, timestamps and panel hashes.
2. Independently recompute the 403 development and 139 validation observations, target alignment, RV1/RV7/RV28, dispersion, scaling, OLS coefficients and exponentiated forecasts.
3. Recompute validation QLIKE, log-RMSE, paired date-level QLIKE improvement, seven-date circular bootstrap (5,000 replications, seed 20261209), and concentration diagnostics.
4. Confirm whether the reported bootstrap interval and date-level improvement count match an independent implementation.
5. Audit the final-segment boundary. The current source reads the compressed CSV into row strings before selecting indices 0–583, but only converts close values for timestamps in the truncated matrix. Test explicitly that no final-segment price values are parsed or used; a sentinel final-segment close should not affect any output.
6. Review the seven committed tests. Add substantive tests for the actual implementation contracts, not only toy arithmetic or source-string assertions. Cover exact hashes/cohort, 256-member fail-closed behavior, target alignment, development-only fit/scaling, model OOS-R² denominator, final-segment sentinel isolation, deterministic bootstrap and byte-identical regeneration.
7. Check required deliverables. The original task requested a daily-level result file, but the committed experiment directory currently contains only preregistration, source manifest and aggregate results. If absent, add an auditable daily file with origin/date, actual target, baseline/augmented forecasts, baseline/augmented QLIKE and paired improvement, without adding final-segment rows.
8. Verify the implementation/preregistration hashes and explain the two recorded implementation hashes (initial pre-outcome and corrected pre-outcome) without claiming unverifiable provenance.

## Decision and outputs

Do not change the hypothesis, feature, target, sample, model family, primary metric, or original decision gates. The audit must retain **INCONCLUSIVE — NOT ADVANCED** unless it identifies a material implementation/reporting error that requires a separately versioned correction. Even then, do not promote the candidate; the original short, previously exposed validation remains a limitation.

Commit:
- `research/experiments/20261209-cross-sectional-dispersion-vol-forecast/INDEPENDENT_AUDIT.md`
- `INDEPENDENT_AUDIT.json`
- `INDEPENDENT_DAILY_RESULTS.csv` if the original daily file is absent
- substantive deterministic tests under `tests/`
- a concise session report under `reports/sessions/2026-12-09/`

Independently regenerate the audit outputs byte-for-byte. Update README and close issue #72 only if the audit is complete and verified.

## Boundaries

No MEXC or other-venue requests, new artifacts, alternate data, final-segment outcome access, feature/estimator variants, candidate searches, new Actions workflows, future capture, paper/mock trading, live orders, capital deployment, credentials, or external automation/schedule changes. Do not modify the original experiment's frozen results or reopen rejected hypotheses.

## Handoff

At completion, record separately: implementation/test status, input integrity, numerical audit result, reporting corrections, source acceptance, and historical-universe acceptance. If independent numerical reconstruction is blocked by missing bytes or dependencies, report the exact missing item and stop; do not substitute a different dataset.
