# Session report — safe MEXC acquisition dispatch and successor handoff

**Observed:** 2026-12-08 18:36–18:46 UTC  
**Starting main:** `50da8dd3c96b244116d2cf6f1a1d27629463b67b`  
**Final documentation main at report preparation:** `cd23c0cc9abedee207ebd7cebef2acf3c50de00c`  
**Disposition:** Cycle A completed and verified; Cycle B dispatched once; acquisition still running at final observation.

## 1. Prompt refinement and task reconciliation

The request was refined into this execution contract before changes:

> Reconcile the current main branch and README-selected successor task. Complete only the owner-only at-most-once workflow repair first; test all failure paths and syntax on GitHub Actions. Only after that repair is committed and CI passes, create a fresh dedicated issue, pin its exact number/title/command and fixed UTC window in a reviewed main commit, post the exact owner command once, and verify marker commit plus issue closure before any MEXC request. Then monitor and independently audit the one resulting artifact without any retry or duplicate acquisition. Preserve unresolved data-quality cases and prepare one explicit successor task.

The current README is the source of truth. It now describes a MEXC-only research factory and links to the MEXC historical-acquisition repair task. The earlier CFTC CDS task from previous conversation summaries is not the current README-selected assignment and was not executed or reopened.

The terminal wait request was fulfilled using repeated 10-second increments; elapsed terminal wait exceeded six minutes before execution proceeded.

## 2. Cycle A — workflow repair

The old acquisition workflow was unsafe: it still referenced consumed issue #39, allowed manual `workflow_dispatch` with caller-supplied windows, had no durable unique marker, and did not close the issue before requests.

The workflow now:
- accepts only a newly created issue comment on `main`;
- hard-codes exact issue number/title/owner login/OWNER association/command and the fixed date window;
- has no `workflow_dispatch` route;
- runs deterministic tests before consuming authorization;
- rejects an existing marker;
- checks that the triggering SHA is current `main`;
- writes and pushes the unique consumed marker before requests;
- verifies the marker commit directly extends the triggering SHA and is current `main`;
- closes the exact control issue and verifies its closed state before acquisition;
- gates acquisition on successful marker commit and issue closure;
- uploads the artifact on every terminal path;
- persists evidence only after acquisition starts and verifies marker issue/window/run identity in the persistence shell;
- uses only `contents: write` and `issues: write` at job scope.

Added `research/mexc_dispatch_guard.py` and `research/test_mexc_dispatch_guard.py`. The tests cover exact event authorization, duplicate marker, marker-commit failure, stale triggering SHA, main advancement after marker commit, issue-close failure, rerun rejection, fixed window and marker-persistence identity/idempotent revalidation.

The acquisition CI was extended to compile the guard, validate acquisition-workflow YAML and embedded shell syntax, and execute the new tests.

### Verification

Final pre-dispatch CI: [run 48133642493](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/48133642493) — **success**.

- 11 dispatch-guard tests passed.
- 41 existing acquisition tests passed.
- 5 all-category readiness tests passed.
- MEXC acquisition workflow YAML parsed.
- All embedded acquisition shell blocks passed `bash -n`.
- Recovery workflow YAML parsed.
- Pinned parent-artifact reproducibility/integrity job passed.

An earlier run failed only because a test expected uppercase “Close” while the step label used lowercase “close”. The assertion was corrected, and the complete final run passed. No MEXC requests were made by CI.

## 3. Cycle B — single authorized dispatch

After Cycle A was on `main` and the final CI passed:

- Created fresh issue [#59](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/59), exact title `MEXC historical data acquisition dispatch — 2021-01-01 to 2026-12-09`.
- Pinned issue #59 in the workflow and both acquisition/persistence environment blocks.
- Pinned the exact one-time command `/mexc-historical-data-acquisition-2021-01-01-2026-12-09`.
- Fixed window: `2021-01-01T00:00:00Z` inclusive to `2026-12-09T00:00:00Z` exclusive.
- Final pre-dispatch CI at [run 48133642493](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/48133642493) passed before the command was posted.
- Posted the exact command once as the authenticated repository owner at 2026-12-08T18:44:20Z; comment ID `7527324543`. Issue had zero comments before this action.
- Resulting run: [48133793141](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/48133793141), job `147716719858`, event `issue_comment`, triggering SHA `39845f89138f63e844fe29a6de420606a4a2a9e3`.

### Durable at-most-once proof

- Marker: `data/mexc/acquisition_dispatches/2021-01-01_2026-12-09.json`.
- Marker commit: `4bd1ad21b10cf72d68bb2edd23f7686a21a43150`.
- Marker commit's direct parent is the triggering SHA `39845f89138f63e844fe29a6de420606a4a2a9e3`.
- Marker records issue #59, exact title/command, owner, fixed window, run ID `48133793141` and state `CONSUMED_BEFORE_MEXC_REQUESTS`.
- Issue #59 was verified closed/completed at 18:44:35Z.
- The acquisition step started at 18:44:36Z.
- The workflow's test, marker-consumption and issue-close steps all completed successfully before acquisition began.

The exact command must never be posted again. Issue #59 and its marker are permanently consumed.

## 4. Acquisition status at final observation

Run `48133793141` was still in progress at the final check. The acquisition step was running; artifact upload and evidence persistence had not yet started. Job logs were not yet downloadable while the job was active.

No artifact digest, source counts, data-quality totals or acquisition conclusion can yet be claimed. The next agent must monitor this exact run and audit its single artifact after completion. If persistence fails after acquisition, repair from the artifact only; do not reacquire.

## 5. Frozen data limitations and boundaries

- Parent recovery run `47902763003`, artifact `16097339015`, SHA-256 `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6` remains immutable.
- All 15 leading-gap instruments remain UNRESOLVED; a current Trend Quality watermark is not proof of historical continuity or expected no-trade sessions.
- Source acceptance: `NOT_ESTABLISHED`.
- Historical-universe acceptance: `NOT_ESTABLISHED`.
- The skill remains PROVISIONAL.
- No backtest, paper/forward strategy loop, live trading, capital deployment, credentials or external schedule changes occurred.

## 6. Successor task

The next agent task is [MEXC-ACQUISITION-RUN-AUDIT-2026-12-08](../../tasks/MEXC-ACQUISITION-RUN-AUDIT-2026-12-08.md). It is monitoring/audit only and explicitly prohibits dispatch, rerun, repost or new MEXC requests. The README pointer and original repair task were updated accordingly.

After the data-completion audit is concluded, the existing offline [MEXC Daily MAX task](../../tasks/MEXC-DAILY-MAX-LS-2026-12-08.md) may be considered separately, within its pinned 256-contract current-catalogue survivor-cohort scope. Do not tune or reopen rejected pair, reversal or momentum experiments.
