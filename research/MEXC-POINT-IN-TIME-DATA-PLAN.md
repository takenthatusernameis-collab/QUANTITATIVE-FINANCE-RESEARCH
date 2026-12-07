# MEXC point-in-time perpetual universe and historical data pipeline

Status: implementation complete; event-history backfill executed; historical candles/funding acquisition pending; source and historical-universe acceptance NOT_ESTABLISHED
Scope: read-only MEXC public market data; perpetual contracts only  
Canonical branch: `main`

## Objective

Create a reproducible data foundation that preserves point-in-time MEXC perpetual-contract membership observations, downloads available historical daily candles and funding records for every contract exposed by MEXC's current contract catalogue, and reports what is and is not proven. It must not infer a complete historical asset universe from today's surviving contracts.

## Evidence-backed API contract

Official references, reviewed 2026-12-07:

- [MEXC Futures REST contract API](https://mexcdevelop.github.io/apidocs/contract_v1_en/): public market endpoints do not require authentication. `GET /api/v1/contract/detail` returns the contract catalogue as a list; the documented response includes symbol, base/quote/settlement currencies, contract sizing, fee fields and `state`. The documented state codes are 0 enabled, 1 delivery, 2 completed, 3 offline and 4 pause. The REST documentation does not specify a historical listing/delisting archive or a paginated catalogue.
- [MEXC Futures contract-data specification](https://www.mexc.com/zh-hans/api-docs/futures/websocket-api/contract-data): the contract record specifies `futureType` (1 perpetual, 2 daily) and `openingTime` in milliseconds, in addition to contract status. Treat these as optional REST response fields until their presence is empirically verified in the REST catalogue; preserve unknowns instead of guessing.
- [MEXC K-line endpoint](https://mexcdevelop.github.io/apidocs/contract_v1_en/): `GET /api/v1/contract/kline/{symbol}`, with interval, start and end in seconds. A single request returns at most 2,000 records. The acquisition must use disjoint bounded time windows and reconcile every returned timestamp.
- [MEXC funding history endpoint](https://mexcdevelop.github.io/apidocs/contract_v1_en/): `GET /api/v1/contract/funding_rate/history` uses `symbol`, `page_num` and `page_size`; maximum page size is 1,000. Response metadata includes totalCount, totalPage and currentPage. The endpoint exposes settleTime and fundingRate; it does not document an observation-publication timestamp.

The Futures API host is `https://api.mexc.com`. Do not use the retired `contract.mexc.com` hostname.

## Architecture

### A. Daily point-in-time universe ledger

A daily, UTC-scheduled GitHub Actions workflow will:

1. Query the public server-time endpoint and the official REST contract catalogue.
2. Persist the exact raw catalogue response as a short-lived evidence artifact and compute its SHA-256 digest.
3. Validate a non-empty list, required instrument identity fields, unique symbols, state-code domain and futureType classification coverage.
4. Preserve every returned contract record. Identify perpetuals from `futureType == 1`; do not restrict the historical ledger to state 0, do not filter on `apiAllowed`, hidden status, turnover or market capitalization.
5. Record the observed timestamp, server Date header, request URL, status, content type, row counts, state counts, futureType counts, missing optional/required fields and raw response hash.
6. Write an append-only deterministic gzip-compressed JSONL snapshot under `data/mexc/universe_snapshots/` on `main`, with one metadata header and one row per instrument. Each row retains normalized fields and the complete original API record so unknown fields remain auditable. Never overwrite a prior observation. Use a UTC timestamp in the filename so manual and scheduled observations remain distinct.
7. Emit a snapshot manifest and reason-level coverage report.

A snapshot proves what the API returned at that observation time. Changes between daily observations are interval-censored: if a status transition is first seen on day D2 after being absent on D1, the exact transition time is unknown within (D1, D2]. Retain both observations.

### B. Historical market-data acquisition

A manually dispatched workflow will take explicit UTC start and end bounds and:

1. Obtain a fresh full contract catalogue and select all records classified as perpetual (`futureType == 1`), irrespective of current state. Preserve non-perpetual and unclassified records in the catalogue reconciliation report, but do not query them as perpetuals.
2. Use `openingTime` as a lower bound only when the field is present, valid and in milliseconds. If absent or invalid, use the requested start bound but flag listing-time uncertainty. Never treat a first candle as proof of the official listing time.
3. Fetch daily `Day1` candles in disjoint 1,800-day windows (below MEXC's 2,000-record request cap). Validate aligned OHLCV arrays, numeric finite values, increasing unique timestamps, timestamp bounds, OHLC price inequalities, duplicate conflicts and expected daily intervals. Do not silently fill missing bars.
4. Fetch every funding-history page at page size 1,000. Verify stable totalCount/totalPage metadata across pages, currentPage, symbol identity, record schema, unique settleTime values and final row count. Sort records chronologically after retrieval; preserve conflicts and report them as failures.
5. Save per-symbol compressed CSV files for candles and funding, a request-provenance JSONL, a per-instrument coverage table, an overall manifest and an explicit limitations report as a workflow artifact.
6. Persist the compact manifest and coverage summary under `data/mexc/acquisition_manifests/` on `main`. Preserve the larger historical data files in the Actions artifact; document artifact retention so no one mistakes temporary artifact storage for a permanent historical archive.

Use a conservative shared request pace below MEXC's documented public endpoint rate limits, bounded retries only for transient failures, a maximum response size, no concurrency burst, and a hard workflow timeout. HTTP 401/403/451 or terms/access restrictions are terminal and must never be bypassed.

### C. Point-in-time eligibility and source acceptance

Maintain separate concepts:

- **Observed catalogue membership:** instrument appears in a dated official MEXC catalogue snapshot.
- **Observed contract status:** status returned by MEXC at that snapshot.
- **Exchange-reported opening time:** optional MEXC `openingTime`, only if present and valid.
- **Observed status transition:** the first snapshot showing a changed state, with an interval-censored transition time.
- **Historical eligibility before the first retained snapshot:** unknown unless separately evidenced by a dated official MEXC listing/delisting record or an earlier archived MEXC catalogue snapshot.

The current REST catalogue is not itself a historical delisting archive. A first candle, current active state or current catalogue presence cannot establish historical eligibility across the entire sample. A source may pass API execution and schema checks while historical-universe acceptance remains `NOT_ESTABLISHED`.

Funding `settleTime` is an event timestamp, not proof of when the observation became available to a strategy. Do not use the funding series for a timing-sensitive backtest until availability timing is established or a defensible conservative lag is preregistered.

### D. Acceptance gates

| Gate | Pass condition | Failure disposition |
|---|---|---|
| Catalogue execution | Official host, HTTP 200, successful API envelope | Record bounded failure; no alternate-domain bypass |
| Catalogue integrity | Non-empty list, unique symbols, valid identity/status fields | Reject snapshot as incomplete |
| Perpetual classification | `futureType` is present and valid for every catalogue row, or classification is explicitly marked unresolved | Do not infer the full perpetual universe |
| Snapshot persistence | Append-only dated normalized snapshot, raw response digest and manifest | Persistence failure, not source failure |
| Announcement index | Every page reported by MEXC retrieved with stable page-count metadata, unique article URLs and raw-page hashes | Index incomplete; do not claim article-history completeness |
| Article event extraction | Explicit Futures category, no Stock Futures classification, explicit perpetual/margin product, exact pair identity, listing/delisting type and minute-precision UTC event time | Keep article in review; do not infer product or event time |
| Responsive article tables | Duplicate pair rows deduplicated by instrument, event type and event time; conflicting duplicates retained for review | Reject/hold conflicting article rows |
| Event/snapshot directionality | Listing corroborated only by a snapshot at/after listing; delisting only by a snapshot before delisting | Opposite-side observation is non-corroborating |
| Event sequence | Duplicate notices deduplicated; relistings separated; left/right censoring preserved; contradictory sequences flagged | Keep affected symbol unresolved |
| Historical event coverage | All listing/delisting title candidates processed or explicitly accounted for; excluded Stock Futures and unresolved articles separately enumerated | Keep event-history and historical-universe acceptance NOT_ESTABLISHED |
| Opening-time audit | Coverage count and units validated; unknowns reason-coded | Historical listing boundary remains unknown |
| Candle pagination | Every requested window bounded to 1,800 days; all returned rows validated and reconciled | Mark the affected symbol/window incomplete |
| Funding pagination | All reported pages retrieved; stable metadata and exact count reconciliation | Mark the affected symbol history incomplete |
| Timestamp integrity | UTC conversions, monotonicity, uniqueness and bounds validated | Reject affected series |
| Coverage report | Every perpetual catalogue record appears exactly once, including zero-row and failed cases | Reject acquisition manifest |
| Historical eligibility | Listing/opening and delisting/status evidence covers the tested dates without survivorship inference | Keep universe acceptance `NOT_ESTABLISHED` |
| Reproducibility | Commit SHA, raw hashes, request metadata, parameters and per-symbol outputs recorded | Do not accept the acquisition as reproducible |

Source acceptance and historical-universe acceptance are distinct from execution success. This task does not admit a trading hypothesis or authorize live trading.

## Implementation sequence

1. Add the acquisition contract, schema validators, stable pagination and deterministic tests.
2. Add the daily snapshot workflow with append-only persistence on `main`.
3. Add a manually triggered full historical acquisition workflow with bounded timeouts and compressed artifacts.
4. Run the snapshot workflow from its code push; inspect job steps, raw evidence and persisted snapshot.
5. Verify the collector tests and workflow YAML; inspect the latest Actions run and resulting manifest/coverage summary.
6. Run a bounded article sample, inspect raw HTML, parser review reasons, pair normalization, event timestamps and snapshot directionality before scaling.
7. Only after the sample passes, trigger the owner-only issue-comment bridge on the dedicated MEXC backfill issue with the exact command `/mexc-announcement-backfill`; the bridge processes the complete committed listing/delisting candidate set, retains raw HTML as a 30-day artifact, and commits compact parsed evidence, reconciliation ledgers and manifest hashes to `data/mexc/announcement_event_audits/`.
8. Do not launch the full-universe candle/funding backfill automatically. It is a separate large public-data collection run and requires its explicit manual workflow inputs.

## Explicit non-goals

- No live orders, account endpoints, API keys, trading credentials or capital deployment.
- No proxies, VPNs, IP rotation, alternate identities or bypass of access restrictions.
- No cross-exchange market-data substitutions or externally inferred asset-universe membership.
- No arbitrary top-N, volume, market-cap or familiar-symbol filters.
- No modifications to the separate ChatGPT wake-up schedule or any external automation.
- No strategy backtest until the point-in-time universe, source-availability timing and relevant data coverage gates pass.


## Verified execution checkpoint — 2026-12-07

The implementation and full announcement-event backfill have been run and checked. The backfill workflow [47870297637](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/47870297637) completed successfully; its sole job passed the deterministic acquisition, parser, reconciliation and catalogue tests. The resulting evidence was committed to `main` as [`3094c70`](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/3094c70aab192ab6f90eec959d902ab690844e3f).

- All 3,178 committed listing/delisting candidate articles were fetched and parsed; 0 article fetches failed.
- Article coverage: 703 `PRIMARY_SOURCE_EVENT_PARSED`, 258 `EXCLUDED_STOCK_FUTURES`, and 2,217 `REVIEW_REQUIRED`.
- Reconciliation: 1,392 input pair-event records; 1,388 after deduplication; 1,101 distinct symbols; 1,142 derived interval rows.
- Interval status: 245 bounded interval rows (244 symbols), 718 left-censored rows and 179 right-censored rows. One symbol has an ambiguous event sequence; no sequence-conflict symbols were reported.
- Snapshot directionality remains weak for historical confirmation: 141 listing events matched a post-event perpetual snapshot, 0 delisting events matched a pre-event snapshot, and 1,234 event records had no relevant retained snapshot.
- The run's manifest explicitly records both `source_acceptance` and `historical_universe_acceptance` as `NOT_ESTABLISHED`. Do not treat successful article retrieval or derived intervals as a complete historical universe.

The separate full-universe candle/funding workflow has **not** been run. The next agent task is recorded in [issue #undefined](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/37); it specifies the initial daily-candle window 2021-01-01 inclusive to 2026-12-08 exclusive and requires all funding pages, independent validation and explicit limitations. The existing workflow is manual and must remain separate from the event-history backfill.
