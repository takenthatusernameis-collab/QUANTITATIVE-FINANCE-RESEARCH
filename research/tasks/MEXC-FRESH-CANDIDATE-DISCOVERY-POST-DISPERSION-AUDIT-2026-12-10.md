# Successor task — bounded fresh candidate discovery after dispersion audit

**Task ID:** `MEXC-FRESH-CANDIDATE-DISCOVERY-POST-DISPERSION-AUDIT-2026-12-10`  
**Status:** READY — discovery only  
**Difficulty:** LOW  
**Maximum substantive cycles:** 2  
**Elapsed limit:** 2 calendar days from execution start  
**Mode:** offline research discovery; no outcome calculations

## Objective

Identify at most one next research candidate after the completed independent audit of the cross-sectional dispersion forecast. Compare no more than three materially distinct economic mechanisms, review repository history and relevant literature, and select one candidate only if its data and target are independently feasible from already-pinned offline inputs.

This is not permission to reopen or tune the dispersion hypothesis. Its disposition remains INCONCLUSIVE — NOT ADVANCED.

## Mandatory reconciliation

1. Read the current README, latest main commit, active issues, institutional long/short research policy, candidate registry/pipeline and all recent closures.
2. Explicitly exclude prior completed/rejected/inconclusive candidates: pair studies, cross-sectional reversal, 50-day momentum, MAX, OHLC range-variance, price-to-funding, salience, low-volatility, and cross-sectional return-dispersion forecast.
3. Review the dispersion independent audit and its corrected OOS R². Do not treat the corrected positive OOS R² as evidence to reopen the candidate: augmented QLIKE was worse and incremental OOS R² over baseline was negligible.
4. Use only already-pinned offline data. No MEXC or other-venue requests, future capture, new workflows or external automation.

## Data boundary

The current pinned 256-contract survivor cohort is historically exposed and not a complete historical MEXC universe. For any exploratory discovery using its candle panel, only indices 0–583 may be parsed or used. Indices 584–730 must not be accessed for outcomes, diagnostics or candidate selection. Do not read funding data as a predictive feature unless publication/availability timing is separately established; do not use funding as a target without resolving the prior collectCycle/event-schedule limitation.

A fixed-symbol study may be considered only if the exact MEXC instrument and observations are already present and the resulting claim is explicitly symbol-specific.

## Candidate comparison

Compare at most three mechanisms. Candidate families may include:
- downside-tail or crash-beta asymmetry distinct from simple volatility and reversal;
- idiosyncratic/residual risk after a transparent cohort factor model;
- cross-sectional trend persistence or beta-neutral relative strength only if it is not a cosmetic reparameterization of rejected momentum/reversal work.

These are examples, not mandatory candidates. Novelty and economic mechanism must be established against prior repository studies and literature before selection. Prefer institutional-style long/short architecture as a soft tie-breaker, not as a mandate.

For each candidate, state:
- mechanism and falsifiable directional prediction;
- exact feature and target timing;
- minimum data fields and observation requirements;
- whether the target is actually observable from pinned inputs;
- baseline and relevant confounders;
- likely overlap with previous experiments;
- principal failure modes and a kill criterion.

## Decision and handoff

Select one candidate only if the mechanism is materially distinct, source/target feasibility is credible, and a concise frozen task can be written without parameter fishing. Otherwise record that no candidate qualifies and identify the specific evidence needed for re-entry.

Do not calculate candidate performance outcomes, fit models, optimize parameters, inspect excluded final bars, or claim source/historical-universe acceptance. The task must remain discovery-only.

Deliver:
- comparative decision report;
- one frozen successor task file, if a candidate qualifies;
- issue handoff and README pointer;
- explicit status of source acceptance and historical-universe acceptance.

No new market-data requests, workflows, future capture, paper/mock trading, live orders, capital deployment, credentials or external automation/schedule changes.
