# Next-agent task — MEXC OHLC range-information variance forecast

**Task ID:** `MEXC-OHLC-RANGE-VARIANCE-FORECAST-2026-12-09`
**Status:** READY — candidate replication only; not an admitted strategy
**Difficulty:** LOW
**Timebox:** maximum 2 substantive cycles or 2 calendar days from execution start, whichever expires first
**Mode:** offline historical predictive diagnostic; no trading simulation

## Objective

Test one frozen question: does a daily Garman–Klass OHLC variance proxy add predictive information for the next seven completed daily squared close-to-close returns beyond an own-history close-to-close variance baseline, across the pinned 256-contract MEXC cohort?

This is a measurement/predictive-information replication, not intraday realized-volatility measurement, causal price discovery, contagion or tradable alpha. Do not compare multiple range estimators or tune variants.

## Mandatory pre-outcome actions

1. Reconcile current `main`, README, this task, discovery decision, institutional long/short policy and prior volatility, downside-shock, breadth, liquidity and peer-volatility results.
2. Record exact UTC start, cycle/timebox, code/config hash and frozen acceptance rules before calculating any evaluation outcomes.
3. Use the existing shared loader and verify all pinned input hashes and 256-symbol digest below. If repository files/artifact are unavailable or fail verification, stop with an execution/source limitation; do not acquire replacement data.
4. Freeze code and configuration hash before outcome calculation. No tuning after validation inspection.

## Immutable data boundary

- Recovery ZIP SHA-256: `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`
- Coverage SHA-256: `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f`
- Candle panel SHA-256: `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24`
- Funding panel SHA-256: `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed`
- Sorted cohort digest: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`
- Fixed cohort: all 256 pinned MEXC USDT-perpetual current-catalogue survivors. Source and historical-universe acceptance remain `NOT_ESTABLISHED`.
- Never read, summarize, derive features/targets from, or pass indices 584–730 to research code. Eligible history ends at index 583.
- No MEXC/other-venue requests, future capture, paper/mock trading, live orders, capital deployment, new workflows or external automation changes.

## Frozen definitions

For each asset and completed daily bar t, calculate Garman–Klass daily variance proxy:

`GK_t = 0.5[ln(H_t/L_t)]^2 - (2 ln 2 - 1)[ln(C_t/O_t)]^2`.

Validate O,H,L,C are finite and positive and satisfy L <= min(O,C) <= max(O,C) <= H. Invalid rows fail closed; do not repair/interpolate.

Baseline predictors: own-history mean of the prior 7 and prior 28 completed daily squared close-to-close simple returns, both ending no later than t. Augmented predictor: add the trailing 7-bar arithmetic mean of GK_t as one untransformed additional feature. Fit one pooled linear model with asset fixed effects to log(target + 1e-12); standardize all predictors using development-only statistics, then exponentiate predictions to obtain strictly positive variance forecasts. Use the same fixed epsilon (1e-12 in squared-return units) for target/log handling throughout. Freeze exact scaling, missing-data and model implementation before outcomes. QLIKE must receive strictly positive forecasts; fail closed on non-finite/non-positive predictions rather than clipping. No funding feature (settlement time is not publication availability).

Target: sum of the next seven completed daily squared close-to-close simple returns after t. No target may overlap the training/validation boundary.

Chronology:
- Development origins: 28–430 inclusive; every target must end by index 437.
- Exploratory validation origins: 438–576 inclusive; every target must end by index 583.
- No outcome array or research function may receive indices 584–730. Do not inspect or summarize them.
- Validation is exploratory due to prior repository exposure; not pristine OOS.

## Frozen evaluation

Primary metric: paired mean QLIKE difference (baseline minus augmented; positive favors augmented). Secondary: log-RMSE and pooled OOS R² against the development-mean target benchmark. Use a seven-date circular block bootstrap, 5,000 replicates, fixed seed `20261209`, for the paired QLIKE mean interval. Report sample counts, per-asset contribution concentration and date concentration. No subgroup, asset-removal, alternate-window, alternate-estimator or parameter searches.

Advance only if:
1. Augmented QLIKE improves on validation and its 95% block-bootstrap interval is strictly above zero;
2. log-RMSE is not worse;
3. pooled OOS R² versus the development-mean benchmark is positive;
4. improvement is not dominated by one asset/date (top asset contribution <=25% of positive per-asset contribution; top five <=60%; largest date <=20% of positive date contribution);
5. no chronology, missingness, or input-integrity invariant fails.

Otherwise conclude INCONCLUSIVE/NOT ADVANCED (or execution failure if inputs/code cannot run). Do not tune, reverse, or reopen.

## Deliverables

- Reproducible implementation and deterministic tests for OHLC invariants, exact GK formula, feature/target chronology, boundary exclusion and fixed-cohort fail-closed behavior.
- RESULTS.md and RESULTS.json with source hashes, code/config hash, chronology, metrics, concentration and limitations.
- Explicit disposition and closure; preserve negative/inconclusive evidence.
- Prepare the next task: fresh candidate discovery using only pinned offline data, at most three materially distinct mechanisms, with all closed hypotheses protected. If this candidate fails, do not repeat range estimators as cosmetic variants.

## Completion — 2026-12-09

**Disposition: INCONCLUSIVE — NOT ADVANCED.** The 256-contract pinned survivor cohort produced 103,168 development and 35,584 exploratory validation asset-date observations. Mean QLIKE improvement (baseline minus augmented) was -0.00039963; seven-date circular bootstrap 95% interval [-0.00120317, +0.00024403]; log-RMSE worsened from 1.193918 to 1.198149; pooled OOS R² versus the development-mean target was deeply negative. The augmented forecast had an extreme finite maximum of about 1.19 billion. Do not tune, reverse, clip or try alternate range estimators.

The archive, coverage, raw contract, catalogue snapshot, 256-symbol digest, all selected raw candle/funding member hashes, contract identities, OHLC checks and funding page/count metadata were verified. Only indices 0–583 were parsed into model arrays; indices 584–730 were not accessed.

Process qualifications: the shared loader was not imported; expected compact panel hashes were not rebuilt; implementation hash was captured after first outcome calculation; four tests passed locally but no GitHub CI ran. These are disclosed in [RESULTS.md](../experiments/20261209-ohlc-range-variance-forecast/RESULTS.md). Source and historical-universe acceptance remain NOT_ESTABLISHED.

Successor: [fresh candidate discovery after OHLC](MEXC-FRESH-CANDIDATE-DISCOVERY-2026-12-09-POST-OHLC.md), issue #68.

