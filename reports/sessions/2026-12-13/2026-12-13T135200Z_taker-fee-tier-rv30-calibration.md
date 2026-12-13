# Session report — MEXC taker-fee tier / trailing RV30 calibration

**Session start:** 2026-12-13T13:45:30Z  
**Preparation checkpoint interval:** 2026-12-13T13:45:48Z to 2026-12-13T13:51:52Z (>6 minutes; terminal waits/checkpoints in short increments).  
**Substantive work completed:** 2026-12-13 (after preparation).  
**Parent:** issue #120.  
**Disposition:** TEST_COMPLETED_ADVANCE (descriptive calibration only).

## Preparation and reconciliation

The current main README, issue #120, prior issue #119 closure, registry, both leaderboards, and the exact successor task were reconciled before outcome calculation. The archive was downloaded through the existing GitHub artifact connector; no MEXC endpoint was contacted and no workflow, schedule, credentials, proxy or automation was changed.

The exact archive SHA-256 matched:
`eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.

The exact active cross-margin predicate reproduced 1,167/1,180 instruments. All 1,167 selected candle member hashes matched coverage.csv. All cohort members and category/quote/settlement dimensions were retained in the audit. No protected separate 256-panel indices 584–730 were accessed.

## Candidate screen

Three candidates were screened before outcomes. The selected taker-fee calibration test was frozen in PREREGISTRATION.md before computing RV30. The squared-return concentration idea had only 94 dates satisfying 80% cross-sectional coverage and was not selected due to insufficient chronological support for a robust OOS block design; no target outcomes were calculated. The maker/taker wedge versus downside semivariance was not selected because it was too close to the selected fee schedule mechanism.

## Empirical result

The frozen sample contained 1,100 model-ready instruments with 31 consecutive closes from 2026-11-07 through 2026-12-07, yielding 30 daily returns. The remaining 67 stayed in the full 1,167-member cohort but were not model-ready for this window.

Feature: log1p(10000 × current takerFeeRate), from the 2026-12-08 catalogue snapshot. Outcome: log mean squared 30-session close-to-close log return. Baseline: intercept + quoteCoin fixed effects + log(1+maxLeverage). Augmented: baseline + fee feature.

- Coefficient: −0.7070819074.
- HC3 SE: 0.1290215641.
- HC3 95% interval: [−0.9599595262, −0.4542042885].
- Adjusted R²: −0.0020624565 → +0.0318049623.
- 5,000 within-raw-typeLabel × quoteCoin residualized-feature permutations, seed 20261213: one-sided negative-tail p=0.00019996. Five strata (sizes 10, 15, 36, 687, 339) contributed 1,087 observations; 13 small-stratum observations were not permuted.
- Maximum leverage 0.10246; maximum Cook's distance 0.07097 (USDC_USDT). Leave-one-out fee coefficients after removing the five highest-Cook's-distance observations (USDC_USDT, SPX500_USD1, WLFI_USD1, EVAA_USDT and SOXL_USD1) remained negative (−0.6578 to −0.6992); an additional PGSTOCK_USDT check was −0.7356.
- A separately labelled typeLabel-fixed-effect sensitivity excluding only the singleton typeLabel=3 observation for estimability (n=1,099) gave coefficient −0.64355 and HC3 95% interval [−0.87449, −0.41261]. It is not the primary sample.

The preregistered advance conditions were met for descriptive calibration only. This does not establish a causal effect, historical point-in-time predictor, trading strategy, execution advantage or alpha. Fee tier may be assigned by product/category; historical fee schedules and actual order-flow response are unavailable.

## Independent reproduction

A materially separate standard-library CSV/gzip + NumPy implementation independently rebuilt the cohort, verified all 1,167 candle-member hashes, reconstructed 1,100 observations, computed the OLS coefficient and HC3 sandwich interval, and repeated the same seeded permutation. Primary and independent values matched to floating-point precision. See INDEPENDENT_REPRODUCTION.md and independent_reproduce.py.

## Source and universe status

source_acceptance = NOT_ESTABLISHED.  
historical_universe_acceptance = NOT_ESTABLISHED.  
validated/promotable trading alpha = NONE ESTABLISHED.

No live or paper trading, capital deployment, new data requests, workflow dispatch, future capture, schedule change, credential change or external automation modification occurred.

## Successor

Prepared MEDIUM task #121, scheduled for 2026-12-14T13:00:00Z through 2026-12-19T13:00:00Z, maximum four substantive cycles or five calendar days. It requires a fresh distinct offline MEXC hypothesis, a pre-outcome freeze, an empirical test, independent reproduction and evidence-board updates. It explicitly excludes fee-tier calibration and all prior tested mechanisms.


## Concurrent policy updates and final consistency review

During this session, concurrent commits added the mandatory hypothesis-alpha ranking policy, a research-efficiency scorecard, an offline research-state validator, and a precision-check requirement in the parent task. Those changes were preserved rather than reverted. The fee-tier preregistration had already been committed before those concurrent additions; it did not include a formal minimum-detectable-effect estimate. This is recorded as a process gap, not retroactively represented as a preregistered check. The successor task #121 now explicitly requires independent-unit, coverage, missingness, rank/leverage, dependence and attainable-uncertainty/MDE assessment before its freeze.

The committed primary and independent runners were copied from the exact current-main source and executed against the verified archive in the local analysis environment; both reproduced the published metrics. The offline research-state consistency logic was run over the exact fetched main-branch README, registry, leaderboards, scorecard, policy and task files; all counts, weighted score, latest-experiment IDs, successor pointers, source-status fields and required links passed. The repository's literal `python research/validate_research_state.py` command was not run because no local repository checkout was available and a read-only Git clone failed due unavailable network DNS. The validator itself was updated to the current experiment and issue #121; its exact script execution remains unverified.
