# Successor task — repair at-most-once dispatch and perform fresh MEXC acquisition

**Status:** IN PROGRESS — Cycle A verified; Cycle B acquisition run 48133793141 active  
**Difficulty:** MEDIUM  
**Timebox:** one substantive cycle or 2 calendar days, whichever expires first  
**Starting point:** reconcile the exact current `main` HEAD and all issue/marker state. The preceding cycle's report is [here](../reports/sessions/2026-12-08/2026-12-08T131800Z_mexc-leading-gap-classification.md).


## Execution checkpoint — 2026-12-08 18:44 UTC

Cycle A is implemented on `main` and passed the full acquisition CI before Cycle B authorization:
- Workflow/guard source at triggering SHA `39845f89138f63e844fe29a6de420606a4a2a9e3`.
- CI run [48133642493](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/48133642493): 11 dispatch-guard tests, 41 acquisition tests, 5 all-category readiness tests; YAML and all embedded acquisition shell blocks validated; pinned parent-artifact reproducibility job passed.
- One earlier guard run failed only on a case-sensitive workflow-step-label assertion; the assertion was corrected and the complete final run passed. No MEXC requests were made by either CI run.

Cycle B was then authorized exactly once:
- Dedicated issue #59, exact title pinned in the workflow; issue was open and had zero comments before dispatch.
- Exact owner command posted once at 2026-12-08T18:44:20Z; comment ID `7527324543`.
- Acquisition run `48133793141`, job `147716719858`, event `issue_comment`, triggering SHA `39845f89138f63e844fe29a6de420606a4a2a9e3`.
- Durable marker `data/mexc/acquisition_dispatches/2021-01-01_2026-12-09.json` committed as `4bd1ad21b10cf72d68bb2edd23f7686a21a43150`, whose direct parent is the triggering SHA. Marker records run `48133793141`, issue #59, fixed window and exact command.
- Issue #59 was verified closed/completed at 18:44:35Z. The acquisition step started at 18:44:36Z. This proves marker commit and issue closure preceded the first MEXC acquisition step.
- At the latest checkpoint, acquisition was still running; artifact upload and persistence had not started. Do not post the command again, rerun the workflow or reuse issue #59.

The 15 leading-gap instruments remain UNRESOLVED. Parent artifact `16097339015` remains immutable. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. No paper/forward strategy, live trading, capital deployment, credentials or external schedule changes are authorized.

## Objective

Complete only the remaining safe-dispatch and fresh-acquisition work. Do not repeat the 15-symbol classification; its evidence and UNRESOLVED dispositions are frozen in the session report. Do not start any strategy backtest from this data-completion task.

## Frozen boundaries

- Parent recovery run: `47902763003`; artifact `16097339015`; SHA-256 `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`. Immutable.
- Issue #39 is closed/consumed. Issue #56 is closed unused and permanently prohibited. Do not reuse either issue, their commands or markers.
- The 15 leading-gap symbols remain UNRESOLVED. A Trend Quality current watermark is not proof of historical continuity or expected no-trade sessions.
- Current source and historical-universe acceptance remain NOT_ESTABLISHED.
- No credentials, external schedule, paper/forward strategy loop, live orders or capital deployment.

## Cycle A — fix and verify the owner-only at-most-once workflow

Update `.github/workflows/mexc-historical-data-acquisition.yml` to implement the exact safety sequence required by the README and `.agents/skills/mexc-data-workflows/SKILL.md`:

1. Hard-code the new dedicated control issue number, exact title, exact command, repository-owner login and `main` branch; require OWNER association, newly created top-level issue comment, exact issue state/title/number, non-PR and exact comment body.
2. Run deterministic acquisition/guard tests before consuming authorization.
3. Before any MEXC request, reject if a marker for this exact fixed window already exists; create a unique consumed marker recording issue, window, triggering SHA and run ID; commit and push it to `main`.
4. Verify the triggering commit is still current after the marker commit. If not, stop before requests.
5. Close the exact dedicated control issue before the first MEXC request. If marker creation/commit, verification or issue closure fails, stop with zero MEXC requests.
6. Reruns must fail closed on the existing marker before any MEXC request. Persistence steps must accept the expected consumed marker and verify its issue/window/run identity; no shell-local variable assumptions across Actions steps.
7. Least privilege only: `contents: write` and `issues: write` only where needed. No secrets or new credentials.
8. Add deterministic tests for exact trigger validation, duplicate marker, marker commit failure, stale triggering SHA, issue-close failure, rerun rejection and persistence idempotence. Validate YAML and shell syntax; inspect the full diff.

