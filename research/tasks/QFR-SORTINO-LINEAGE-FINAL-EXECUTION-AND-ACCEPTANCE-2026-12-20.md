# Sortino lineage audit — final independent execution and canonical acceptance

**Parent:** issue #147

## Established evidence
The current preregistration explicitly states that earlier exposure-triggered forced-exit runs did not match the intended lifecycle and are superseded. Current RESULTS.md, RESULTS.json, FINAL_QA.json, TASK_CLOSURE.md and INDEPENDENT_REPRODUCTION.json consistently identify lookback 2 / holding 267; geometric Sortino 3.4049960971124182; CAGR 0.5988510768270479; cumulative return 9.117672458944579; 1,800 measured daily observations and position-days; seven scheduled/valid blocks; zero exposure-guard forced exits; maximum gross exposure/current NAV 1.2399579584407139.

The old 201/328, 4.11018, seven-invested-day, six-forced-flattening summary describes the superseded exposure-guard implementation and must not be presented as the current result.

## Work already performed
Stale summaries were corrected in research/experiments/REGISTRY.md, research/leaderboards/alpha-leaderboard.md and README.md. Commits: registry 1c97a8c375e98998eb3fe6198a2a10a74d09319c; alpha board f241d0604a7eb62638d507403c206113b57df48c; README b86fe24018416c3c0cd5753f7df71081e4b3f1b9.

The exact primary/independent replay and a genuine full QFR Actions run after reconciliation remain outstanding.

## Required next execution
1. Obtain a genuine approved GitHub Actions checkout on current main using the existing push-triggered workflow only. Do not dispatch a workflow or alter configuration.
2. Run the exact primary engine and materially separate independent reproduction against only pinned artifact 16212166674, archive SHA-256 eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de.
3. Verify the full 133,956-row grid, selected 2/267 row, seven-block ledger, 1,800 daily observations, equity curve, position diagnostics and output SHA-256 inventory.
4. Add deterministic cross-artifact assertions for configuration, Sortino, CAGR, cumulative return, position-days, block count, forced exits, max gross/current-NAV exposure and curve terminal equity. Keep historical superseded outputs immutable.
5. Verify registry, alpha board, README and machine results agree. Preserve TEST_COMPLETED_INCONCLUSIVE, source acceptance NOT_ESTABLISHED, historical-universe acceptance NOT_ESTABLISHED and no-alpha status.
6. Run exact command: python research/validate_research_state.py. Capture literal output and exit status.
7. Read back the genuine Actions run, relevant jobs/steps, artifact IDs/hashes and final main commit. Update session report and README with evidence.
8. Only then close parent issue #147 and this issue. If the authorized route cannot execute, leave both open and record exact diagnostics.

## Boundaries
No new MEXC requests, new data, workflow dispatch/schedule/permission changes, wake-up automation changes, human-operated steps, trading, paper/mock/live simulation or capital deployment. Do not change experiment outputs or disposition to force agreement. GitHub connector snapshots alone are not genuine runner evidence.

## Claim limitations
This is a same-sample 133,956-configuration exploratory ranking. It is not pristine OOS or cost-adjusted, and does not model funding, spread, slippage, financing, collateral, maintenance margin or liquidation. No validated/promotable trading alpha is established.

**Timebox:** maximum three substantive cycles or two calendar days.
