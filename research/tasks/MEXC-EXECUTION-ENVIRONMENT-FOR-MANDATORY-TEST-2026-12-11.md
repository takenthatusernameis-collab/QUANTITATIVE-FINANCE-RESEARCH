# Successor handoff — provision a data-capable execution environment and finish mandatory MEXC test

**Task ID:** MEXC-EXECUTION-ENVIRONMENT-FOR-MANDATORY-TEST-2026-12-11  
**Status:** BLOCKED — prerequisite for issue #84  
**Difficulty:** LOW to MEDIUM  
**Timebox:** two substantive cycles or two calendar days from execution start  
**Mode:** environment provisioning and offline repository execution only

## Context

Issue #84 remains the authoritative HIGH-priority research assignment. Its mandatory new, falsifiable MEXC hypothesis test was not executed in the previous session because the available environment had no repository checkout or pinned panel files. The GitHub connector can retrieve text and metadata but the current runtime cannot safely materialize the 16 MB compressed candle panel for local computation. Do not mark issue #84 complete on the basis of this handoff.

Verified facts:
- Current broad panel manifest: `data/mexc/research_universes/20261208-active-cross-margin-all-categories/manifest.json`.
- Active cross-margin perpetual cohort: 1,167 contracts; categories: 776 crypto, 162 equity, 22 commodity, 6 FX, 201 unclassified.
- Candle panel SHA-256: `5c468688311fa8866500e21ca235f864fa5aa9fcebbea919837668470e3e45e3`.
- Funding panel SHA-256: `2ffe2439c6e614196f33132f1f7760ea85148b2535827c66dab4ab6971a430d5`.
- Source and historical-universe acceptance remain NOT_ESTABLISHED.
- Turnover-surprise → forward-RV is already a forecast-only ADVANCE and is excluded from cosmetic re-testing.
- Protected 256-panel indices 584–730 must not be accessed.

## Required work

1. Reconcile current `main`, issue #84, the task specification, experiment registry, alpha policy and all newer experiments. Do not assume the previous handoff is still current.
2. Establish a genuine local repository checkout and access to the exact committed broad-panel files through an authorized GitHub-native/Work execution route. Verify both SHA-256 hashes against the manifest before parsing. Do not use a substitute dataset, external download, alternate venue or manually transcribed Base64.
3. If this environment cannot provide the exact bytes, document the exact blocker and stop; do not claim an empirical test or invent results.
4. Once the files are available, resume issue #84 itself. Select one materially distinct mechanism not among its frozen exclusions; compare at most two candidates; check literature; freeze the mechanism, direction, sample, information cut-off, baseline, metric, exclusions and uncertainty method before outcome calculation.
5. Execute at least one new historical hypothesis test against a credible baseline, including category-level readiness and coverage. Respect the all-category scope and protected 256-panel exclusion.
6. Independently reproduce the primary result. Forecast-only findings belong solely on the predictive-mechanism leaderboard, never on realized strategy-alpha.
7. Update both alpha leaderboards, the next-hypothesis priority ranking, experiment registry, README and timestamped session report. Keep every rejected/inconclusive result visible. State explicitly if no validated/promotable trading alpha exists.
8. Close issue #84 only after the actual test, independent reproduction and required repository updates are committed. If blocked, leave it open and report exactly what remains missing.

## Boundaries

No new MEXC/other-venue market-data requests, workflows or dispatches, future capture, paper/mock trading, live trading, capital deployment, credentials, schedule/cron changes or external automation changes. Do not access 256-panel indices 584–730. Do not reopen frozen hypotheses or tune on their OOS results. Do not let archival issue #85 replace the mandatory research test.

**Important:** This is a prerequisite handoff, not a substitute for issue #84 and not a research result.
