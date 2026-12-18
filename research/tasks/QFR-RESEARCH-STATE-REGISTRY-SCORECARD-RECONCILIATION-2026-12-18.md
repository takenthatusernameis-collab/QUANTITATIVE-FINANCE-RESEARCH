# Research-state reconciliation — registry, scorecards and validator pointers

**Status:** READY_FOR_AUTONOMOUS_EXECUTION
**Canonical issue:** [#144](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/144)
**Repository:** `takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH`
**Main HEAD observed at preparation:** `84cab61ec242494ef0c9fa75d4b76162212c8a02`
**Task type:** research-state/validator reconciliation; not a new empirical experiment.

## Objective

Restore one internally consistent canonical research state after the MEXC Sortino spread-matrix experiment was registered. The latest workflow failure is a real state-consistency defect, not an experiment or overlay failure. Derive counts and pointers from the current mainline source of truth, update every dependent record and validator constant together, then obtain a successful run of the existing push-triggered QFR offline research-state workflow.

## Verified starting facts

- `research/experiments/REGISTRY.md` currently contains **47 dated experiment rows**: **46 completed** and **1 infeasible**.
- Completed dispositions: **7 TEST_COMPLETED_ADVANCE**, **20 TEST_COMPLETED_INCONCLUSIVE**, **19 TEST_COMPLETED_REJECT**; plus **1 INFEASIBLE**. Among the 46 completed experiments the shares are 15.22%, 43.48% and 41.30%, respectively. Decisive advance/reject share is 56.52%; inconclusive share is 43.48%.
- `research/RESEARCH_EFFICIENCY_SCORECARD.json` and `.md` still say 46 entries / 45 completed and 7 / 19 / 19 / 1, so they disagree with the registry.
- The QFR workflow run [50259415567](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50259415567) passed deterministic tests, pinned-archive verification, daily-event reconstruction, tracker rebuild, Supertrend tests/build/independent reproduction and ledger finalization. It failed only after reaching `python research/validate_research_state.py`, which emitted the three registry/scorecard errors: row count, completed-test count and dispositions.
- `research/validate_research_state.py` still hard-codes `EXPECTED_LATEST_ID` as `20261216-multi-window-extreme-gainer-loser-tracker`, `EXPECTED_ISSUE` as `141`, and `EXPECTED_TASK` as the completed tracker task path. Fixing only the count fields will reveal the next set of stale-pointer failures.
- The current latest overall registry experiment is `20261218-sortino-spread-matrix`, disposition `TEST_COMPLETED_INCONCLUSIVE`. Its own reproducibility workflow [50259550606](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50259550606) succeeded, and the generated-ledger hash reconciliation was persisted by commit `84cab61ec242494ef0c9fa75d4b76162212c8a02`.

## Required work

1. Re-read current `main`, `REGISTRY.md`, all three machine records, both human-facing boards, README, validator and latest experiment artifacts before editing. Treat the figures above as an audit anchor, not immutable inputs; recompute from the current registry.
2. Reconcile `research/RESEARCH_EFFICIENCY_SCORECARD.json` and `.md` to the exact registry. The entry/completed/infeasible totals, disposition counts and percentages must be internally consistent. Keep infeasible attempts separate from completed dispositions. Do not change the reviewer-assigned 7.5/10 score or rubric unless independent evidence justifies a documented reassessment.
3. Update the overall latest-experiment pointer in all three machine records: `research/leaderboards/alpha-leaderboard.json`, `research/leaderboards/predictive-mechanism-leaderboard.json`, and `research/RESEARCH_EFFICIENCY_SCORECARD.json`. The latest overall ID is `20261218-sortino-spread-matrix`, disposition `TEST_COMPLETED_INCONCLUSIVE`, path `research/experiments/20261218-sortino-spread-matrix/RESULTS.md`. Use a claim class that clearly says exploratory full-sample ranking / not validated trading alpha. Preserve the predictive board's distinct `latest_test_id` (currently `20261214-type-label-cross-market-lead-lag`) and its existing source/historical-universe statuses.
4. Preserve the Sortino result's mandatory interpretation wherever it is summarized: the best evidence-eligible 201-day lookback / 328-day scheduled holding has Sortino 4.11018 and +24.7838% cumulative quote-normalized return, but all six blocks were force-flattened under the synthetic 1.0x gross-to-current-equity guard after only **7 known invested position-days**; **1,793/1,800 days were cash**. It is not a continuous 328-day holding result. The grid contains 133,956 same-sample configurations; there is no pristine OOS, and fees, spread, slippage, funding, financing, collateral/margin mechanics and market impact are not modeled. Historical catalogue completeness remains NOT_ESTABLISHED. Do not promote the experiment to the predictive board or strategy-alpha status.
5. Update the successor `next_task` objects in all three machine records to issue #144 and `research/tasks/QFR-RESEARCH-STATE-REGISTRY-SCORECARD-RECONCILIATION-2026-12-18.md`. Keep the alpha status `NO_VALIDATED_OR_PROMOTABLE_TRADING_ALPHA_ESTABLISHED` and keep source/historical-universe acceptance `NOT_ESTABLISHED`.
6. Update `research/validate_research_state.py` constants so `EXPECTED_LATEST_ID`, `EXPECTED_ISSUE` and `EXPECTED_TASK` match the new canonical latest experiment and issue/task. Do not weaken, skip or special-case any validator assertion.
7. Update `research/leaderboards/alpha-leaderboard.md`, `README.md` and the human-readable scorecard so their latest-overall experiment, counts and canonical successor links agree with the machine records. The README and alpha board must explicitly reference issue #144 and the task filename because the validator checks these links.
8. Do not add a new registry row for this housekeeping task. The Supertrend overlay is already part of the existing multi-window tracker research record; do not double-count it as a new independent hypothesis. Do not alter experiment results or dispositions to force a count match.
9. Commit the coordinated record/validator changes atomically to `main` where practical, using the existing authorized repository/Actions path. The ordinary main-branch push is the only required trigger. Then inspect the genuine Actions run and read back its final job logs and commit.
10. Run the exact `python research/validate_research_state.py` through the existing offline workflow. Require `PASS: QFR research-state consistency`, exact registry totals/dispositions, the latest Sortino experiment ID and canonical successor issue #144. Record the Actions run ID, commit SHA and exact output in a dated session report.

## Required files to reconcile

- `research/experiments/REGISTRY.md` — read-only source of registered experiment rows unless a genuine missing/duplicate row is proven.
- `research/RESEARCH_EFFICIENCY_SCORECARD.json` and `research/RESEARCH_EFFICIENCY_SCORECARD.md`.
- `research/leaderboards/alpha-leaderboard.json` and `research/leaderboards/alpha-leaderboard.md`.
- `research/leaderboards/predictive-mechanism-leaderboard.json`.
- `research/validate_research_state.py`.
- `README.md` and a dated report under `reports/sessions/2026-12-18/`.

## Validation and acceptance

- Registry totals and category counts are recalculated from the current file and exactly agree with the machine and human scorecard.
- The three machine records agree on `latest_repository_experiment.id` and `next_task.issue`/path; `latest_test_id` remains a valid ID in the predictive board's own experiment list.
- Validator constants agree with the same latest experiment, issue and task path. All existing checks remain enabled.
- README and alpha board contain the exact task path and issue #144; the task file exists.
- The exact offline validator passes in the genuine Actions checkout, and the full QFR workflow run concludes successfully. Read back the successful run, job steps, final commit and report before closing #144.
- A later genuine main push or unrelated experiment must not reintroduce a registry/scorecard/pointer mismatch.

## Boundaries

No new MEXC requests or external data; no catalogue/acquisition changes; no workflow schedule, dispatch interface, permissions or wake-up automation changes; no secrets, proxy/VPN/IP rotation, human-operated steps, trading, paper/mock/live trading or capital deployment. Do not change prior experiment results, source acceptance or historical-universe acceptance. No validated/promotable trading alpha is established.

**Blocker disposition:** use existing authorized repository and push-triggered Actions capabilities. If a genuine run fails, inspect the precise log, fix the root inconsistency and commit a corrected atomic update. Do not report validator success without the actual successful run.