Do not create a new control issue until the reviewed workflow fix is on `main` and deterministic tests pass. Use the existing owner-authorized connector-mediated issue-comment mechanism only; never arbitrary comments, PR comments or alternate identities.

## Cycle B — one separately authorized acquisition

Only after Cycle A is merged and verified:

- Create a fresh dedicated control issue with exact title and one-time command.
- Hard-code its actual issue number/title/command in a reviewed commit on `main` before posting anything.
- Fixed window: `start_utc=2021-01-01T00:00:00Z` inclusive; `end_utc=2026-12-09T00:00:00Z` exclusive.
- Post the exact command once as the authenticated repository owner. Do not retry/repost.
- Verify that the durable marker was committed and the issue closed before any MEXC requests occur.
- Stop on MEXC 401/403/451 or legal/access restrictions. No proxy, VPN, IP rotation, alternate host/identity or credentials.
- If Actions queues with zero jobs or is unavailable, follow the skill's queue diagnosis; do not repost the command.

## Fresh artifact audit

If and only if the safe dispatch completes, independently verify:

- GitHub ZIP digest and ZIP integrity; discover the unique manifest path from archive members, not an assumed root.
- Catalogue-to-coverage one-to-one reconciliation; explain any change from 1,184.
- Every funding file's hash, path, schema, symbol, ordered UTC settlement timestamps, finite rates, row count vs `totalCount`, page count and duplicates. Recompute the aggregate independently of candle status.
- Candle files and quarantine captures/ledgers: hashes, schema, row counts, symbol/time bounds, OHLC validity and reason counts; no repair or interpolation.
- Every source request attempt logged exactly once and reconciled to request counts.
- All-category and all quote/settlement coverage; latest bar, valid-bar count, internal/leading/trailing gaps and warm-up tier for every symbol.
- Separate execution, evidence persistence, source acceptance and historical-universe acceptance.

A successful fresh acquisition does not by itself prove historical delisting completeness, funding publication/availability timing, or complete catalogue exhaustiveness. Do not promote the skill to FINAL unless every stated acceptance gate is closed. Keep all 15 prior leading-gap cases UNRESOLVED unless new dated primary evidence resolves them.

## Deliverables

- Reviewed workflow fix and deterministic guard tests.
- New issue/marker identity and verified one-time dispatch record, if reached.
- Fresh artifact plus independently reproducible audit outputs, if acquired.
- Updated readiness report and session report with all IDs, SHAs, timestamps and status axes.
- Skill remains PROVISIONAL unless every acceptance gate passes.
- Preserve the frozen Daily MAX experiment identity and 256-contract cohort. Prepare a separate next research task for the Daily MAX experiment only after this data-completion work is concluded; do not tune/reopen rejected pair, reversal or momentum experiments.

## Stop conditions

If any safety invariant cannot be proved, do not create the control issue and do not make MEXC requests. At expiry, park only this unresolved data-completion task with the exact blocker and one safest re-entry condition. Do not weaken acceptance gates.


## Successor handoff

The next agent must continue with [MEXC-ACQUISITION-RUN-AUDIT-2026-12-08](MEXC-ACQUISITION-RUN-AUDIT-2026-12-08.md). That task monitors the already-dispatched run `48133793141` and audits its single artifact; it explicitly forbids any rerun, repost, or new MEXC request. The README now points to that successor task. Do not start the separate Daily MAX strategy task until the acquisition audit task has concluded.


Session report: [safe MEXC acquisition dispatch and audit handoff](../../reports/sessions/2026-12-08/2026-12-08T184600Z_session-safe-mexc-acquisition-dispatch-and-audit-handoff.md).
