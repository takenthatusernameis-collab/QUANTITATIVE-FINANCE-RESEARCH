# MEXC universe-ledger continuity audit

**Task:** `MEXC-UNIVERSE-LEDGER-CONTINUITY-AUDIT-2026-12-10`  
**Observed:** 2026-12-10 07:15–07:21 UTC (pre-execution wait included)  
**Actual audit start:** 2026-12-10T07:21:38Z  
**Disposition:** Ledger continuity is intermittent; committed snapshot evidence reconciled with four preservation defects identified. Source and historical-universe acceptance remain `NOT_ESTABLISHED`.

## Executive finding

The configured daily ledger did **not** produce a daily history during the observed period. The current main branch contains **29 committed snapshots and 29 manifests**, spread across three dates: 20 on December 7, eight on December 8, and one on December 9. Two of the 29 workflow successes were scheduled runs; the other 27 were push-triggered runs, often clustered within minutes. A further capture was successfully uploaded as an artifact but was not committed because the persistence step referenced the wrong filename.

The workflow cron is `17 0 * * *` (00:17 UTC). The only observed scheduled runs were December 8 and 9, both successful but delayed by approximately 10 hours 40 minutes and 11 hours 9 minutes respectively. No December 10 scheduled run had appeared by 07:21:38 UTC; the UTC day was not yet complete, so this is not classified as a full-day miss.

## Preparation and execution

The requested terminal wait was completed in 38 repeated 10-second increments: 6 minutes 33 seconds from 07:15:05 to 07:21:38 UTC. The evidence plan was refined before the read-only audit began.

The audit reconciled the current README, the complete point-in-time workflow, the current recursive Git tree, all snapshot manifests and artifacts, commit history, and the available workflow-run metadata. It used existing GitHub Actions artifacts and committed files only. No MEXC request, workflow dispatch, workflow edit or strategy outcome calculation occurred.

## Snapshot and commit inventory

- 29 snapshot files, 29 manifests and 29 append commits are present.
- All 29 append commits use the expected `data: append MEXC universe snapshot <id>` message and map one-to-one to 29 successful workflow runs.
- The committed counts are 1,184 instruments in all 20 December 7 snapshots, 1,180 in all eight December 8 snapshots, and 1,183 in the December 9 snapshot.
- The committed observation window runs from 2026-12-07T15:42:25Z to 2026-12-09T11:26:09Z. There is a 14h49m46s gap from the last December 7 snapshot to the first December 8 snapshot, then a 23h45m gap from the last December 8 snapshot to the December 9 snapshot.
- The full row-level inventory, including snapshot file and raw-catalogue hashes, artifact IDs, workflow runs and append commit SHAs, is in [the machine-readable inventory](2026-12-10T072200Z_mexc-universe-ledger-snapshot-inventory.json).

### Content verification

All 29 retained successful-run artifacts were downloaded while still unexpired and independently decoded. For every committed snapshot:

- Snapshot-file SHA-256 equals the manifest's declared snapshot SHA-256.
- Raw `contract_detail.json` SHA-256 equals the manifest's raw-file SHA-256 and the snapshot header's catalogue-response hash.
- Snapshot ID, observed time and source commit in the header match the manifest.
- Decoded instrument count matches both the manifest and raw catalogue response.
- Symbols are unique; no duplicate instrument records were found.
- Normalized identity/product/state fields match the raw response when the documented normalization `openingTime=0 -> null` is applied.
- Every record is a perpetual (`future_type=1`) and has state `0` / ENABLED. Each snapshot reports 297 missing/invalid opening times.

**Three legacy snapshots do not preserve the original raw record on each normalized row.** The files `154449Z`, `154717Z` and `154959Z` omit `raw_fields` on all 1,184 rows each (3,552 rows total). Their currently retained workflow artifacts still contain the original raw catalogue JSON, but the raw payload itself is not committed in Git and the workflow artifact retention is 30 days.

**Two manifests have a stale snapshot path.** For `154449Z` and `154717Z`, the manifest says `catalogue_snapshot.json` while the actual file is `catalogue_snapshot.jsonl`. The file bytes themselves match the declared SHA-256. The third legacy JSONL snapshot (`154959Z`) has the correct path but still omits `raw_fields`.

