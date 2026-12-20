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

## Full QFR acceptance passed

- First full QFR offline research-state workflow: [run 50666137023](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50666137023), conclusion SUCCESS. It validated the December 20 README and produced a retained artifact.
- The canonical pointer was then advanced to the chronological walk-forward successor, and the exact validator expectation was updated to issue #146 and the new task file.
- Final full QFR offline research-state workflow: [run 50667086893](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50667086893), push event on commit `f8bd0b6dcc2351df7f80b118c0731d9caa843cd0`, conclusion SUCCESS. All substantive steps passed: checkout/rebase, deterministic tests, pinned archive hash/ZIP validation, event and tracker rebuilds, independent reproductions, primary and independent portfolio reconstruction, exact validator, and output artifact retention.
- Exact command executed in the genuine runner checkout: `python research/validate_research_state.py`.
- Literal validator output: `PASS: QFR research-state consistency`; `Registry: 47 entries; 46 completed; 1 infeasible`; dispositions `7 ADVANCE / 20 INCONCLUSIVE / 19 REJECT / 1 INFEASIBLE`; efficiency score `7.5/10`; latest experiment `20261218-sortino-spread-matrix`; canonical successor issue `#146`.
- Retained machine-output artifact: [artifact 17382926768](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50667086893), 48,521 bytes, SHA-256 `a885ccc12ffc8875cd87feefd3da0ca1849763f944dc8cee06397b75db4d8720`, expires 2027-03-20.

Parent issue #147 and continuation issue #150 are closed as completed. The canonical successor is [issue #146](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/146), with its frozen specification at [QFR-SORTINO-CHRONOLOGICAL-WALK-FORWARD-VALIDATION-2026-12-20.md](../../research/tasks/QFR-SORTINO-CHRONOLOGICAL-WALK-FORWARD-VALIDATION-2026-12-20.md). The existing single-holdout top-100 OOS screen remains distinct and does not satisfy the multi-fold walk-forward requirement.

Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`; the Sortino experiment remains `TEST_COMPLETED_INCONCLUSIVE` and is not trading alpha.
