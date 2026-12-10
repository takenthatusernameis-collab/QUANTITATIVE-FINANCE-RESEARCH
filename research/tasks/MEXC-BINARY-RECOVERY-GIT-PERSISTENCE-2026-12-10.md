# Successor task — persist the already-verified legacy MEXC recovery payloads through a binary-capable Git transport

**Task ID:** `MEXC-BINARY-RECOVERY-GIT-PERSISTENCE-2026-12-10`  
**Status:** BLOCKED — all source bytes and expected hashes are verified; only durable Git persistence remains  
**Difficulty:** LOW  
**Start:** 2026-12-10T13:11:30Z  
**Deadline:** 2026-12-12T13:11:30Z (earlier of two substantive cycles or two calendar days)

## Starting evidence

The prior task independently re-downloaded and verified the four exact authorized Actions artifacts and reconstructed all seven expected compressed payload hashes. It also completed the repository-wide scheduled-run inventory for workflow ID `444352369`. See [the 13:11Z session report](../reports/sessions/2026-12-10/2026-12-10T131100Z_binary-persistence-block-and-schedule-inventory.md).

The four ZIP SHA-256 values are:
- Artifact 16077256748: `9e1dec4ddc69f1fa71b2d8aecd24013dd5cdd7d0e5beee5ef8d6b754ee6fdd13`
- Artifact 16076878433: `61728ad333687a025263798496cf9b5dc7ee95063fb0c9cbf679b7868a84ce93`
- Artifact 16078500239: `99d9afc0aeade2e62060da1319e4371113456f5b378b87020b139e4ea038d8de`
- Artifact 16077096988: `8f41b751804d999a39459d0576a8698c49a28172a04139709181dc93df8d4045`

All four are still within their recorded retention windows at task creation. Re-download only these exact artifact IDs if necessary; do not broaden acquisition.

## Exact binary payloads to persist

Use gzip level 9 and mtime 0; the expected compressed hashes below are byte-exact. Persist exactly seven files:

| Payload | Destination | Bytes | SHA-256 |
|---|---|---:|---|
| Shared raw contract detail (artifacts 154449Z/154717Z/154959Z) | `data/mexc/universe_snapshot_recovery/raw/contract_detail/9c9e2b56503d827eb04e71db8aac9e6c3fd1f6ebb5a96a58ef5254232a7bd1f8.json.gz` | 162,877 | `3098c2d9716745e9caaebd0ce0db347f1c8288ad6c86ff05fbfc078678887618` |
| Raw contract detail (155258Z) | `data/mexc/universe_snapshot_recovery/raw/contract_detail/f28028b4bc5918e285618ab90fb241a26ab741f70e5df5283b91dec3eb46f07c.json.gz` | 162,843 | `38514c3c53ec981a8e69d3fb3467be071abf30f418fa8b8d323ed9ace81cc9f7` |
| Server time 154449Z | `data/mexc/universe_snapshot_recovery/raw/server_time/20261207T154449Z.json.gz` | 66 | `34f5ec30db6a1300fdd05a176b8ffa36b917316448426048f404f499b776c75e` |
| Server time 154717Z | `data/mexc/universe_snapshot_recovery/raw/server_time/20261207T154717Z.json.gz` | 66 | `7ba3dafcc3c2ced03ab5c97c691a9738c6e69f05444f2726aa4134759565f39b` |
| Server time 154959Z | `data/mexc/universe_snapshot_recovery/raw/server_time/20261207T154959Z.json.gz` | 66 | `9cd53738afbfec16b3f30608112bce968309f6655ca721eef8108ed45a1d3ca5` |
| Server time 155258Z | `data/mexc/universe_snapshot_recovery/raw/server_time/20261207T155258Z.json.gz` | 66 | `99ade350613de11d6844a0828d104fd6ebb6d44c6a6627135bba6264da27a7d6` |
| Artifact-only snapshot 155258Z | `data/mexc/universe_snapshot_recovery/artifact_only_snapshot/20261207T155258Z/catalogue_snapshot.jsonl.gz` | 209,244 | `ba4b303cb2c8ea3c32bfbc1bdecaf5294421fd1b8ed6523235c715bb65da7886` |

The 155258Z snapshot is artifact-only evidence. **Never add it to `data/mexc/universe_snapshots/` or the committed ledger.** Do not rewrite any original snapshot or manifest.

## Required execution method

1. Obtain a binary-capable, auditable Git transport: e.g. an authenticated local Git checkout through an explicitly authorized GitHub-capable Work/desktop environment, or a supported binary upload API that writes Git blobs without manually copying base64 through chat.
2. Do not expose credentials in source, command output, logs, reports or conversation.
3. Do not use lossy text conversion, manual base64 transcription, or create text placeholders in place of binary payloads.
4. Commit the seven files append-only. Fetch every committed file back from `main` and verify byte count, compressed SHA-256, decompressed SHA-256, and expected raw source hash.
5. Add/run a deterministic verifier and tests. Verify the recovery index maps each payload to the exact destination and source artifact.
6. Only after every byte is fetched back from `main` and matches, update `RECOVERY_INDEX.json` to `payloads_persisted_in_repository=true`, `persistence_status=PASS`, and `evidence_persistence=PASS`. Preserve `source_acceptance=NOT_ESTABLISHED` and `historical_universe_acceptance=NOT_ESTABLISHED`.
7. Update README and close issues #77, #78 and #79 only after independent verification of all persisted bytes. If binary-capable transport remains unavailable, leave all acceptance fields PARTIAL/NOT_ESTABLISHED, keep the issues open, and document the exact blocker. Do not manufacture completion.

## Already-completed schedule inventory — do not repeat unnecessarily

The repository-wide Actions view `/actions/runs?event=schedule` returned 13 scheduled runs in total. Filtering by workflow ID `444352369` yielded exactly two:
- Run #33, ID `48044870059`, 2026-12-08T10:57:01Z, success; artifact `16159003927`.
- Run #46, ID `48291296301`, 2026-12-09T11:25:54Z, success; artifact `16277575914`.

No December 10 scheduled run for this workflow was present in the complete returned schedule-event inventory as observed at 2026-12-10T13:11:27Z. The Dec 9 artifact was independently downloaded and checked: ZIP SHA-256 `e909a92c0b31613f8920f30971b37e418f47110184afccf4c49acafd022b9caf`; manifest snapshot ID `20261209T112609Z`; 1,183 instrument records plus one header; snapshot SHA-256 `e816423d10fe4506b243bbb0a2129e4c430f62241903bfe1cfee712410728c01`; raw contract and server-time hashes matched the manifest. Append-only commit: [d29b2db](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/d29b2dbd88519859c12b46ef517e58ded054e6b6).

Do not edit or dispatch the schedule workflow. The inventory establishes observed scheduled-run history, not a cause for the absence of a Dec 10 run.

## Boundaries

No MEXC or other-venue requests, workflow edits/dispatches, schedule changes, new workflows, strategy outcomes, use of candle indices 584–730, paper/mock trading, live orders, capital deployment, credentials in source/logs, or external automation changes. Preserve source and historical-universe acceptance as `NOT_ESTABLISHED`.
