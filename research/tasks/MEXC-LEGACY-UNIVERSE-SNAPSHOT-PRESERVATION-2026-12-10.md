Issue: [#77](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/77)

# Successor task — preserve legacy MEXC universe-snapshot evidence

**Task ID:** `MEXC-LEGACY-UNIVERSE-SNAPSHOT-PRESERVATION-2026-12-10`  
**Status:** READY — offline evidence preservation only  
**Difficulty:** LOW  
**Timebox:** maximum 2 substantive cycles or 2 calendar days from exact UTC execution start, whichever occurs first.

## Objective

Preserve the exact raw MEXC catalogue responses for three committed legacy snapshots whose normalized records omit `raw_fields`, plus one captured snapshot that was uploaded as an Actions artifact but never committed. Do this without rewriting existing append-only snapshot files or manifests and without making new MEXC requests.

The audit found:
- Committed snapshots `20261207T154449Z`, `20261207T154717Z` and `20261207T154959Z` each contain 1,184 normalized instrument records but omit `raw_fields` on all 1,184 records.
- Two of those manifests (`154449Z`, `154717Z`) incorrectly name `catalogue_snapshot.json`; the actual committed/artifact file is `catalogue_snapshot.jsonl`.
- Run `47859470736` captured snapshot `20261207T155258Z` (1,184 records), uploaded artifact `16077096988`, but failed before commit because the persistence step expected `catalogue_snapshot.jsonl` while the artifact contained `catalogue_snapshot.jsonl.gz`.

All four artifacts were unexpired at the 2026-12-10 audit. Their exact IDs are frozen below; do not search for substitutes.

## Exact recovery inputs

| Snapshot | Workflow run | Artifact ID | Recovery reason |
|---|---:|---:|---|
| `20261207T154449Z` | 47857788500 | 16077256748 | No raw_fields; manifest path mismatch |
| `20261207T154717Z` | 47858319008 | 16076878433 | No raw_fields; manifest path mismatch |
| `20261207T154959Z` | 47858858426 | 16078500239 | No raw_fields |
| `20261207T155258Z` | 47859470736 | 16077096988 | Captured artifact not committed |

## Required work

1. Reconcile current `main`, the audit report and machine-readable inventory before recovery.
2. Download only the four exact existing workflow artifacts above. No market-data requests or workflow dispatches.
3. For each artifact, verify the embedded manifest, snapshot ID/time, raw `contract_detail.json` SHA-256, `server_time.json` SHA-256, normalized snapshot SHA-256, raw response/header hash linkage, symbol uniqueness and raw/normalized identity mapping. Preserve the observed rule that raw `openingTime=0` is normalized to null; do not misclassify it as an identity error.
4. Create an append-only recovery supplement under `data/mexc/universe_snapshot_recovery/`. Store compressed raw contract-detail and server-time responses with a deterministic recovery manifest containing original run/artifact IDs, snapshot ID, observed time, source commit, original hashes, compressed hashes, actual snapshot filename and explicit reason for recovery.
5. For `154449Z` and `154717Z`, record the actual `.jsonl` path as a correction overlay. Do not edit the historical manifest or rename/rewrite the original snapshot.
6. For `155258Z`, label the record `CAPTURED_BUT_NOT_COMMITTED`; do not silently insert it into the committed snapshot ledger or describe it as a scheduled daily observation.
7. Add deterministic offline tests for recovery-manifest integrity, exact source hashes, symbol/record counts, idempotent output, path-correction overlays and unpersisted-capture status.
8. Update the canonical README with the recovery result and preserve `source_acceptance` and `historical_universe_acceptance` as `NOT_ESTABLISHED`.

## Boundaries

No MEXC or other-venue requests, new data acquisition, workflow edits, workflow dispatches, schedule changes, new workflows, access-control changes, credentials, future capture, paper/mock trading, live orders, capital deployment or external automation changes. Do not alter the original 29 committed snapshots/manifests. Do not access candle indices 584–730 or calculate strategy outcomes.

## Completion standard

The recovery supplement must be reproducible from the four exact artifacts and independently verify every referenced hash. Preserve the original append-only evidence and clearly separate the 29 committed snapshots from the one artifact-only capture. If any artifact is missing or expired, stop that item as unrecoverable from the specified source; do not substitute a different acquisition.

## Handoff

Commit the recovery supplement, tests, machine-readable recovery index and concise report. Close this task with separate statuses for recovery execution, evidence persistence, source acceptance and historical-universe acceptance. Any future schedule-reliability improvement requires a separate owner-reviewed task; this assignment does not authorize workflow changes.


## Frozen execution record — 2026-12-10

- Exact UTC start: 2026-12-10T10:52:00Z.
- Difficulty: LOW; maximum two substantive cycles or two calendar days, whichever occurs first.
- Hard implementation/final handoff deadline: 2026-12-12T10:52:00Z.
- Exact four artifact IDs and source workflow runs remain those in the table above.
- Scope remains offline evidence preservation only. No new market-data requests, workflow changes/dispatches, strategy outcomes or schedule changes.
- Recovery outputs must be deterministic and append-only. Preserve source/historical-universe acceptance as NOT_ESTABLISHED.


## Execution record — 2026-12-10

**Exact start:** 2026-12-10T10:52:00Z  
**Difficulty/timebox:** LOW; maximum two substantive cycles or two calendar days, whichever occurs first.  
**Disposition:** PARTIAL — exact artifacts downloaded and verified, but durable binary payload persistence remains outstanding.

- All four exact workflow artifacts were downloaded; ZIP, manifest, coverage, raw response, server-time and snapshot hashes passed.
- All four contain 1,184 unique symbols; raw/normalized identity mapping passed, including `openingTime=0 -> null`.
- Three legacy committed snapshots have zero `raw_fields`; the 155258Z artifact-only capture has 1,184 raw_fields and remains outside the committed ledger.
- Two read-only path-correction overlays were prepared; no original snapshot or manifest was modified.
- Seven deterministic tests passed locally against exact artifact-derived fixtures.
- The compressed raw payloads and artifact-only snapshot were generated locally but not durably committed to `main`. The recovery index marks this explicitly as PARTIAL; do not close this task until those binary bytes are committed and verified.

See [the recovery report](../../reports/sessions/2026-12-10/2026-12-10T105200Z_mexc-legacy-universe-snapshot-preservation.md), [recovery index](../../data/mexc/universe_snapshot_recovery/RECOVERY_INDEX.json), and [successor issue #78](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/78). Source and historical-universe acceptance remain NOT_ESTABLISHED.
