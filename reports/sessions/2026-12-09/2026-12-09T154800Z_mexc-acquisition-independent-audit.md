# Session report — completed MEXC historical acquisition audit

**Date:** 2026-12-09  
**Task:** `MEXC-ACQUISITION-RUN-AUDIT-2026-12-08`  
**Disposition:** Acquisition completed successfully; artifact independently integrity-checked; compact evidence already persisted; source and historical-universe acceptance remain NOT_ESTABLISHED.

## Run and authorization identity

- Workflow run: [48133793141](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/48133793141)
- Job: 147716719858
- Attempt: 1
- Trigger event: `issue_comment`
- Branch / triggering SHA: `main` / `39845f89138f63e844fe29a6de420606a4a2a9e3`
- Run conclusion: SUCCESS; completed 2026-12-08 20:23:57 UTC
- Dedicated control issue: [#59](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/59), closed by workflow before first MEXC request
- Consumed marker: `data/mexc/acquisition_dispatches/2021-01-01_2026-12-09.json`; state `CONSUMED_BEFORE_MEXC_REQUESTS`; run ID, issue, triggering SHA and fixed window all match.
- No dispatch, retry, new MEXC request, or marker mutation was performed during this audit.

## Artifact integrity and persistence

- Artifact: [16212166674](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/48133793141)
- Name: `mexc-historical-acquisition-48133793141`
- Size: 30,437,152 bytes
- SHA-256 (GitHub digest and independently computed): `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`
- Expires: 2027-01-07 20:23:48 UTC
- ZIP integrity: PASS; 2,372 unique members, no duplicate member names, no CRC errors.
- Manifest path discovered at archive root: `manifest.json`; catalogue snapshot manifest: `catalogue_snapshot_manifest.json`.
- Compact evidence was already committed under `data/mexc/acquisition_manifests/48133793141/`: `manifest.json`, `coverage.csv`, `coverage.json`, `source_requests.jsonl`. No persistence repair was necessary.
- Artifact manifest SHA-256 checks for coverage CSV and request JSONL pass. Committed file sizes match artifact members. Raw time-series members remain in the bounded-retention artifact, not permanently committed.

## Independent reconciliation

- Requested candle window: 2021-01-01T00:00:00Z inclusive to 2026-12-09T00:00:00Z exclusive.
- Catalogue: 1,180 unique perpetual instruments, all `futureType=1`, all enabled at snapshot; 883 opening times present and 297 missing.
- Catalogue snapshot JSONL has 1,181 lines: one explicit snapshot-header record plus 1,180 instrument records. Coverage has exactly 1,180 unique symbols and reconciles one-to-one with instrument records; no missing or extra instrument.
- Note: the preceding recovery snapshot had 1,184 contracts. This new point-in-time catalogue has 1,180. Do not silently treat the counts as the same universe or infer why the difference arose. The catalogue endpoint is a single response with pagination/exhaustiveness undocumented.
- Daily candle rows: 620,033 across 1,180 per-symbol files. Every file exists, matches its coverage SHA-256, decompresses and parses. Independent checks found no duplicate/out-of-order timestamps, no non-UTC-midnight timestamps, and no OHLC inequality failures in retained rows.
- Candle coverage: 1,180 source retrievals completed; 0 source failures; 2 symbols returned no candle rows; 24 symbols have internal calendar gaps; 55 have leading gaps after known opening; 822 begin at known opening but have unknown trailing status; 277 have returned ranges with request-boundary interpretation unresolved.
- Six malformed candle rows were quarantined without price repair/interpolation: five for ANTHROPIC_USDT and one for SNDKSTOCK_USDT. Both quarantine JSONL hashes and both complete raw-response capture hashes match the manifest/coverage references.
- Funding rows: 1,812,557 across 1,180 files. All files exist and match per-symbol SHA-256; all decompress and parse. Independent checks found all 1,180 row counts equal reported totalCount, all per-symbol reconciliation flags PASS, settlement timestamps strictly increasing and unique, and finite funding rates.
- Request provenance: 3,962 JSONL events = 3,960 `request_attempt` events + 2 `validation_failure` events. This equals manifest `requests_logged=3962`; request JSONL SHA-256 matches manifest.
- Funding histories begin at different times (e.g. BTC/ETH 2025-06-17 16:00 UTC), because the endpoint provides all available pages rather than the candle date window. `settle_time` is event time, not publication/availability time.

## Four independent status axes

| Axis | Status | Reason |
|---|---|---|
| Execution | COMPLETED | Workflow and acquisition job succeeded; 1,180/1,180 coverage rows complete. |
| Evidence integrity | PASS for inspected artifact and compact bundle | Digest, ZIP, member hashes, schemas, row counts, timestamps and key invariants independently checked. |
| Source acceptance | NOT_ESTABLISHED | API response completeness, endpoint semantics, funding publication availability and historical source coverage are not fully established. |
| Historical-universe acceptance | NOT_ESTABLISHED | Current catalogue and forward snapshots do not establish complete historical listings/delistings; left-censoring remains. |

The 15 leading-gap instruments identified in the earlier readiness investigation remain UNRESOLVED; this task did not repeat their classification. The new acquisition also reports 55 leading-gap cases, 24 internal-gap cases and two no-row symbols; these are coverage diagnostics, not automatic instrument exclusions. The 30-day artifact expiry and limited raw-data retention remain material limitations.

## Next action

The acquisition task is complete. Hand off the already admitted offline experiment in [MEXC-DAILY-MAX-LS-2026-12-08.md](../../tasks/MEXC-DAILY-MAX-LS-2026-12-08.md). Its frozen 256-contract survivor cohort is explicitly not a complete historical MEXC universe. Before any outcome calculation, the next agent must reconcile current main, pin input hashes/cohort, and set exact start, implementation deadline and final conclusion deadline under the existing MEDIUM / four-cycle / five-day cap. Do not use the new 1,180-contract acquisition to silently change that experiment's inputs or cohort.

No strategy backtest, paper trading, live orders, capital deployment, future data capture, workflow modification or external automation change occurred in this audit.
