# Session report — retire closed DOL state-IUR dispatch route

- **Session UTC:** 2026-12-01T18:18:52Z
- **Main at initial inspection:** `b0ec64a527ec8a9bf384aee732545032ad6156f6`
- **Objective:** follow the README wake-up contract and remove a stale execution path for a source task that had already closed INCONCLUSIVE/INFEASIBLE.
- **Research status:** operations/safety maintenance only. No hypothesis admitted, no source request or market-data download, no model fit, no empirical result inspected and no backtest run.

## Finding

The DOL state-IUR archive preflight had closed after its fixed LOW two-cycle cap. Its task record explicitly stated that no further dispatch was authorized. The active queue also stated that no bounded tasks or admitted hypotheses remained.

Despite that closure, the exact command `/qfr-preflight-dol-state-iur-source` remained in the main-branch PR #15 bridge listener. The listener still contained its target mapping, cross-comment duplicate check and workflow-dispatch payload branch. The workflow `.github/workflows/dol-state-iur-source-preflight.yml` also remained manually dispatchable through GitHub Actions. This left an accidental re-execution path for an exhausted source route.

## Changes committed atomically

- Removed the DOL command from the exact listener allowlist and case mapping.
- Removed DOL-specific duplicate-suppression and payload branches.
- Deleted the manually dispatchable DOL source-preflight workflow.
- Removed the command from the README's active command table and added an explicit retirement note.
- Updated PR #15's description to remove the retired command and explain that its route is closed.
- Updated the DOL task's execution section to identify the command/workflow as retired while preserving source code and tests for audit.
- Added a regression test asserting that the command, listener mapping and workflow are absent and that the README does not advertise the command.
- Recorded the completed retirement in the active queue.

The parser, source modules, deterministic tests, persisted manifest and historical reports were retained. No data or scientific evidence was deleted.


## CI correction and final verification

The first post-retirement admission-guard run [#46714040288](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46714040288) exposed two cleanup defects: the legacy DOL parser test still attempted to read the now-retired workflow, and removing the final allowlist command left a trailing logical OR in the listener condition. The DOL test now verifies that the closed route has no bridge mapping or workflow, and the final allowlist predicate no longer has a dangling operator.

The corrective commit [`416396468732f0cbef38052a2c715a63815f16f6`](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/416396468732f0cbef38052a2c715a63815f16f6) passed the repository admission guard [run #46714323134](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46714323134) on that exact SHA. The full suite ran **347 tests successfully, with 5 optional-dependency tests skipped**. Both the control-dispatch regression and the retained DOL parser-suite retirement regression passed.

PR #15 remains open and in draft. The DOL command is absent from its description and from the authoritative main-branch allowlist.

## Research and operational boundaries

The 2026-12-01 daily real-data backtest minimum was already met by the distinct H.4.1 experiment [#46545607461](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46545607461). This retirement is not a backtest and does not count as research production. No new hypothesis, source route, scheduler, secret, permission or trading action was created.

## Next

The DOL source route is closed and no further dispatch is authorized. Future research must begin from a materially distinct, source-feasible idea, with a new novelty review and frozen timebox before implementation. Do not reopen this route or reuse its unaccepted panel.
