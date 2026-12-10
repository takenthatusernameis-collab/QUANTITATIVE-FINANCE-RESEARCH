Issue: [#78](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/78)

# Successor task — complete recovery persistence and verify MEXC scheduled ledger observation

**Task ID:** `MEXC-RECOVERY-PERSISTENCE-AND-SCHEDULED-LEDGER-VERIFICATION-2026-12-10`  
**Status:** READY — binary evidence persistence plus read-only schedule audit  
**Difficulty:** LOW  
**Timebox:** maximum two substantive cycles or two calendar days from the exact UTC start, whichever occurs first.

## Objective

First complete durable persistence of the four already-verified binary recovery payloads described in [issue #77](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/77) and `data/mexc/universe_snapshot_recovery/RECOVERY_INDEX.json`. The previous run downloaded and independently verified the exact four frozen artifacts, generated deterministic compressed payloads locally, but did not commit the binary bytes. Re-download only the exact artifact IDs in the recovery index while they remain retained; do not substitute other runs or artifacts. Commit the two unique compressed raw contract-detail payloads, four compressed server-time payloads, and the byte-identical compressed `155258Z` snapshot to the paths recorded in the index. Then add/commit the deterministic verifier and tests, rerun them, and set `payloads_persisted_in_repository=true` only after every compressed hash matches.

After persistence, determine whether the configured MEXC universe-snapshot schedule produced a December 10, 2026 scheduled workflow run and, if so, whether its artifact and append-only `main` commit form a complete, internally consistent ledger observation. The preceding continuity audit observed only two late scheduled successes (December 8 and 9) and no December 10 run by 07:21:38 UTC. Do not infer a missed day until the observation window is sufficiently complete.

## Mandatory first steps

1. Reconcile current `main`, the README, the latest universe-ledger continuity audit, the legacy evidence recovery report and this task.
2. Before substantive checks, record exact UTC start, LOW difficulty rationale, two-cycle cap and exact implementation/final conclusion deadline (no more than two calendar days after start).
3. Re-download only artifact IDs `16077256748`, `16076878433`, `16078500239` and `16077096988`, from workflow runs `47857788500`, `47858319008`, `47858858426` and `47859470736`, respectively. Verify their ZIP SHA-256 values against the recovery index.
4. Use a binary-capable Git persistence route; do not convert the payloads to lossy text or silently omit them. Preserve deterministic gzip metadata and verify the compressed hashes.
5. Read the current workflow and query GitHub Actions run history for `event=schedule`; distinguish schedule events from push/manual/issue-comment events.

## Recovery payload acceptance

- Store the two unique raw `contract_detail.json` payloads by content hash, four per-snapshot `server_time.json` payloads, and the exact `155258Z` `.jsonl.gz` snapshot.
- Verify all original and compressed hashes, 1,184 rows, unique symbols, snapshot IDs/times/source commits, raw-response/header linkage, server-time linkage, and raw-to-normalized field identity.
- Preserve the `openingTime=0 -> null` normalization.
- Keep the three legacy snapshot files and all four original manifests unchanged.
- Keep the `154449Z` and `154717Z` path corrections as read-only overlays.
- Keep `155258Z` labelled `CAPTURED_BUT_NOT_COMMITTED`; do not add it to the committed ledger or call it a scheduled observation.

## Schedule verification if a December 10 run exists

- Record run ID, event, creation/start/completion timestamps, conclusion and head SHA.
- If successful, verify the run artifact is present and unexpired; inspect its manifest, coverage, snapshot header, source hashes and record count.
- Verify exactly one append-only snapshot/manifest pair exists on `main` for the run's snapshot ID and its bytes match the artifact/manifest hashes.
- Confirm the append commit is attributable to that run and does not rewrite any prior snapshot or manifest.
- If failed, identify the exact failing stage from job steps/logs; do not retry or dispatch.

If no December 10 scheduled run is observed, report `NO_SCHEDULE_RUN_OBSERVED_AS_OF` with the exact UTC observation time and latest observed schedule run. Do not infer a source outage or make a workflow change. If it appears after the first check, one bounded follow-up cycle may reconcile it within the same timebox.

## Boundaries

GitHub artifact downloads and append-only commits for the specified recovery supplement are authorized; workflow and schedule controls remain read-only. No MEXC or other-venue requests, workflow edits, workflow dispatches, schedule changes, new workflows, future capture, strategy/forecast outcomes, paper/mock trading, live orders, capital deployment, credentials or external automation changes. Do not access candle indices 584–730. Keep source and historical-universe acceptance `NOT_ESTABLISHED`.

## Completion and handoff

Commit the binary recovery payloads, deterministic verifier/tests, concise report and machine-readable run/ledger crosswalk. Update the recovery index to PASS only after the binary payloads are durably present and hash-verified. Update README and close issues #77 and #78 only after the evidence is reconciled. If no scheduled run is observed, report that exact bounded finding rather than treating it as a failure of the research process.
