# Session report — lower-tail peer beta and validator/state handoff

**Date:** 2026-12-14  
**Canonical parent:** issue #129  
**Latest experiment:** `20261214-lower-tail-peer-beta-forward-downside-semi`  
**Disposition:** TEST_COMPLETED_REJECT (forecast-only)  
**Successor:** issue #130

## Preparation

Before substantive repository work, the requested preparation interval was completed with repeated short terminal waits/checkpoints. The recorded interval exceeded six minutes. The plan was refined to reconcile the current main branch, respect the canonical task #129, preserve the pinned source boundary, complete one empirical test and leave the validator gate explicit.

## Repository reconciliation

The current canonical task was issue #129, not the older issue #121 referenced in a prior conversation turn. Issues #126–#128 were reviewed. The README and issue #129 both required:
- a genuine current-main Git checkout and exact offline validator run;
- completion of #126 only if all raw-to-signal-to-portfolio and canonical-state gates pass;
- one new distinct pre-frozen empirical test;
- independent reproduction and synchronized research-state records.

## Source and experiment

The exact MEXC archive was downloaded through the repository's existing artifact reference and independently checked:
- run 48133793141 / artifact 16212166674;
- SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`;
- ZIP CRC passed;
- 1,167 active cross-margin candle member hashes matched the coverage manifest.

The pre-outcome freeze was committed before the final strict-adjacent-day OOS calculation. An initial preliminary implementation used pandas default fill behavior; that output was discarded after code review, the strict 86,400-second adjacent-day rule was added to the freeze, and the final run was recomputed. Since preliminary outcomes had been seen, the final result is exploratory rather than fully confirmatory. The selected mechanism was asset-specific lower-tail peer beta: own-return sensitivity to the bottom 20% of leave-one-out peer-market returns, estimated over a trailing 120-calendar-day window. The forecast target was next-five-valid-one-day-return downside semivariance; baseline controls were own downside semivariance over 1/5/22 observations.

## Results

- 404 model-ready symbols; all raw typeLabel 0.
- 249,162 training rows; 136,148 OOS rows across 337 dates.
- Baseline date-first QLIKE: 5.80535324.
- Augmented date-first QLIKE: 281927.77703545.
- Difference: +281921.97168; 95% circular seven-date interval [+107.5904,+851113.9201].
- STRK_USDC contributed 99.77% of augmented QLIKE due severe feature/coefficient extrapolation.
- Independent standard-library/NumPy reproduction matched counts and daily QLIKE differences within 6.33e-8.

Disposition: **TEST_COMPLETED_REJECT**. This is a forecast-model rejection, not a causal or trading-alpha result. Model-ready coverage is not all-category.

## #126 portfolio audit and validator limitation

The prior typeLabel 2 sleeve discrepancy was resolved by the independent raw-to-signal portfolio reconstruction. The typeLabel 2 no-funding mean is -0.3439572% per block, matching the published -0.3440%; the 52-common-date equal-sleeve results and all 158 block accounting records reconcile.

The exact current-main validator was fetched through the GitHub connector, but a genuine local Git checkout could not be obtained. `git clone https://github.com/...` failed with `Could not resolve host: github.com`. No local reconstructed API file snapshot is described as a real checkout; no validator pass is claimed. Issue #126 remains OPEN.

## Canonical state updates

Committed:
- experiment preregistration, results, independent reproduction and machine-readable results;
- registry and human/machine predictive/alpha boards;
- scorecard and validator expectations;
- README canonical-state section;
- successor task and issue #130.

Post-commit read-back confirmed:
- 42 registry rows = 41 completed + 1 infeasible;
- dispositions: 7 ADVANCE, 17 INCONCLUSIVE, 17 REJECT, 1 INFEASIBLE;
- alpha/predictive/scorecard latest experiment IDs agree;
- all boards and README point to issue #130;
- validator constants expect the new experiment and task.

No validator pass, deterministic test suite pass or CI run is claimed. No new MEXC requests, workflow edits/dispatches, protected-panel access, trading/capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes were made.

Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.
