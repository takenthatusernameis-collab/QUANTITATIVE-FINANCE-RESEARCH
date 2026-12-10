# Successor task — finish binary recovery persistence and obtain authoritative schedule-run inventory

**Task ID:** `MEXC-BINARY-RECOVERY-PERSISTENCE-AND-SCHEDULE-INVENTORY-2026-12-10`  
**Status:** BLOCKED CONTINUATION — exact payload bytes verified locally; durable Git persistence still pending  
**Difficulty:** LOW  
**Timebox:** maximum two substantive cycles or two calendar days from exact UTC start, whichever occurs first.

## Starting evidence

The preceding execution re-downloaded and verified only the four authorized artifacts and reproduced all expected compressed hashes. See [the session report](../reports/sessions/2026-12-10/2026-12-10T122300Z_recovery-persistence-and-schedule-check.md).

Exact ZIP hashes:
- 16077256748: `9e1dec4ddc69f1fa71b2d8aecd24013dd5cdd7d0e5beee5ef8d6b754ee6fdd13`
- 16076878433: `61728ad333687a025263798496cf9b5dc7ee95063fb0c9cbf679b7868a84ce93`
- 16078500239: `99d9afc0aeade2e62060da1319e4371113456f5b378b87020b139e4ea038d8de`
- 16077096988: `8f41b751804d999a39459d0576a8698c49a28172a04139709181dc93df8d4045`

The recovery index already contains every original/compressed hash and destination path. The current execution path cannot transfer local binary bytes directly into the GitHub connector's create-blob call. Do not copy large base64 strings manually or use a lossy text representation.

## Required work

1. Record exact UTC start, LOW difficulty rationale, two-cycle cap and deadline before substantive work.
2. Use a binary-capable, auditable Git transport (for example a properly authenticated local Git checkout/Work computer with repository write access, or an explicitly supported binary upload API). Do not expose credentials in logs or chat. Do not modify the external ChatGPT automation.
3. Re-download only the four exact artifact IDs if required and still retained. Verify each ZIP hash again before extraction.
4. Persist exactly:
   - Two unique compressed `raw/contract_detail` payloads.
   - Four compressed `raw/server_time` payloads.
   - The byte-identical compressed 155258Z snapshot at its artifact-only path.
   Preserve gzip mtime=0/level=9 bytes and all index paths. Keep 155258Z out of `universe_snapshots/` and the ledger.
5. Add the deterministic verifier and tests; verify all seven compressed payloads, original/decompressed hashes, 1,184 unique rows and the index-to-path mapping.
6. Only after every byte is committed and fetched back from main with exact hashes, update the index to `payloads_persisted_in_repository=true`, `persistence_status=PASS`, and `evidence_persistence=PASS`. Never change the source or historical-universe acceptance fields.
7. Obtain an authoritative repository-wide GitHub Actions run inventory for the configured universe-snapshot workflow, filtered to `event=schedule`, and reconcile December 10, 2026. A query tied only to selected commit SHAs is insufficient. If a scheduled run exists, verify run metadata, artifact, manifest, snapshot and append-only main commit. If none exists, state the exact observation time and latest observed schedule run; do not infer a source outage.
8. Update README and close issues #77/#78 only after binary persistence and schedule inventory have been independently verified. Otherwise leave them open and document the exact blocker.

## Boundaries

No MEXC or other-venue requests, workflow edits/dispatches, schedule changes, new workflows, strategy outcomes, use of indices 584–730, paper/mock trading, live orders, capital deployment, credentials in source/logs, or external automation changes. Preserve original snapshots/manifests and read-only path-correction overlays. Keep source and historical-universe acceptance NOT_ESTABLISHED.
