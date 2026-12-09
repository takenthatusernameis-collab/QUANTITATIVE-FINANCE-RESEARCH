# MEXC OHLC range-information variance forecast — results

**Disposition: INCONCLUSIVE — NOT ADVANCED.** The fixed Garman–Klass feature did not improve the own-history baseline on the exploratory validation sample. No trading strategy was admitted.

## Frozen chronology
- Timebox LOW; start 2026-12-09T10:16:40Z; hard expiry 2026-12-11T10:16:40Z.
- Development origins 28–430: 403 dates, 103,168 observations; targets end by index 437.
- Exploratory validation origins 438–576: 139 dates, 35,584 observations; targets end by index 583.
- Indices 584–730 were not parsed into the model arrays or passed to the outcome engine.

Baseline: prior 7- and 28-day means of squared daily simple returns. Augmented: add trailing 7-day mean Garman–Klass OHLC variance. Both models use asset fixed effects, development-only standardization, OLS on log(target+1e-12), and exponentiated forecasts. Target is the next seven completed daily squared simple returns. No funding feature.

## Validation

| Metric | Baseline | Augmented |
|---|---:|---:|
| Mean QLIKE (lower better) | 1.123994 | 1.124394 |
| Log-RMSE (lower better) | 1.193918 | 1.198149 |
| Pooled OOS R² vs development mean | -2.3409e14 | -1.5823e15 |

Paired QLIKE improvement (baseline minus augmented): **-0.00039963**. Seven-date circular block-bootstrap 95% interval (5,000 replicates, seed 20261209): **[-0.00120317, +0.00024403]**.

The augmented model worsened log-RMSE and produced an extremely unstable finite upper tail: maximum forecast approximately **1.19 billion** squared-return units, versus **460 million** for the baseline. Forecasts were not clipped or repaired. Positive QLIKE-improvement concentration: top asset 21.78%, top five assets 59.92%; top date 10.13%, top five dates 39.20%. Only 46/139 validation dates had positive average improvement.

## Input verification and deviations

Verified recovery ZIP, coverage, raw contract and catalogue snapshot SHA-256 values; exact 256-symbol cohort digest; all 256 selected raw candle-member and funding-member hashes against coverage; funding page/count metadata (679,301 rows); contract identity, OHLC validity and 584-day common prefix.

Material deviations:
1. Repository shared loader was not imported; a separately implemented fail-closed archive loader was used.
2. Expected compact candle/funding panel hashes were not independently rebuilt and matched. Raw per-symbol hashes were verified instead; funding was not a model feature.
3. Implementation hash was captured after first outcome calculation; only the frozen definitions/config hash was recorded before fitting.
4. Four deterministic tests passed locally against the preceding local implementation draft; the exact final GitHub file bytes were not rerun. No GitHub-hosted CI run was performed.

This is an exploratory reproduction with qualifications, not a fully compliant shared-loader/CI reproduction. Source and historical-universe acceptance remain **NOT_ESTABLISHED**. The cohort is current-catalogue survivor-biased; validation is not pristine OOS.

## Decision

**INCONCLUSIVE — NOT ADVANCED.** QLIKE improvement is negative and its interval crosses zero; log-RMSE is worse; pooled OOS R² is deeply negative; forecasts are numerically unstable. Do not tune, reverse, change estimator, clip forecasts, inspect the excluded final segment, or reopen this experiment. This is not a universal conclusion about other range estimators.

No new MEXC/other-venue requests, workflows, future capture, paper/mock trading, live orders, capital deployment or external automation changes occurred.
