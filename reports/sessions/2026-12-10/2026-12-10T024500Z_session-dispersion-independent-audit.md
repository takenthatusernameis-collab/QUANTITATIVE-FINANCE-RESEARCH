# Session report — independent MEXC dispersion forecast audit

**Date:** 2026-12-10  
**Starting main:** `5f14f83193161f7ce6705d531cee698269ca28cb`  
**Audit task:** issue #72  
**Successor:** issue #74

## Work performed

- Reconciled current README, frozen audit task, implementation, tests, preregistration, source manifest, recovery manifest and original results.
- Downloaded existing GitHub Actions artifact 16097339015 (run 47902763003); no exchange/network market-data requests.
- Verified ZIP SHA-256, ZIP integrity, coverage SHA-256, 256 raw candle member hashes, 256 raw funding member hashes, deterministic rebuilt panel hashes and sorted cohort digest.
- Rebuilt only the 584-bar outcome matrix ending at index 583. Later price fields were not converted to numeric or used.
- Independently recomputed the 403 development and 139 validation observations, baseline and augmented OLS forecasts, QLIKE, log-RMSE, corrected OOS R², bootstrap interval and dispersion/date concentration diagnostics.
- Created a daily-level validation output and independent audit report/JSON.
- Added deterministic tests for model OOS R², development-mean benchmark, QLIKE, cutoff sentinel behavior and frozen result invariants.
- Prepared a bounded successor discovery assignment and issue #74.

## Principal finding

The original reported `validation_pooled_oos_r2_vs_development_mean=-5.599305` is mislabeled. It uses the development-mean forecast SSE divided by validation-mean variation; it does not use either model's validation forecasts.

Correct model OOS R², using the development-mean forecast as the denominator benchmark:
- Baseline: 0.5981819537.
- Augmented: 0.5986766459.
- Incremental augmented versus baseline: 0.0004946922.

QLIKE, log-RMSE and the seven-day circular bootstrap reproduce the original reported values exactly. QLIKE remains worse with the dispersion feature (0.399661 versus 0.397969), and its paired confidence interval crosses zero. The original decision remains INCONCLUSIVE — NOT ADVANCED.

## Test and provenance qualification

Five independent calculation/sentinel tests were executed locally and passed. Seven new repository tests were added, but the full repository test suite was not run in a cloned checkout. The current committed implementation was not altered. The recorded preregistration SHA-256 is retained as historical metadata; the exact earlier preregistration bytes were not independently reconstructed, so byte identity is not claimed.

## Deliverables

- `research/experiments/20261209-cross-sectional-dispersion-vol-forecast/INDEPENDENT_AUDIT.md`
- `INDEPENDENT_AUDIT.json`
- `INDEPENDENT_DAILY_RESULTS.csv`
- `tests/test_mexc_dispersion_independent_audit.py`
- `research/tasks/MEXC-FRESH-CANDIDATE-DISCOVERY-POST-DISPERSION-AUDIT-2026-12-10.md`
- GitHub issue #74

Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. No hypothesis was promoted, no candidate outcomes were calculated for the successor, and no new workflows, data requests, trading or automation changes occurred.
