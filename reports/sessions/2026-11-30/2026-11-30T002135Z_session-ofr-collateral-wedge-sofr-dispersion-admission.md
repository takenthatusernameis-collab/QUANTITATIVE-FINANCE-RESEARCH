# Session report — OFR collateral-rate wedge / SOFR tail-dispersion admission

- **Session ID:** session-ofr-collateral-wedge-sofr-dispersion-admission
- **Timestamp:** 2026-11-30T00:21:35Z
- **Starting main commit:** 5fff57d25285b2caab402b7bfd255a8d6c1a6a82
- **Objective:** Reconcile the accepted OFR/NY Fed source preflight, freeze the forecasting specification and timebox, then admit one real-data backtest through the repository's atomic research gate.

## RESEARCH SCREEN

The registry had no active admitted hypothesis. Earlier research candidates were closed, rejected or parked. The OFR collateral-rate wedge was the latest materially distinct candidate and had passed source acceptance before model admission.

The focused literature screen identified adjacent research on collateral-dependent tri-party repo pricing, dealer balance-sheet intermediation spreads and contemporaneous money-market dispersion. The distinct proposed test is the lagged preliminary agency/GSE-minus-Treasury tri-party rate wedge as an incremental predictor of future SOFR percentile-tail dispersion. No claim is made that the entire literature has been exhausted.

## SOURCE ACCEPTANCE VERIFIED

- Source-preflight run [46327506183](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46327506183) completed successfully.
- Both official OFR preliminary series and the NY Fed SOFR percentile series were retrieved with HTTP 200.
- 2,155 paired OFR dates, 2,161 SOFR dates, 0 OFR null rows, 2 SOFR percentile-missing rows and 2,139 complete five-day forward target windows were recorded.
- All 14 source-acceptance checks passed.
- The exact preflight manifest Git blob SHA and seven source/metadata/disclosure SHA-256 values are pinned in the preregistration and implementation.
- No raw source data was persisted by the preflight; the admitted research workflow will persist the derived source panel, eligible forecast rows and exclusion log after re-fetching and verifying the exact pinned bytes.

## IMPLEMENTATION IN THIS SESSION

- Admitted hypothesis QFR-2026-11-30-OFR-COLLATERAL-WEDGE-SOFR-DISPERSION-01.
- Froze a MEDIUM difficulty timebox: four substantive cycles; implementation deadline 2026-12-02T00:21:35Z; final conclusion deadline 2026-12-05T00:21:35Z.
- Froze the two-business-day OFR publication lag, SOFR lag-1/5/22 baseline, five-future-effective-date target, purged 60/20/20 chronological splits, training-only OLS standardization, 2,000-replication/20-observation block bootstrap and all support thresholds.
- Added deterministic tests for date alignment, missing-data exclusion, chronological purges, train-only standardization, bootstrap determinism, acceptance gates and Git blob hashing.
- Added a push-triggered research workflow with the exact [QFR-ADMIT] research: gate, exact-source-SHA checkout, read-only data job, pinned NumPy dependency, non-cancelling concurrency and separate fast-forward-checked evidence persistence.
- Updated the registry with the admitted workstream and appended this report in the same complete commit.
- The initial commit subject is deliberately marked so the backtest starts only after preregistration, code, tests, workflow and registry are committed together.

## SCIENTIFIC BOUNDARIES

The source is a current preliminary-series snapshot, not a complete archive of historical first-publication vintages. Any result remains PROVISIONAL. OFR tri-party collateral classes can differ from actual allocated securities; OFR volume-weighted means and NY Fed volume-weighted medians cover different transaction populations. The hypothesis is predictive only and cannot establish causality or a trading edge.

## DAILY KPI

- **2026-11-30 UTC:** not yet met at admission. The source preflight is not a backtest. It counts only if the new workflow completes a valid real-data backtest and persists its disposition.

## VERIFIED / UNVERIFIED

- **VERIFIED:** accepted source-preflight manifest, source hashes, current main tree, no queued/in-progress Actions runs before admission, open/draft control PR #15, and deterministic core-logic checks for lag alignment, purge boundaries, OLS scaling and bootstrap reproducibility.
- **UNVERIFIED:** GitHub-hosted deterministic suite, live source hash equality at backtest time, empirical model metrics, final disposition and evidence-persistence commit. These are delegated to the admitted workflow and must be checked before reporting completion.

## NEXT

1. Verify the atomic admission commit and both admission-guard/backtest workflow runs.
2. Inspect the exact runner output, source hashes, derived panel, forecast rows, exclusions, metrics and bootstrap interval.
3. Update the registry and append a completion report with the actual disposition; do not tune the frozen specification.
4. If source hashes differ, preserve the mismatch and close INCONCLUSIVE/INFEASIBLE rather than backtesting a changed sample.
