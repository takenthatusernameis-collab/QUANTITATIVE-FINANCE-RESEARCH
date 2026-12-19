# Sortino result-lineage audit and canonical-summary reconciliation

**Canonical issue:** [#147](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/147)  
**Repository:** `takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH`  
**Task type:** empirical-output lineage and reproducibility audit; no new hypothesis or trading strategy.

## Triggering discrepancy

Current main contains conflicting descriptions of `20261218-sortino-spread-matrix`:

- Current `RESULTS.md` and `RESULTS.json` report best evidence-eligible lookback 2 / holding 267, geometric Sortino 3.404996, 1,800 realized position-days, zero exposure-guard forced exits.
- The older registry and handoff summaries report lookback 201 / holding 328, Sortino 4.11018, seven invested days and six forced flattenings.
- The result remains `TEST_COMPLETED_INCONCLUSIVE`; no alpha promotion is allowed.

Do not infer which version is authoritative from recency or headline performance. Trace the exact generation lineage and independently reproduce the current committed outputs.

## Required execution

1. Reconcile current main and inspect the experiment's `PREREGISTRATION.md`, `RESULTS.md`, `RESULTS.json`, `GRID_RESULTS.csv.gz`, selected equity curve and rebalance ledger, `INDEPENDENT_REPRODUCTION.json`, `FINAL_QA.json`, `TASK_CLOSURE.md`, permanent OOS ledger and related commits/workflow runs.
2. Record SHA-256, byte counts and Git blob identities for every relevant output. Verify the selected configuration and diagnostics agree across all machine/human outputs.
3. Reconstruct the run lineage. Identify whether the 2/267 version supersedes the earlier 201/328 exposure-guard result, reflects a separate run, or represents an accidental overwrite. Classify each artifact version as authoritative, superseded or unresolved.
4. Use only the exact pinned offline MEXC archive and existing approved GitHub Actions checkout path. No new MEXC requests. Independently rerun or verify the exact primary and independent engines, preserving the preregistered implementation contract.
5. Add deterministic regression assertions tying the selected configuration, geometric Sortino, realized position-days, guard exits, coverage and terminal equity to the selected output set. Do not delete historical outputs.
6. If the current result is authoritative, correct only demonstrably stale summaries in the registry, scorecard, alpha board and README. If lineage cannot be proven, retain an explicit conflict and keep the result INCONCLUSIVE.
7. Run the existing push-triggered QFR workflow and exact `python research/validate_research_state.py`. Inspect the genuine run, all relevant job steps, final main commit, output hashes and exact validator output.
8. Update the session report and canonical README; preserve source and historical-universe acceptance as NOT_ESTABLISHED and strategy-alpha status unchanged.

## Acceptance

- Exact output hashes and configuration identities are recorded.
- Primary and independent results match at documented precision.
- The authoritative/superseded/unresolved status of every conflicting output is explicit.
- No result is selected merely because it is more favorable.
- Existing research-state validator passes in a genuine Actions checkout.
- Full QFR run succeeds and the final main commit is read back.

## Boundaries

No new MEXC requests or external data; no workflow schedule, dispatch interface, permission or wake-up automation changes; no human-operated steps; no trading, paper/mock/live simulation or capital deployment. Do not change the experiment disposition, erase superseded evidence or claim alpha. If the approved Actions route fails, record exact evidence and leave the task open.

**Timebox:** medium, maximum four substantive cycles or three calendar days.
