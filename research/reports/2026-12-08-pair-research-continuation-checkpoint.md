# Pair-research continuation checkpoint — 2026-12-08

**Task:** `MEXC-ALL-PAIRS-SYSTEMATIC-LONG-SHORT-OOS-2026-12-08` (issue #52)  
**Status:** PARTIAL EXPLORATORY SCREEN — NOT A COMPLETED OR ADMITTED EXPERIMENT  
**Audited main HEAD before this checkpoint:** `5ea1a2263b6390f4e42dddffac9042760abc25ce`

## Dependency reconciliation

Issue #51 (cross-sectional dispersion / forward market RV3) is closed and its evidence is committed. Its run 47952565786 completed successfully. The result is negative/inconclusive: holdout RMSE and MAE are fractionally worse than baseline, and the dispersion coefficient's block-bootstrap interval spans zero. Its source and historical-universe acceptance remain NOT_ESTABLISHED.

The separate offline MEXC artifact-repair task also completed successfully: run 47922699373. All 12 workflow steps succeeded, including the 17-test strategy suite and byte-for-byte regeneration. The five compact recovery evidence files and 256-contract panels/results are committed. No MEXC request was made by that repair run.

## Input verification and pair enumeration

The original recovery ZIP was downloaded through the GitHub Actions artifact connector and independently checked locally:
- Artifact ID: 16097339015
- ZIP SHA-256: `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`
- 2,376 ZIP members; 2,376 unique names; ZIP integrity passed.
- The five compact file hashes matched the fixed task values.
- The original fixed data-only selection rules were independently re-applied to the coverage file and all selected per-symbol candle/funding gzip members.
- Result: exactly 256 eligible current-catalogue survivor contracts, with 731 common daily bars from 2024-12-07 through 2026-12-07.
- Pair universe: 256×255/2 = 32,640 unordered pairs.

The cohort remains a current-catalogue survivor cohort, not an accepted point-in-time historical MEXC universe.

## Exploratory computation performed

A local, non-persisted exploratory screen enumerated all 32,640 pairs. It is not the deterministic implementation required by issue #52 and must not be treated as a final result.

### Relative-strength screen

The screen used 50-day close-to-close log momentum, five-interval rebalancing, equal-dollar long/short legs, and a one-open delay after the completed signal close. A coarse 13 bp per-side cost assumption was applied to both legs at each rebalance. It used the 60% development / 20% validation / 20% nominal holdout index boundaries, but **the holdout is no longer usable** (see below).

Top development-ranked pairs had positive validation additive returns in several cases, but no single-leg comparators, matched gross-exposure baseline, concentration correction, realistic funding treatment, or robust cost/exposure analysis was completed. Development performance is extreme for some pairs and creates a substantial data-mining concern. No pair qualifies for promotion.

### Cointegration screen

An Engle–Granger development-only screen was run over all 32,640 pairs, with Benjamini–Hochberg q=0.05 across the 32,640 p-values. It returned 1,460 discoveries. This is only a preliminary screen: pair dependence, common market factors, model specification, and residual diagnostics require further treatment.

The small validation diagnostic used a **development-fitted fixed hedge ratio and fixed residual mean/scale**, not the task's required rolling 120-day hedge-ratio re-estimation. It is therefore not a completed cointegration strategy test. No pair is promoted.

## Material integrity correction and holdout disposition

An initial exploratory coding pass mistakenly applied a signal formed at close t to the open-to-open return interval beginning at open t. That is look-ahead because the completed close signal is not available at open t. The defect was identified before any result was accepted. A corrected exploratory pass shifts execution to the next open.

However, the first pass had already computed and displayed nominal holdout outputs before the timing defect was recognized. Consequently, the nominal 20% final holdout has been exposed and **must be permanently excluded from confirmatory evaluation for this task**. Do not tune, select, or report a confirmatory result from that segment. The corrected pass did not inspect holdout values, but that does not restore the holdout's untouched status.

This is a research-process failure, not evidence that the underlying strategy is rejected. Any subsequent confirmation requires a genuinely new future observation block or a newly justified independent dataset; no new data capture is authorized by the current task.

## What remains incomplete

- Deterministic research source and focused tests.
- Exact full-pair coverage accounting and reason-level exclusions in committed machine-readable output.
- Proper standalone-leg and matched-exposure comparators.
- Rolling 120-day hedge-ratio and residual estimation, with stability/non-stationarity gates.
- Correct walk-forward validation and frozen candidate selection.
- Multiplicity treatment for the strategy-performance search, beyond the preliminary Engle–Granger p-value BH screen.
- Cost sensitivity at 0, 2.5, 5 and 10 bps per side, both legs, turnover, funding-observed/price-only separation, and residual exposure/concentration diagnostics.
- Byte-for-byte regeneration and final-HEAD CI.

## Safest next action

Keep issue #52 open. Do not use the exposed nominal holdout. The next agent should either:
1. complete a deterministic **development/validation-only** exploratory assessment and close the current task as INCONCLUSIVE for lack of an untouched holdout; or
2. prepare a new, separately identified follow-up experiment that waits for genuinely new future observations before confirmatory evaluation.

Do not start any new MEXC acquisition, paper/mock trading, live trading, or external ChatGPT/app schedule modification. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.
