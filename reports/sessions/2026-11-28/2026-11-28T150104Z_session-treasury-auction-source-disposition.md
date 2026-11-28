# Treasury auction-demand source-design disposition

**Session timestamp (UTC):** 2026-11-28T15:01:04Z  
**Workstream:** `QFR-2026-11-28-TREASURY-AUCTION-DEMAND-YIELD-VOL-01`  
**Objective:** Verify the post-repair source preflight, inspect exact runner diagnostics, preserve the result and make a source-specific disposition without changing the frozen model or interpreting missing data as a performance result.

## Verified starting state

- Starting `main` head: `ac1412e83e7fb999916d135614d168dc8cb247ad`.
- The current hypothesis was frozen at `2026-11-28T13:11:46Z`, difficulty MEDIUM, four substantive cycles, implementation deadline `2026-11-30T13:11:46Z`, final conclusion deadline `2026-12-03T13:11:46Z`.
- The earlier source-preflight run [46151323607](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46151323607) completed but was not accepted: all seven FRED requests timed out at 30 seconds, while the legacy auction endpoint's latest accepted date was 2026-10-08.
- The bounded FRED timeout/parser repair was merged in [PR #16](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/pull/16), commit `112465d558f0f7202ff1241cba743022b6315048`.

## Post-repair source-preflight result

The exact repaired-code run [46155952373](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46155952373) checked out `112465d558f0f7202ff1241cba743022b6315048` and completed successfully. Its deterministic preflight suite passed all 14 tests. The successful workflow execution must not be confused with source acceptance: the result was `execution_status=COMPLETED`, `source_acceptance=NOT_ACCEPTED`.

### Legacy Treasury auction data

| Check | Observed result |
|---|---:|
| Raw rows | 7,905 |
| Pagination | Complete: 8 pages (7 × 1,000 + 905) |
| Nominal note/bond candidates | 1,636 |
| Unique accepted events | 1,635 |
| Positive bid-to-cover fraction | 99.9389% |
| Conflicting duplicate keys | 0 |
| Unclassified nominal rows | 0 |
| Latest accepted auction date | 2026-10-08 |
| Freshness at 2026-11-28 retrieval | 51 days — failed 45-day gate |

### FRED daily yield data

All seven frozen series—DGS2, DGS3, DGS5, DGS7, DGS10, DGS20 and DGS30—timed out at the repaired 60-second bound. No yield series was retrieved, so there were zero matched events and no eligible maturity buckets.

The independent runner probe [46153712371](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46153712371) also tested the exact DGS2 CSV route over HTTP/1.1 and timed out after 60,002 ms with zero bytes received. This materially confirms that repeating the same FRED request is not a useful next action.

## Alternative official Treasury routes — promising, not accepted

The same runner probe established:

- Treasury's daily par-yield curve XML endpoint returned HTTP 200 for 2026, with 227 XML entries and fields including `BC_2YEAR`, `BC_3YEAR`, `BC_5YEAR`, `BC_7YEAR`, `BC_10YEAR`, `BC_20YEAR` and `BC_30YEAR`.
- Treasury's updated Securities Auctions v2 API returned HTTP 200 for a 20-record recent sample. The newest displayed auction date was 2026-11-25; sampled records exposed competitive auction close date, security type, description, original maturity, bid-to-cover, CUSIP and TIPS/FRN flags.

These results justify considering a **new source design**, not silently replacing the frozen FRED source. They do not prove full historical XML coverage, complete updated-auction pagination, consistency with the legacy endpoint over the overlap period, or any of the preregistered source-acceptance thresholds.

## Durable evidence and final disposition

- Full source-preflight artifact: [run artifact 15267777775](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46155952373).
- Artifact SHA-256: `e9600ef80afef40aee1a06bac98c16facd1f3d66a01c70a94588be5d0e6978be`.
- Durable summary manifest: [preflight-summary.json](../reports/generated/treasury-auction-demand-yield-vol/46155952373/preflight-summary.json).
- The workflow's evidence-persistence job did not commit the generated manifest because `main` advanced while the run was active. The original artifact was downloaded and its key fields/hash were preserved in the committed summary; no source data was committed.

**Final disposition for this frozen source design: INCONCLUSIVE/INFEASIBLE.** The source gates failed before model implementation. No model was implemented, no empirical backtest was run, and no performance conclusion is available. This is not a performance NO-GO.

A follow-up using Treasury's XML yield curve and updated auctions v2 would materially change the preregistered sources. It must receive a new hypothesis/experiment ID, a fresh difficulty-adjusted timebox, full historical coverage and pagination checks, and overlap reconciliation before any model implementation. Do not repeat the unchanged FRED route.

## Daily KPI and session accounting

- **Daily real-data backtest KPI for 2026-11-28:** MISSED. Source preflight, runner connectivity diagnostics, deterministic tests and documentation are not a backtest.
- **Research:** completed a source-feasibility disposition and identified two promising official Treasury alternatives; no empirical model result.
- **Operations:** verified the repaired preflight, inspected runner logs, recovered the artifact and preserved its metadata summary, updated the preregistration and registry.
- **Live trading/capital deployment:** none.
- **Next:** if the auction-demand question remains valuable, admit a new Treasury-source design under a new ID/timebox and preflight all required years plus complete recent auction pagination and legacy overlap. Otherwise select a genuinely different hypothesis. Do not keep the closed source design open.
