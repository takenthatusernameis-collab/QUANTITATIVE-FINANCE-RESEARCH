# Treasury auction-demand source-preflight recovery

**Session timestamp (UTC):** 2026-11-28T14:31:52Z  
**Workstream:** `QFR-2026-11-28-TREASURY-AUCTION-DEMAND-YIELD-VOL-01`  
**Session objective:** Reconcile the current source-preflight failure, repair the demonstrated FRED transport bottleneck without changing the frozen research specification, and preserve a verifiable handoff.

## Verified starting state

- Starting `main` head: `ce7a6686f0f66d2f8c60e8c11a4a9dc3d9e8b5a2`.
- The active hypothesis is preregistered as MEDIUM difficulty, with four substantive cycles, implementation deadline `2026-11-30T13:11:46Z`, and final conclusion deadline `2026-12-03T13:11:46Z`. The timebox was not reset or extended.
- The first corrected source-preflight execution, GitHub Actions run [46151323607](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46151323607), completed successfully as an execution but returned `source_acceptance=NOT_ACCEPTED`.
- Its committed manifest is [preflight.json](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/blob/main/reports/generated/treasury-auction-demand-yield-vol/46151323607/preflight.json).

### What the manifest actually established

| Check | Observed result |
|---|---:|
| Legacy Treasury auction rows | 7,905 |
| Pagination | Complete: 8 pages (7 × 1,000 + 905) |
| Nominal note/bond candidates | 1,636 |
| Positive bid-to-cover values | 1,635 (99.9389%) |
| Accepted unique events | 1,635 |
| Conflicting duplicate keys | 0 |
| Unclassified nominal-security rows | 0 |
| Latest accepted legacy auction date | 2026-10-08 |
| FRED series | All seven requests timed out at 30 seconds |
| Matched events | 0, because no FRED series was retrieved |
| Source acceptance | NOT_ACCEPTED |

At retrieval on 2026-11-28, the latest legacy auction event was 51 calendar days old, exceeding the frozen 45-day freshness gate. The FRED timeout also prevented maturity matching and the seven-day yield-freshness check. These are source-feasibility failures, not evidence for or against the economic hypothesis.

The earlier run [46150281095](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46150281095) had an execution error caused by insufficient security-classification fields. That was corrected before run 46151323607; the latter is the accepted execution record for the current preflight attempt.

## Work completed in this session

### FRED transport repair

The source preflight used a 30-second timeout for every FRED CSV download. The exact public DGS2 CSV route was separately added to the GitHub-hosted runner probe using HTTP/1.1 and a 60-second bound. Aligning the FRED fetcher with that tested route is a bounded transport repair; it does not change the provider, data definition, sample window, features, target, acceptance gates or hypothesis.

Changes merged to `main`:

- Added an explicit timeout parameter to the shared HTTP helper. Its default remains 30 seconds, so Treasury auction requests are unchanged.
- Set FRED series requests to a bounded 60-second timeout.
- Made FRED parsing fail closed unless the CSV header identifies the exact requested series. A valid HTTP response containing the wrong series can no longer be silently accepted.
- Added deterministic tests for timeout propagation, blank-cell handling, parsed values, response hashing and mismatched-series rejection.

**Pull request:** [#16](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/pull/16)  
**Merged commit:** [112465d558f0f7202ff1241cba743022b6315048](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/112465d558f0f7202ff1241cba743022b6315048)

The PR's final admission-guard workflow run [46155889902](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46155889902) passed. Its job log confirms the structural guard passed and all 19 deterministic tests passed, including the three new FRED tests. The workflow checked out the exact PR merge commit.

### Treasury API transition evidence

The official Treasury transition notice states that the updated auctions APIs initially contain data beginning 2026-10-01, with historical backfill to follow, while the legacy APIs remain available until spring 2027:

- [Treasury Auctions Data Updates and Enhancements](https://fiscaldata.treasury.gov/featured-content/treasury-auctions-data-updates-enhancements/)
- [Updated Treasury Securities Auctions dataset](https://fiscaldata.treasury.gov/datasets/treasury-securities-auctions-data/treasury-securities-auctions-data-updated/)

The updated dataset page reported a last update of 2026-11-25 and expected new data on 2026-11-30 when inspected. This supports investigating the updated API as a possible recent-tail supplement; it does **not** by itself establish the required field semantics, complete recent auction results or acceptance under the frozen preregistration.

The existing runner-network probe has been amended to inspect this updated endpoint, including nominal Note/Bond filtering and a larger recent-record sample. The latest owner-authored control comment received the bridge's `rocket` idempotency reaction, proving that the bridge accepted the dispatch. The target run's actual output and conclusion were not independently retrievable through the available GitHub run-inspection action during this session, so that probe remains **UNVERIFIED**. No result is inferred from the reaction.

## Research disposition

- **Source preflight:** completed execution; source acceptance remains NOT_ACCEPTED on the last verified manifest.
- **Model implementation:** not started; the preregistration explicitly gates implementation on source acceptance.
- **Empirical backtest:** not run.
- **Daily real-data backtest KPI for 2026-11-28:** MISSED. A source-preflight run, deterministic tests and a green CI result do not count as a backtest.
- **Hypothesis performance:** no conclusion; neither REJECTED nor supported.
- **Live trading/capital deployment:** none.

## Next actions

1. Inspect the source-preflight workflow run triggered by merge commit `112465d558f0f7202ff1241cba743022b6315048`. Verify its exact source SHA and inspect the persisted manifest.
2. Determine whether the seven FRED requests now complete within 60 seconds and whether the returned observations meet the frozen coverage and freshness gates. If they still time out, do not repeat the same route without a materially changed transport or invocation.
3. Inspect the already-dispatched updated-Treasury-API probe. Confirm actual response status, field names, settled auction records, original-tenor mapping, TIPS/FRN flags, pagination and latest usable auction date. Do not infer these from the official dataset page or a generic connectivity check.
4. Do not silently merge the updated endpoint into the frozen sample. If using it would materially change the preregistered source definition, preserve the current hypothesis and timebox, close it as INCONCLUSIVE/INFEASIBLE if its gates cannot be met, and admit any materially revised source design under a new hypothesis ID and timebox.
5. Do not implement the forecasting model or inspect empirical outcomes until the source is accepted. If source/implementation gates remain unresolved at the hard deadline, close INCONCLUSIVE/INFEASIBLE rather than a performance NO-GO.

## Session accounting

- **Research:** source-coverage reconciliation and official source-transition review; no valid backtest.
- **Operations:** one bounded FRED transport/parser repair, three new deterministic tests, PR review/merge, and CI verification.
- **Verified outputs:** manifest from run 46151323607; merged commit 112465d558f0f7202ff1241cba743022b6315048; successful deterministic run 46155889902.
- **Unverified:** post-repair networked source-preflight outcome; target output of the latest updated-Treasury runner probe.
- **Next measurable deliverable:** a post-repair source manifest that either passes all frozen acceptance checks or records the exact remaining failure without changing the hypothesis.
