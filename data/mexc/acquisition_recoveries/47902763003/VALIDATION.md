# MEXC historical recovery validation — run 47902763003

**Audit date:** 2026-12-07  
**Recovery run:** [47902763003](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/47902763003)  
**Job:** `recover` / `146919801258`  
**Parent run:** [47891620454](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/47891620454)  
**Parent artifact:** `16093330893`  
**Parent artifact SHA-256:** `43a936f03b584f1a3ae1fedd1fcf4552f43a8930d125fd11bbb354806de837ca`  
**Consumed marker commit:** `d3f4b3cddd4cc950fdb1668e563d4b9b9fab4542`

## Execution result

Execution is **PARTIAL**. The pre-request authorization path succeeded: owner authorization was revalidated, deterministic tests passed, the exact parent collector SHA was verified, the parent artifact ZIP SHA matched, parent catalogue/coverage validation passed, the consumed marker was committed, and the one-time control issue was closed before recovery requests began.

The market-data recovery processed all 1,184 pinned perpetual records. It reused only the 605 fully validated prior candle sources and 605 fully validated prior funding sources. It then acquired the other missing/invalid per-source history. The data job returned nonzero because two candle responses failed strict OHLC validation. This is a genuine per-symbol data validation failure, not a workflow startup failure.

## Artifact and integrity

- Artifact ID: `16097339015`
- Name: `mexc-historical-recovery-47902763003`
- Size: 30,192,876 bytes
- SHA-256: `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`
- Expiry: 2027-01-06 19:51:26 UTC
- [Download / inspect the Actions artifact](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/47902763003/artifacts/16097339015)

Independent ZIP audit passed:
- Archive integrity: valid; no corrupt ZIP member; 2,376 entries.
- Coverage: exactly 1,184 rows and 1,184 unique symbols.
- Candle files: all 1,182 present files parsed; SHA-256 and declared row counts matched; timestamps were unique and strictly increasing; OHLC bounds passed.
- Funding files: all 1,184 files parsed; SHA-256 and declared row counts matched; settlement timestamps were unique and strictly increasing.
- Actual rows: 618,362 candles and 1,810,142 funding records.
- Request log: 1,502 `request_attempt` events and two distinct `validation_failure` events. Manifest `requests_logged` is 1,502. A known successful-retry logging defect means earlier failed attempts followed by a successful retry may be absent from this artifact's JSONL; the collector has now been fixed for future runs.

Verified compact-file hashes:
- `manifest.json`: `dd7a81d5c30b958365487774faf03f194a47aa3175448e00ed80a409278845af`
- `coverage.csv`: `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f`
- `coverage.json`: `2aa675c06b6ab9ec93056cbe99e5f65792bd94b0ad4d87f1259db798089d2bb2`
- `source_requests.jsonl`: `8c520f394a84461e77cfef78b255aaf637c7ed76493e493568277007d3a5b8fb`
- `catalogue_snapshot_manifest.json`: `343faa6e4f5cc1f534f2bcf686ed3f4bbed4e380fa0c0c4a12aaa4b7ef26fae0`

The recovery workflow uploaded the artifact, but its final compact-evidence commit step failed. Therefore the raw time-series bundle and compact acquisition files remain **artifact-only** at this checkpoint; the report itself is committed to this directory. Do not say that the recovery evidence bundle was persisted to its intended `data/mexc/acquisition_recoveries/47902763003/` path yet.

## Per-source coverage

| Measure | Verified result |
|---|---:|
| Catalogue perpetuals | 1,184 |
| Combined execution complete | 1,182 |
| Combined partial source failure | 2 |
| Candle sources complete (605 reused + 577 acquired) | 1,182 |
| Candle sources failed | 2 |
| Funding sources complete (605 reused + 579 acquired) | 1,184 |
| Funding row-count reconciliation PASS | 1,184 |
| Funding duplicate rows | 0 |
| Internal candle gaps | 22 symbols |
| Leading gaps after known opening | 55 symbols |
| No candle rows | 11 symbols |

The two candle failures were:
- `ANTHROPIC_USDT`: inconsistent candle high; funding source completed (1,240 rows).
- `SNDKSTOCK_USDT`: inconsistent candle high; funding source completed (788 rows).

Raw validation-failure captures were retained in the uploaded artifact. These errors were not silently repaired or discarded. Candle failures did not block funding acquisition for either contract.

### Manifest metric correction

The recovery manifest reports `funding_history_all_pages_reconciled=false`. Inspection of the collector found that this field was incorrectly calculated as `len(failed) == 0`, where `failed` combines candle and funding failures. The per-symbol coverage evidence instead shows 1,184/1,184 funding rows with `funding_count_reconciliation=PASS`, complete funding source status, and a funding file; the two failed symbols are candle-only failures. Thus the manifest boolean is a metric-calculation defect, not evidence of funding-page mismatches.

Future manifests now calculate funding reconciliation independently from candle outcomes and report reconciled-symbol and failed-symbol counts. The original immutable recovery artifact has not been rewritten.

## Workflow persistence defect and repair

The compact-evidence persistence step failed with `MARKER: unbound variable`. Each Actions `run:` step starts a fresh shell; the marker variable set in the earlier consume step was not available. The step also incorrectly rejected the marker's expected presence.

The workflow has been repaired to:
- define the marker path in the persistence step;
- verify the consumed marker's state, parent run and current recovery run ID;
- accept the consumed marker as the at-most-once lock;
- treat an already committed matching evidence manifest idempotently; and
- retry only fast-forward/rebase evidence publication, never market-data acquisition.

## Source and universe disposition

- Execution: `PARTIAL`
- Evidence persistence: `ARTIFACT_ONLY` (compact report committed; full metadata/time-series bundle still in the 30-day artifact)
- Source acceptance: `NOT_ESTABLISHED`
- Historical-universe acceptance: `NOT_ESTABLISHED`

Reasons include two failed candle sources, remaining candle coverage gaps, lack of independent exhaustiveness proof for the one-response current catalogue, incomplete dated historical delisting/listing evidence before the snapshot ledger, 297 catalogue records without opening time, and absent funding publication/availability timestamps. A settlement event timestamp is not an availability timestamp. No strategy backtest is authorized by this result.

## Code repairs since recovery

- Retry provenance now writes every new request-log attempt on both success and failure exactly once, with a returned-metadata fallback for simple clients without a request log. Regression tests cover failed-then-successful retry ordering and the fallback.
- The recovery workflow persistence step now defines and validates its consumed marker in the new shell and is idempotent on a matching existing manifest.
- Funding page reconciliation is now computed independently of candle status. Regression coverage verifies a candle-only failure does not invalidate a fully reconciled funding history.

The recovery run used the collector revision checked out at its start. These code changes do not retroactively alter the already uploaded artifact or its historical provenance.
