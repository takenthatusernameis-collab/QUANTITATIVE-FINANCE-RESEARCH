# Successor task — finish safe MEXC dispatch, acquire and audit the 2021–2026 history

**Status:** BLOCKED ON REVIEW/VALIDATION OF CYCLE A  
**Priority:** HIGH  
**Difficulty:** HIGH  
**Timebox:** maximum 8 substantive cycles or 10 calendar days, whichever expires first  
**Starting point:** reconcile exact `main` HEAD, PR #57, issue/marker state and all Actions runs before any write or network request.

## Objective

Finish the at-most-once owner-only workflow repair, authorize exactly one fresh acquisition for the fixed window, and independently audit its artifact. Do not start a strategy backtest from this data-completion task.

## Current handoff

- Cycle A implementation is proposed in [PR #57](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/pull/57).
- Branch: `agent/mexc-at-most-once-guard-20261208`.
- Latest branch head at handoff: `dcee55010334de96fbd267f574c8559eaddbf761`.
- New helper: `research/mexc_dispatch_guard.py`.
- New deterministic tests: `research/test_mexc_dispatch_guard.py`.
- The workflow's issue-number allowlist is deliberately sentinel `0`; it cannot match a real issue. Do not create a control issue or post a command until Cycle A is independently reviewed, tested and merged.
- Issue #39 is closed/consumed. Issue #56 is closed unused and permanently prohibited. Never reuse either.
- All 15 leading-gap classifications remain UNRESOLVED. Do not reinterpret them from a current watermark.
- Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.
- Frozen Daily MAX task already exists at `research/tasks/MEXC-DAILY-MAX-LS-2026-12-08.md`; do not start it before this data-completion task concludes.

## Cycle A — review and merge the safe-dispatch fix

1. Reconcile the current main SHA and PR #57 base/head; inspect the full diff and ensure no concurrent main changes are overwritten.
2. Run `python3 -m unittest discover -s research -p 'test_mexc_dispatch_guard.py' -v` and the full `test_mexc_point_in_time_acquisition.py` suite. Validate workflow YAML and embedded shell/Python syntax independently.
3. Inspect the helper and workflow against every invariant in `.agents/skills/mexc-data-workflows/SKILL.md`: exact owner trigger, exact issue number/title/command, main-only, tests before marker, stale-SHA rejection, durable unique marker commit before issue closure, marker parent/direct-head verification, issue closure verified before MEXC requests, fail-closed reruns, and marker-aware idempotent persistence.
4. Specifically test ambiguous push outcomes, stale triggering SHA, marker already present on remote main, failed marker commit, failed issue closure, rerun after marker consumption, and evidence persistence after the acquisition step. No test may make a MEXC request.
5. Check least privilege (`contents: write`, `issues: write` only where needed), exact fixed window, artifact upload on failure, and no shell-local variable assumptions across Actions steps.
6. Fix any defects on the PR branch. Merge only after the diff and deterministic checks pass. Confirm merged SHA and successful mainline validation. Keep the issue number at sentinel 0 until the new issue is created in Cycle B.

## Cycle B — one separately authorized acquisition

Only after Cycle A is merged and verified:

1. Reconcile main and verify the consumed-marker path for the exact window does not exist.
2. Create one new dedicated control issue with exact title:
   `MEXC historical data acquisition dispatch — 2026-12-09 window`.
3. Hard-code that actual issue number into the workflow allowlist in a reviewed commit on main. Keep exact owner login `takenthatusernameis-collab`, branch `main`, and exact command `/mexc-historical-data-acquisition`. Run deterministic tests and inspect the resulting main SHA before posting anything.
4. Post the exact command once as a new top-level comment on that issue through the connected GitHub owner account. Do not repost or retry the comment.
5. Verify the durable marker commit exists on main, is a direct child of the triggering SHA, records the exact issue/comment/run/window identity, and the control issue is closed before any MEXC request occurs.
6. If marker commit or issue closure cannot be verified, stop with zero MEXC requests. Do not create a second authorization to work around an ambiguous consumed state.

Frozen window:
- Start inclusive: `2021-01-01T00:00:00Z`.
- End exclusive: `2026-12-09T00:00:00Z`.
- Use the fresh official MEXC perpetual catalogue; no top-N, volume, market-cap, familiarity or convenience filters.
- Fetch every reported funding-history page. Funding history is not bounded by the candle dates; report actual first/last settlement per symbol and do not imply otherwise.
- Stop on HTTP 401/403/451 or legal/access restrictions. No alternate host, proxy, VPN, IP rotation, alternate identity or credentials.

## Independent artifact audit

If and only if the authorized run completes, independently verify:
- Run ID, event, branch, triggering SHA, job/step statuses, consumed marker and issue closure.
- Artifact ID, expiry, SHA-256, ZIP integrity and unique member names. Discover manifest path from archive members; never assume root.
- Fresh catalogue identity/count and one-to-one coverage rows, including zero-row and failed instruments.
- Every candle file: path/hash, schema, row count, symbol, UTC-midnight timestamps, monotonicity, uniqueness, OHLC inequalities, requested bounds, leading/internal/trailing gaps and quarantine reason counts.
- Every funding file: path/hash, schema, symbol, finite rates, ordered unique UTC settlement timestamps, row count, page metadata, totalCount, totalPage, duplicate count and actual date coverage.
- Every request attempt appears exactly once in `source_requests.jsonl`; reconcile attempt counts with the manifest, including failed attempts.
- Separate candle and funding outcomes; a failure in one source must not invalidate the other.
- All-category, quote/settlement, opening-time and warm-up coverage; preserve unclassified values and all 15 prior leading-gap UNRESOLVED cases.
- Distinguish execution, evidence persistence, source acceptance and historical-universe acceptance. Keep the last two NOT_ESTABLISHED unless every relevant primary-source gate actually passes.
- State that the large series artifact expires after 30 days; compact evidence is committed separately.

## Deliverables and stop conditions

- Reviewed Cycle A fix and deterministic test evidence.
- One actual control issue number and exact marker identity, if Cycle B is reached.
- One authorized acquisition run, artifact and independent audit, if it executes.
- Updated readiness/session report with SHAs, run/job/artifact IDs, expiry, hashes, row counts, gaps, failures and status axes.
- Keep the MEXC data-workflows skill PROVISIONAL while any acceptance gate remains open.
- No strategy backtest, live trading, paper/forward loop, external schedule change or credentials.
- If the safe route or acceptance evidence cannot be established within the timebox, park the acquisition as INCONCLUSIVE/INFEASIBLE for execution/source limitations, preserving exact evidence and one re-entry condition.

## Next research task after data-completion closure

Once the acquisition and audit task has a terminal disposition, hand the next agent the existing frozen offline replication task:
`research/tasks/MEXC-DAILY-MAX-LS-2026-12-08.md`.

It is a MEDIUM task with its own four-cycle/five-day timebox. Use only its pinned 256-contract current-catalogue survivor cohort and offline input files. Preserve its frozen sample split, MAX sign, costs and decision rules. Do not reopen rejected pair, reversal or momentum experiments. Its result must remain narrowly scoped and exploratory, not a claim about the complete historical MEXC universe.
