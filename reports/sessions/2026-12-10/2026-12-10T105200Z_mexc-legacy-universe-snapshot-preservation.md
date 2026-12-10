# MEXC legacy universe-snapshot evidence preservation

**Task:** `MEXC-LEGACY-UNIVERSE-SNAPSHOT-PRESERVATION-2026-12-10`  
**Exact UTC start:** 2026-12-10T10:52:00Z  
**Difficulty/timebox:** LOW; maximum two substantive cycles or two calendar days, whichever occurs first  
**Disposition:** PARTIAL — all four exact retained artifacts recovered and independently verified offline; durable binary payload commit remains outstanding.

## Executive result

Downloaded and verified only the four artifact IDs frozen in issue #77. Three artifacts supplement existing committed legacy snapshots that omitted `raw_fields`; the fourth preserves a captured-but-not-committed observation without adding it to the ledger. All four artifact ZIPs, embedded manifests, coverage records, raw response hashes, server-time hashes, snapshot hashes, row counts, symbol uniqueness and raw-to-normalized identity mappings passed. The compressed recovery payloads and verifier passed locally, but the binary payloads were not committed to `main` in this run; the repository index explicitly marks persistence PARTIAL.

## Exact artifact recovery

| Snapshot | Run / artifact | Status | Records | Raw contract SHA-256 |
|---|---|---|---:|---|
| `20261207T154449Z` | 47857788500 / 16077256748 | Existing committed snapshot supplemented | 1,184 | `9c9e2b56503d827eb04e71db8aac9e6c3fd1f6ebb5a96a58ef5254232a7bd1f8` |
| `20261207T154717Z` | 47858319008 / 16076878433 | Existing committed snapshot supplemented | 1,184 | `9c9e2b56503d827eb04e71db8aac9e6c3fd1f6ebb5a96a58ef5254232a7bd1f8` |
| `20261207T154959Z` | 47858858426 / 16078500239 | Existing committed snapshot supplemented | 1,184 | `9c9e2b56503d827eb04e71db8aac9e6c3fd1f6ebb5a96a58ef5254232a7bd1f8` |
| `20261207T155258Z` | 47859470736 / 16077096988 | **CAPTURED_BUT_NOT_COMMITTED** | 1,184 | `f28028b4bc5918e285618ab90fb241a26ab741f70e5df5283b91dec3eb46f07c` |

All four artifact ZIPs were downloadable at execution. Their ZIP SHA-256 values and the original embedded manifest/coverage hashes are in the [recovery index](../../data/mexc/universe_snapshot_recovery/RECOVERY_INDEX.json).

The first three captures share the exact same raw `contract_detail.json` bytes, so the 2,306,621-byte response is stored once by content hash and referenced by all three recovery records. The fourth response is distinct (2,306,622 bytes). All four 46-byte `server_time.json` responses are retained individually in the locally generated supplement. Raw payloads were gzip-compressed deterministically (fixed MTIME=0, no embedded filename).

## Integrity checks

For each artifact:

- Embedded `manifest.json` and `coverage.json` parsed successfully.
- Snapshot ID, observed UTC timestamp and source commit agree between manifest and snapshot header.
- Raw `contract_detail.json` SHA-256 matches the manifest and snapshot header's `catalogue_response_sha256`.
- Raw `server_time.json` SHA-256 matches the manifest; its epoch milliseconds agree with the snapshot header's second-resolution UTC server time.
- Snapshot stored byte count and SHA-256 match the embedded manifest. For the `.jsonl.gz` artifact, both stored gzip bytes and decompressed JSONL bytes are recorded.
- Exactly 1,184 instrument rows and 1,184 unique symbols are present; raw and normalized symbol sets match.
- Every normalized identity field is checked against its raw source field. `openingTime=0` is normalized to null, as in the acquisition serializer.
- The three legacy committed snapshots have zero `raw_fields` rows; the artifact-only `155258Z` snapshot preserves all 1,184 raw rows.

The artifact-only snapshot is retained byte-for-byte in the locally generated supplement, but its status remains `CAPTURED_BUT_NOT_COMMITTED`; it is not inserted into the 29-entry committed ledger and is not described as a scheduled observation.

## Append-only overlays

The [path-correction overlays](../../data/mexc/universe_snapshot_recovery/PATH_CORRECTION_OVERLAYS.json) record exactly two corrections:

- `154449Z`: manifest says `catalogue_snapshot.json`; actual committed snapshot is `data/mexc/universe_snapshots/20261207T154449Z.jsonl`.
- `154717Z`: manifest says `catalogue_snapshot.json`; actual committed snapshot is `data/mexc/universe_snapshots/20261207T154717Z.jsonl`.

The original manifests and snapshot files remain unchanged. `154959Z` has no path mismatch and needs no overlay.

## Reproducibility and tests

Seven deterministic offline tests passed locally against a fixture assembled from the exact four downloaded artifacts and the three corresponding committed snapshot bytes. They cover exact scope, compressed/original hashes, deterministic gzip regeneration, raw-to-normalized field mapping, symbol counts/uniqueness, committed-versus-artifact-only disposition and path overlays. These test sources and payload bytes were not committed because the binary payload persistence step remains outstanding; no GitHub-hosted CI success is claimed.

## Acceptance

| Axis | Status |
|---|---|
| Four exact artifact recoveries | PASS |
| Artifact ZIP / manifest / coverage verification | PASS |
| Raw contract and server-time evidence integrity | PASS locally |
| Snapshot hash, row count and symbol uniqueness | PASS |
| Raw-to-normalized identity mapping | PASS |
| Deterministic gzip/idempotent regeneration | PASS locally |
| Read-only path correction overlays | Prepared |
| Artifact-only capture kept out of committed ledger | PASS |
| Durable compressed payload persistence | **PARTIAL — not committed to main** |
| Source acceptance | `NOT_ESTABLISHED` |
| Historical-universe acceptance | `NOT_ESTABLISHED` |

No MEXC or alternate-venue requests, workflow edits/dispatches, schedule changes, strategy outcomes, paper/mock trading, live orders, capital deployment, credentials or external automation changes occurred. Candle indices 584–730 were not accessed.

Issue #77 remains open. The next agent must re-download only these four exact artifact IDs while retained, commit the two unique raw contract-detail gzip files, four server-time gzip files and byte-identical `155258Z` snapshot, then commit/run the verifier and tests. The same successor should perform the bounded read-only December 10 schedule check in issue #78.