The current acquisition code has since been hardened: its serializer embeds the original row under `raw_fields`, writes `catalogue_snapshot.jsonl.gz`, and sets the manifest path from the actual output filename. No current-code defect requiring a workflow edit was found in this audit.

## Crosswalk against acquisition coverage

The 20 December 7 snapshots all have the same 1,184-symbol set, exactly matching the earlier recovery coverage set (run 47902763003). The eight December 8 snapshots all have the same 1,180-symbol set, exactly matching the later acquisition coverage set (run 48133793141).

The transition from the December 7 set to the December 8 set consists of two additions (`BSTOCK_USDT`, `MODSTOCK_USDT`) and six removals (`CARTSTOCK_USDT`, `FTAISTOCK_USDT`, `GPNSTOCK_USDT`, `MTZSTOCK_USDT`, `RRCSTOCK_USDT`, `TSNSTOCK_USDT`). The December 9 snapshot has three additional symbols relative to December 8: `ANUU_USDT`, `STRN_USDT`, `VERONA_USDT`, and no removals. These are point-in-time set differences only; no listing/delisting cause or exact eligibility time is inferred.

## GitHub Actions execution and persistence

The available workflow-run history contains 46 relevant runs:

| Event / outcome | Count |
|---|---:|
| Scheduled success | 2 |
| Push success | 27 |
| Push failure | 17 |
| Manual dispatch | 0 |
| **Total** | **46** |

All 29 successful runs produced an artifact and a matching committed snapshot/manifest pair.

Of the 17 failed push runs:
- 16 failed at the deterministic acquisition-test step, so capture was skipped and no snapshot artifact was produced. A representative log (run 48051945381) shows `test_mexc_application_510_is_logged_and_retried_like_rate_limit` expected only a 60-second sleep but observed both the 60-second retry and approximately 1.5-second client pacing sleep. The job-step evidence confirms all 16 failed at the test step; only the representative traceback was inspected in detail.
- One run, **47859470736**, passed tests and captured a catalogue, uploaded artifact **16077096988**, but failed during persistence. The workflow attempted to copy `catalogue_snapshot.jsonl`; the artifact contained `catalogue_snapshot.jsonl.gz`. The artifact is still available and represents a distinct observation, snapshot ID `20261207T155258Z`, with 1,184 instruments. It is **captured but not committed**, and must not be silently counted as a committed ledger entry.

The workflow uses a daily cron, push triggers on the acquisition script/tests/workflow, `workflow_dispatch`, a non-cancelling concurrency group, a 12-minute job timeout, least-privilege job-level `contents: write`, and an append-only commit to `main`. Raw catalogue files are uploaded as a 30-day Actions artifact; the committed snapshot is the normalized representation.

## Acceptance and limitations

| Axis | Status | Finding |
|---|---|---|
| Committed snapshot/manifest inventory | COMPLETED | 29-to-29 reconciliation |
| Workflow run reconciliation | COMPLETED | 46 runs; 29 persisted; 17 failed |
| Schedule continuity | NOT ESTABLISHED | Only two late scheduled successes; no Dec 10 run observed by audit time |
| Raw record preservation | PARTIAL | 26 snapshots preserve every raw row; three legacy snapshots do not |
| Raw catalogue byte persistence | ARTIFACT-ONLY | 30-day retention; not committed |
| Source acceptance | `NOT_ESTABLISHED` | Catalogue endpoint is a single response without independent exhaustiveness proof |
| Historical-universe acceptance | `NOT_ESTABLISHED` | Snapshots begin Dec 7; earlier history is left-censored and daily continuity is absent |

The current catalogue endpoint does not establish a complete historical listing/delisting archive. Snapshot differences and `openingTime` do not establish exact delisting times. The schedule's configured cron is not proof of daily execution.

## Next action

The next task is to preserve four exact, still-retained artifacts: the three legacy snapshots missing `raw_fields`, and the one artifact-only capture from run 47859470736. It must create an append-only recovery supplement and path-correction overlay without rewriting original snapshots/manifests or changing the workflow. See [the successor task](../../../research/tasks/MEXC-LEGACY-UNIVERSE-SNAPSHOT-PRESERVATION-2026-12-10.md).

No source or historical-universe acceptance status is upgraded. No market-data requests, workflow dispatches/edits, strategy outcomes, paper/live trading or external automation changes occurred.
