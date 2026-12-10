# Successor task — durable binary persistence of verified MEXC recovery payloads

**Task ID:** `MEXC-RECOVERY-BINARY-PERSISTENCE-COMPLETION-2026-12-10`  
**Status:** READY — exact payloads verified; durable Git persistence still outstanding  
**Difficulty:** LOW  
**Maximum substantive cycles:** 2  
**Timebox:** 2 calendar days from exact UTC start  
**Mode:** offline evidence persistence only

## Objective

Complete the only outstanding part of issue #78: commit the seven exact deterministic compressed binary payloads from the four already-verified GitHub Actions artifacts to the paths in `data/mexc/universe_snapshot_recovery/RECOVERY_INDEX.json`. Use a genuine binary-capable Git persistence route (for example, an authenticated local Git checkout with normal Git push, or a reviewed runner mechanism already authorized for evidence persistence). Do not use model-visible base64 copying as a substitute.

The December 10 scheduled ledger observation has already been verified and is documented in [the session report](../../reports/sessions/2026-12-10/2026-12-10T204600Z_session-recovery-persistence-and-schedule-audit.md). Do not repeat that schedule audit unless a concrete inconsistency is discovered.

## Exact artifact evidence already re-downloaded and verified

| Workflow run | Artifact ID | ZIP SHA-256 |
|---|---:|---|
| 47857788500 | 16077256748 | 9e1dec4ddc69f1fa71b2d8aecd24013dd5cdd7d0e5beee5ef8d6b754ee6fdd13 |
| 47858319008 | 16076878433 | 61728ad333687a025263798496cf9b5dc7ee95063fb0c9cbf679b7868a84ce93 |
| 47858858426 | 16078500239 | 99d9afc0aeade2e62060da1319e4371113456f5b378b87020b139e4ea038d8de |
| 47859470736 | 16077096988 | 8f41b751804d999a39459d0576a8698c49a28172a04139709181dc93df8d4045 |

All ZIP hashes match the frozen recovery index. Deterministic gzip with mtime=0 reproduced the expected compressed hashes. Re-download only these exact artifact IDs if the files from the prior execution container are unavailable and artifacts remain retained.

## Seven exact payloads to persist

1. Shared legacy contract detail, original SHA-256 `9c9e2b56503d827eb04e71db8aac9e6c3fd1f6ebb5a96a58ef5254232a7bd1f8`, compressed SHA-256 `3098c2d9716745e9caaebd0ce0db347f1c8288ad6c86ff05fbfc078678887618`, path `data/mexc/universe_snapshot_recovery/raw/contract_detail/9c9e2b56503d827eb04e71db8aac9e6c3fd1f6ebb5a96a58ef5254232a7bd1f8.json.gz`.
2. Distinct 155258Z contract detail, original SHA-256 `f28028b4bc5918e285618ab90fb241a26ab741f70e5df5283b91dec3eb46f07c`, compressed SHA-256 `38514c3c53ec981a8e69d3fb3467be071abf30f418fa8b8d323ed9ace81cc9f7`, path `data/mexc/universe_snapshot_recovery/raw/contract_detail/f28028b4bc5918e285618ab90fb241a26ab741f70e5df5283b91dec3eb46f07c.json.gz`.
3. Server-time 154449Z, compressed SHA-256 `34f5ec30db6a1300fdd05a176b8ffa36b917316448426048f404f499b776c75e`, path `data/mexc/universe_snapshot_recovery/raw/server_time/20261207T154449Z.json.gz`.
4. Server-time 154717Z, compressed SHA-256 `7ba3dafcc3c2ced03ab5c97c691a9738c6e69f05444f2726aa4134759565f39b`, path `data/mexc/universe_snapshot_recovery/raw/server_time/20261207T154717Z.json.gz`.
5. Server-time 154959Z, compressed SHA-256 `9cd53738afbfec16b3f30608112bce968309f6655ca721eef8108ed45a1d3ca5`, path `data/mexc/universe_snapshot_recovery/raw/server_time/20261207T154959Z.json.gz`.
6. Server-time 155258Z, compressed SHA-256 `99ade350613de11d6844a0828d104fd6ebb6d44c6a6627135bba6264da27a7d6`, path `data/mexc/universe_snapshot_recovery/raw/server_time/20261207T155258Z.json.gz`.
7. Exact compressed 155258Z snapshot, SHA-256 `ba4b303cb2c8ea3c32bfbc1bdecaf5294421fd1b8ed6523235c715bb65da7886`, path `data/mexc/universe_snapshot_recovery/artifact_only_snapshot/20261207T155258Z/catalogue_snapshot.jsonl.gz`.

## Required implementation and verification

1. Reconcile current main and the recovery index before writing. Confirm each target path is absent or already byte-identical; never overwrite a conflicting file.
2. Persist the seven payloads as raw binary bytes with normal Git object storage. Do not modify the three original legacy snapshots, their manifests, the four existing artifact records, or the two read-only path-correction overlays.
3. Add a deterministic verifier that checks all seven compressed SHA-256 values, decompresses and validates each payload, checks raw-to-normalized identity and the 1,184 unique symbol rows, and verifies the 155258Z snapshot remains artifact-only.
4. Add tests for content-addressed shared payload reuse, deterministic gzip metadata, missing/corrupt payload failure, and prohibition on adding 155258Z to the committed ledger.
5. Re-run the verifier/tests from a clean checkout and confirm the exact binary paths exist on main with the expected content hashes.
6. Only after all seven payloads are durably committed and clean-checkout verification passes, set `payloads_persisted_in_repository=true`, `persistence_status=PASS`, and `evidence_persistence=PASS` in the recovery index. Keep `155258Z` status `CAPTURED_BUT_NOT_COMMITTED`; do not append it to the ledger.
7. Update the recovery report, README's recovery status and issues #77/#78 only after the above acceptance checks pass. If a binary-capable route is unavailable, do not falsely mark persistence complete; leave the issues open and record the precise blocker.

## Already completed schedule audit — do not repeat

December 10 schedule run #48568558377 (run 47) was observed and succeeded. Artifact 16414984069 had ZIP SHA-256 `2d86defa54c02f25ddd0d042fcdbe117327c0496c38398e9a898ca7a309b3fb7`. Snapshot `20261210T143022Z` and manifest are both present on main, exact artifact bytes independently match Git blob IDs, and both are attributable to append-only commit `656641fa14a5362821aca199839032e1a2bc0ccb`. Full details are in the linked session report.

## Boundaries

No MEXC or other-venue requests, workflow edits/dispatches, schedule changes, new workflows, future capture, strategy/forecast outcomes, paper/mock trading, live orders, capital deployment, credentials or external automation changes. Do not alter the separate ChatGPT wake-up schedule. Preserve source acceptance and historical-universe acceptance as `NOT_ESTABLISHED`.

**Close criteria:** seven binary payloads durably committed and clean-checkout verified; deterministic tests pass; recovery index and report updated truthfully; issues #77 and #78 closed only after the exact checks pass.
