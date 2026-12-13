# Session report — 2026-12-13T20:50Z — index-origin breadth RV30

## Assignment and reconciliation

Executed the current canonical successor, issue #123, rather than the older issue #112. Reconciled README, current open issues, registry, candidate-priority policy, scorecard, pinned artifact and protected-period restrictions. No concurrent active research issue superseded #123.

## Prompt refinement / execution plan

The request was operationalized into: (1) reconcile current canonical task, (2) screen no more than three mechanisms, (3) quantify design feasibility before outcomes, (4) commit a pre-outcome freeze, (5) execute one distinct offline empirical test, (6) independently reproduce, (7) update all research-state pointers, (8) prepare one successor. Terminal waiting exceeded six minutes in repeated 20-second increments.

## Candidate screen

1. **Selected:** distinct `indexOrigin` reference-venue count → trailing RV30, conditional on raw typeLabel and quoteCoin. Economic channel: diversified reference-price sources may provide more robust external anchors and arbitrage alignment. Current snapshot only.
2. **Not selected:** `conceptPlate` theme count → RV30; taxonomy breadth is not a sufficiently direct economic mechanism and overlaps prior metadata/category calibration.
3. **Excluded before outcomes:** risk-limit mode/tier structure → RV30; overlaps prohibited margin/leverage calibration.

Design-only diagnostics: 1,167 active cross-margin cohort members; all have non-missing indexOrigin. Exact 31-bar window coverage is 1,100. Five estimable typeLabel×quoteCoin strata with n≥5 and within-stratum feature variation retain 1,087 for the conditional estimate; 13 remain accounted for but cannot identify the frozen within-stratum slope. Design rank 6; max leverage 0.10084. Approximate MDE partial r≈0.190 under design effect 5 (n_eff≈217); this is a planning approximation.

## Pre-outcome freeze

Committed before calculating RV outcomes:
- `research/experiments/20261213-index-origin-breadth-rv30/PREREGISTRATION.md`
- Freeze commit: `6611df4329f8e7c19b19041760f7d27827c1d39b`

## Data and empirical test

Pinned run 48133793141 / artifact 16212166674. Artifact SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC PASS; coverage hash `83002bda103a3c796006f5b8e149fb7ac8baadb30e11efee5e3ba23fb45a8193`; all 1,167 cohort candle-member hashes verified. Exact cohort predicate reconstructed; all categories, quote/settlement denominations and ragged history retained. No protected separate 256-panel indices 584–730 were accessed.

Frozen outcome: log(mean squared 30 close-to-close log returns) over 2026-11-07 through 2026-12-07. Predictor: number of distinct current catalogue indexOrigin values. Baseline: intercept + raw typeLabel + quoteCoin fixed effects. Augmented: baseline + indexOrigin count.

Result on n=1,087: coefficient +0.1759485871; HC3 SE 0.0302761230; 95% CI [+0.116608,+0.235289]; p=6.19e-9; adjusted R² 0.234945→0.262334. Within-stratum residualized-feature permutation (5,000 draws, fixed seed) two-sided p=0.000200; negative-tail p=1.0. The sign and interval oppose the preregistered negative prediction: **TEST_COMPLETED_REJECT**.

## Independent reproduction

A materially separate pandas/statsmodels implementation reproduced n, coefficient, HC3 interval, p-value, adjusted R², permutation and leverage. Coefficient difference was approximately 1e-14. See `INDEPENDENT_REPRODUCTION.md`.

## Governance and successor

- Registry now 37 entries: 36 completed (6 ADVANCE, 15 INCONCLUSIVE, 15 REJECT) and 1 infeasible.
- Human/machine alpha and predictive boards updated; realized strategy alpha remains NONE_VALIDATED.
- README and scorecard updated.
- Offline research-state consistency logic was replicated against freshly fetched repository files: 12 checks passed (registry counts, dispositions, weighted score, latest pointers, issue/task pointers, predictive membership, alpha status and source-status guards). **The Python validator itself was not executed in a local checkout** because direct GitHub network access from the terminal was unavailable; the equivalent checks were run against current connector-fetched file contents.
- Successor task committed at `research/tasks/MEXC-NEXT-HYPOTHESIS-AFTER-INDEX-ORIGIN-BREADTH-REJECTION-2026-12-13.md`; issue #124 created and verified open.
- Parent issue #123 closed as completed after the empirical test and independent reproduction.

## Limitations and boundaries

Current `indexOrigin` metadata is a 2026-12-08 snapshot; historical source composition is unknown. The positive association may reflect omitted product characteristics, common market shocks, category/settlement differences or current-survivor selection. HC3 and within-stratum permutation do not fully remove cross-sectional dependence. This is not a forecast, causal claim, liquidity/depth measure or trading alpha. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.

No new MEXC requests, workflow dispatches, future capture, trading, capital, credentials, protected 256-panel access, cron/schedule or external automation changes were made.
