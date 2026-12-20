# QFR Sortino spread matrix — chronological walk-forward validation

**Successor issue:** [#146](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/146)  
**Baseline commit:** `0abf3b90030c52d84cbb7df460dd6b28bde6c5bb` (December 20 canonical state)  
**Pinned input:** MEXC artifact 16212166674, run 48133793141; SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.

## Objective

Run a genuinely chronological out-of-sample (OOS) validation of the complete 366 × 366 (133,956-row) MEXC Sortino spread matrix. Do not relabel the existing full-sample ranking or the existing single-holdout top-100 screen as a multi-fold walk-forward result.

## Verified baseline and immutable mechanics

The December 20 primary/independent replay confirmed the canonical in-sample winner at lookback 2 / holding 267, geometric Sortino 3.4049960971124182, CAGR 0.5988510768270479, cumulative return 9.117672458944579, 1,800 measured position-days, seven scheduled blocks, zero exposure-guard exits, and maximum observed gross/current-NAV exposure 1.2399579584407139. The 133,956-configuration same-sample result remains `TEST_COMPLETED_INCONCLUSIVE`, not trading alpha.

Pinned archive SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.

Preserve the exact strategy rules:
- One raw-long-direction-Sortino maximum long and one raw-long-direction-Sortino minimum short, excluding the long from short selection.
- One distinct contract per side.
- Initial total gross exposure 1.0× starting NAV, allocated by inverse realized volatility with asymmetric weights summing to 1.0×.
- Signals use completed UTC daily closes; entries occur at the next UTC daily open.
- Fixed quantities and fixed pair through each scheduled holding period; no intraperiod rebalance, resize, forced exposure cap, or early exit.
- Natural gross/net/current-NAV exposure drift is retained. Non-positive NAV is `NAV_EXHAUSTED`; missing held prices censor the path without forward-fill.

## Required validation design

1. Freeze the complete chronological protocol, fold boundaries, objective, tie-break, training eligibility, cost assumptions, inference and embargo before examining any OOS outcomes.
2. Respect the maximum 366-day lookback and 366-day holding period in warm-up, fold boundaries and purge/embargo logic.
3. Use expanding or rolling training windows and multiple sequential, non-overlapping test windows. At each fold, all signals, volatility estimates, normalization, selection and thresholds must use only data available by the decision timestamp.
4. Purge training observations/positions whose holding intervals overlap the test boundary. Document the effective independent dates and symbols per fold.
5. **Primary validation:** compute all 133,956 configurations using training data only; select the training winner using a frozen objective/tie-break; evaluate only that frozen configuration on the next untouched test window. Concatenate only the selected test-window returns for the primary walk-forward estimate.
6. **Descriptive OOS matrix:** also compute every configuration's returns on each untouched test window and publish an aggregated OOS leaderboard. Explicitly label the highest OOS score among 133,956 configurations as multiple-tested/descriptive, not an unbiased selected-strategy estimate.
7. Preserve the existing raw Sortino selection and geometric annualized Sortino portfolio ranking. Do not change strategy mechanics to improve OOS results.
8. Apply preregistered MEXC trading frictions only where point-in-time source inputs support them: fees, spread/slippage sensitivity, and funding only if publication availability and settlement cash-flow timing can be established. Otherwise separate gross results from cost sensitivity and make no net-tradability claim.
9. Keep source acceptance and historical-universe acceptance as `NOT_ESTABLISHED`. Do not issue new MEXC requests; use and rehash the pinned archive.
10. Report per-fold training-selected parameters and OOS metrics; aggregate OOS CAGR, annualized volatility, CAGR/volatility, geometric Sortino, max drawdown, exposure drift, observation count, coverage and uncertainty intervals. Publish the full OOS matrix, top 10 by geometric Sortino and CAGR/volatility, and the primary train-selected walk-forward result.
11. Add deterministic tests for temporal leakage, fold boundaries, purge/embargo, no look-ahead in signal/entry, scheduled expiry, incomplete final blocks, and metric aggregation. Independently reconstruct material OOS outputs from the pinned raw archive.
12. Keep prior in-sample outputs and the existing single-holdout OOS screen immutable or clearly versioned. Do not overwrite historical evidence.

## Red-team and failure analysis

Before execution, test the design against: overlapping holding periods; end-of-sample censoring; symbol-level history gaps; contract delisting survivorship; fold-specific universe drift; ties and undefined Sortino; NAV exhaustion; denominator/annualization mistakes; repeated selection across folds; OOS leakage through eligibility floors or cost tuning; and multiple-testing from the descriptive full-grid ranking. Report any unresolved source/identification limitation rather than hiding it.

## Acceptance gates

- Exactly 133,956 parameter rows per eligible training/test evaluation, with explicit row-level status and coverage.
- No training/test overlap or future-data leakage; fold-boundary audit passes.
- Deterministic regression tests pass.
- Independent reproduction agrees within a declared numeric tolerance.
- Primary train-selected walk-forward estimate and descriptive OOS ranking are separate.
- Costs, funding, universe, source, survivorship and multiple-testing limitations remain visible.
- Genuine authorized GitHub Actions run succeeds and final artifacts/commit are verified from `main`.

## Execution constraints

Use an already-authorized autonomous execution route only. Do not modify scheduled automation, workflow configuration, permissions or external automation; do not use `workflow_dispatch` unless separately authorized. Do not request human-operated steps. If the approved runtime cannot execute the computation, record `BLOCKED_AUTONOMOUS` with exact diagnostics rather than claiming completion.

## Required handoff

Update this issue and the README only after the task is genuinely complete. Preserve all prior evidence, publish a timestamped session report, and prepare one bounded successor assignment. A negative or inconclusive OOS result is a valid outcome; do not promote the strategy without a separate net-of-cost point-in-time test.
