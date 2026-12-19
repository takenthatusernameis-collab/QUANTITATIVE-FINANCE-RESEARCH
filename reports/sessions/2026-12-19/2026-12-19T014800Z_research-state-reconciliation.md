# Session report — 2026-12-19 canonical research-state reconciliation

## Preparation

Completed more than six minutes of terminal waiting in repeated short intervals, with iterative refinement of the execution plan before repository mutations. The terminal checkpoints span at least 6 minutes 30 seconds.

## Reconciled source state

- Current main HEAD before changes: `69847f28ca373db060f476d62fa8b25e03997283`.
- Issue #143 is closed; its task and `DURABLE_ACCEPTANCE.md` confirm genuine Actions run [50201331750](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50201331750) passed overlay-specific tests, build, independent reproduction, seven compressed ledger hashes and exact validator.
- A later full QFR run [50259415567](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50259415567) passed overlay stages but failed repository-state validation because scorecard counts and latest/successor pointers were stale.
- Issue #144 was the correct active canonical reconciliation assignment.

## Registry reconciliation

The current registry contains 47 dated rows: 46 completed and one infeasible. Completed dispositions are 7 ADVANCE, 20 INCONCLUSIVE and 19 REJECT. Percentages among completed are 15.22%, 43.48% and 41.30%; decisive share 56.52%, inconclusive 43.48%. The reviewer-assigned process score remains 7.5/10.

## Material Sortino output discrepancy discovered

Current main `research/experiments/20261218-sortino-spread-matrix/RESULTS.md` and `RESULTS.json` report:
- Best evidence-eligible configuration: lookback 2 / holding 267.
- Geometric Sortino: 3.404996.
- 1,800 valid daily observations and 1,800 realized position-days across seven scheduled blocks.
- Zero exposure-guard forced-flat blocks.

However, `REGISTRY.md`, README and issue #144's earlier handoff state lookback 201 / holding 328, Sortino 4.11018, seven invested days and six forced flattenings. The current result files and older summaries are inconsistent. The experiment remains inconclusive and exploratory; this run does not resolve lineage or promote either output version. The conflict is explicitly assigned to issue #147.

The 133,956-configuration same-sample ranking has no pristine OOS; fees, spread, slippage, funding, financing, collateral/margin mechanics and market impact are not modeled.

## Canonical changes prepared

- Reconciled scorecard counts to 47 / 46 / 1 and dispositions 7 / 20 / 19 / 1.
- Updated all three machine records to latest overall experiment `20261218-sortino-spread-matrix`.
- Preserved predictive board `latest_test_id=20261214-type-label-cross-market-lead-lag`.
- Updated successor pointers and validator constants to issue #147 and its task.
- Updated scorecard, alpha board and README summaries with an explicit unresolved Sortino-lineage caveat.
- Preserved strategy-alpha status `NO_VALIDATED_OR_PROMOTABLE_TRADING_ALPHA_ESTABLISHED` and source/historical-universe acceptance `NOT_ESTABLISHED`.
- Did not add a registry row or alter prior experiment dispositions.

## Genuine GitHub Actions validation — PASS

The coordinated changes were merged to main as commit `3de52977584d02ff4b920065380597ac3ed08807` through [PR #148](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/pull/148). Existing push-triggered QFR run [50427687822](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50427687822) completed successfully on the genuine GitHub-hosted checkout. All workflow steps passed: checkout, rebase, environment setup, focused deterministic tests, pinned archive retrieval, daily-extreme rebuild and independent reproduction, multi-window tracker tests/build/independent reproduction, compressed-ledger verification, portfolio primary/independent reproduction, exact research-state validator, generated-output retention and cleanup.

Exact validator output:

```text
PASS: QFR research-state consistency
Registry: 47 entries; 46 completed; 1 infeasible
Dispositions: {'TEST_COMPLETED_ADVANCE': 7, 'TEST_COMPLETED_INCONCLUSIVE': 20, 'TEST_COMPLETED_REJECT': 19, 'INFEASIBLE': 1}
Efficiency score: 7.5/10 (weights sum to 100%)
Latest overall experiment: 20261218-sortino-spread-matrix
Canonical successor: issue #147
No new MEXC requests, market-data acquisition, external workflow dispatch or trading actions were performed; only pinned GitHub artifact retrieval and repository operations were used.
```

The run's single job `offline-checks` completed successfully. Artifact [17283794466](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50427687822/artifacts/17283794466), `qfr-offline-portfolio-reproduction-50427687822`, was uploaded (48,521 bytes; SHA-256 `7ae6fdedd223b1f3961afa630bd1c9526de5ca9ab2cb50c90d6c965a19613a2a`). No generated-ledger commit was needed because the rebuilt outputs matched the committed versions.

The scorecard Markdown rounding was corrected to 15.2% for 7/46 advance dispositions so it agrees with the machine scorecard's 15.22%. The documentation follow-up was merged as commit `26aa941818d538fcfeed7e49a8403daa1ce1da6f` through PR #149. The resulting second genuine push-triggered QFR run [50428069345](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50428069345) also completed successfully; all 20 substantive workflow steps passed, including the exact validator. Its output again confirmed `PASS: QFR research-state consistency`, registry 47/46/1, dispositions 7/20/19/1, efficiency 7.5/10, latest overall experiment `20261218-sortino-spread-matrix`, and canonical successor #147. The second run's reproduction artifact is [17285036905](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50428069345/artifacts/17285036905), 48,521 bytes, SHA-256 `8fbe54b67034df035ae58ee9decc57b0ff1c9151fee703273fb76f59efa6623a`.

## Successor

Issue [#147](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/147) and task `research/tasks/QFR-SORTINO-RESULTS-LINEAGE-AUDIT-2026-12-19.md` audit the output lineage and correct summaries only when supported by primary and independent evidence.

No new MEXC requests, workflow dispatch/schedule/permission changes, wake-up automation changes, trading or capital deployment occurred.
