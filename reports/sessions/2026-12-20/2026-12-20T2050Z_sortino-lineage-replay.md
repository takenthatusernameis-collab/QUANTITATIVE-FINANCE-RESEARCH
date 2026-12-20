# Sortino lineage replay and acceptance — 2026-12-20

## Scope and controls

Executed issue #150, continuing parent #147. Used only the pinned offline acquisition artifact (Actions artifact 16212166674; SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`). No MEXC market-data requests, workflow configuration/permission/schedule changes, workflow_dispatch, trading, paper/mock/live simulation, capital deployment, credentials or external automation changes.

## Genuine Actions replay

- First exact replay: [run 50665466968](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50665466968), push event, conclusion SUCCESS. It checked out the triggering commit, installed pinned dependencies, compiled both implementations, ran deterministic tests, downloaded and hash-verified the pinned archive, rebuilt all 133,956 configurations, independently reproduced the eligible and raw winners, validated output matrices/ranks/curves/ledgers/hashes, and committed generated results.
- Strengthened deterministic cross-artifact assertions were added to `validate_outputs.py`, tying the exact 2/267 configuration, geometric Sortino, CAGR, cumulative return, 1,800 observations/position-days, seven blocks, zero forced exits, 1.2399579584407139 maximum gross/current-NAV exposure, terminal equity 10.117672458944579, independent reproduction and human RESULTS.md claims.
- Second replay with those assertions: [run 50665764778](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50665764778), push event, conclusion SUCCESS. All 10 substantive workflow steps passed, including the strengthened output validator and commit/fetch-back postconditions.
- Replay publication commit: `48f488767e85c272d40a8a638d112004cff1c8ba`.

## Canonical result confirmed

The corrected fixed-quantity implementation is authoritative:
- lookback 2 / holding 267;
- geometric annualized Sortino 3.4049960971124182;
- CAGR 0.5988510768270479;
- cumulative return 9.117672458944579;
- 1,800 measured daily observations and realized position-days;
- seven selected holding blocks;
- zero exposure-guard forced exits;
- maximum gross exposure/current NAV 1.2399579584407139;
- ending equity index 10.117672458944579.

The old 201/328 exposure-guard result is superseded and preserved historically. The experiment remains `TEST_COMPLETED_INCONCLUSIVE`: same-sample selection across 133,956 configurations, no pristine OOS, and no funding/fees/spread/slippage/financing/margin/liquidation model. It is not validated trading alpha.

## Remaining acceptance

The genuine full QFR offline research-state workflow and exact `python research/validate_research_state.py` run are pending. Do not close #147 or #150 until that workflow passes and the literal validator output/exit status are verified. Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`.
