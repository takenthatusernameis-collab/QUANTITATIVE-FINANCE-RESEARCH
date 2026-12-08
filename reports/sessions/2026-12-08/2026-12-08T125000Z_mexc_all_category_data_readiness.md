# MEXC all-category data-readiness audit

Observed 2026-12-08. Pinned MEXC recovery run 47902763003, artifact 16097339015, ZIP SHA-256 901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6. Official public API host: https://api.mexc.com.

## Reference implementation

Trend Quality's latest scheduled MEXC paper cycle (run 48026109865, Dec 8) discovered 1,171 active cross-margin perpetuals, reported zero API failures and zero missing tickers, and completed its daily refresh gate. Its standalone preflight checks bulk ticker coverage for the full research universe but probes order book, daily candles and funding by category sample; it is not a full historical-data audit for every symbol. The collector's 35 completed daily bars are a model warm-up gate. It retains all asset categories for research ranking; its paper-execution subset is separately restricted to USDT account-eligible instruments.

## Catalogue and categories

The Dec 7 MEXC contract response contains 1,184 unique active perpetual contracts (futureType=1, state=0). No category or quote filter is applied. Trend Quality's collector intentionally uses a narrower operational filter: positionOpenType in {2,3}, state 0 and apiAllowed not false, yielding 1,171 cross-margin API-eligible research contracts. The 13-record difference is due to 8 apiAllowed=false records and 5 isolated-only records—not asset category. The factory should retain those 13 in the MEXC catalogue but mark their API/execution eligibility separately.

| MEXC-derived descriptive category | Contracts |
|---|---:|
| Equity / stock / ETF | 561 |
| Crypto / digital-asset tags | 406 |
| Commodity / energy | 22 |
| FX | 7 |
| Unclassified (retained) | 188 |
| Total | 1,184 |

Quote denominations: 1,112 USDT, 41 USDC, 21 USD1 and 10 USD. Product category and quote/settlement are metadata, not default research-universe filters. The current pipeline covers perpetuals; it does not prove complete spot-market coverage.

## Readiness and validation

After row-level salvage of the two failed candle responses, the readiness tiers are:
- 1,088 ready for 35-bar warm-up (at least 35 validated completed daily bars and the latest completed bar).
- 85 warm-up-insufficient (source returned bars but fewer than 35).
- 11 with no candle history.
- Total 1,184; each catalogue symbol appears exactly once.

The original two candle failures were caused by OHLC inequality violations in six individual rows, not transport failures. The raw MEXC HTTP 200 responses were captured and arrays were aligned. Conservative quarantine retained 232 valid bars for ANTHROPIC_USDT and 261 for SNDKSTOCK_USDT, while quarantining 5 and 1 invalid bars. No price was repaired or interpolated. The reproducer emits the exact valid rows and quarantine list.

There are 22 instruments with internal calendar gaps and 55 with leading gaps after a reported opening time. Calendar gaps are diagnostics, not blanket exclusions: equity/ETF and other assets may have non-24/7 sessions. Among the 85 warm-up-insufficient cases, 70 have contiguous returned history from the observed start and 15 have a leading gap after known opening. Eleven symbols have no rows. Trend Quality's Dec 8 scheduled run (run 48026109865) checked all 1,171 of its operational research contracts: zero API failures, zero missing tickers, zero missing latest bars, and 2 explicit no-trade latest bars (CARTSTOCK_USDT and RRCSTOCK_USDT). The other 9 symbols that had no rows in the Dec 7 recovery artifact had current bars in the newer Trend Quality state; the two named no-trade cases are explicitly exempted only after a fresh ticker/zero-turnover check. This resolves the stale 11-symbol no-row snapshot for the cross-margin operational universe, but it does not prove 35-bar warm-up for each one. The 15 leading-gap cases among the warm-up-insufficient group still need reason classification; they must not be hidden with synthetic bars.

Funding reconciliation was independently recomputed from the pinned ZIP. All 1,184 per-symbol rows have a funding file present in the archive, source status COMPLETED or REUSED_VALIDATED, funding_count_reconciliation=PASS, funding_rows equal to funding_total_count_reported, and zero duplicate rows. The original manifest's false aggregate flag is explained by its source commit (d3f4b3c): it set funding_history_all_pages_reconciled to len(failed)==0, where failed also included the two unrelated candle-validation failures. The current main implementation now calls funding_reconciliation_summary(coverage), which evaluates funding independently of candle status; the existing test test_funding_page_reconciliation_is_independent_of_candle_failures covers this separation. The original artifact remains immutable; the derived audit recomputes the funding aggregate as PASS.

## Disposition

- Default to all MEXC categories and all quote/settlement denominations for the relevant product type.
- 35 bars is model-specific warm-up, not a universe-membership gate.
- Keep calendar gaps explicit and interpret them against product sessions.
- Quarantine malformed bars individually; never repair or interpolate prices.
- Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED; the current catalogue is not a delisting archive.
- Do not create the reusable data-completion skill until the 15 leading-gap cases are classified against the current per-symbol Trend Quality history status / MEXC trading-session evidence, and the corrected funding aggregate is verified on a newly generated artifact.

The app's scheduled automation was not changed. The pinned historical recovery artifact remains immutable. Production acquisition code, deterministic tests, provisional operational skill, README and next-agent handoff were updated; no new historical candle/funding backfill, paper simulation or trading run was started.

## Production parity hardening — 2026-12-08

The historical acquisition path was compared directly with Trend Quality's MEXC public client and raised to its operational baseline:

- Request-start pacing is now 1.5 seconds and protected by a client-level lock, matching Trend Quality.
- Retry budget is four retries after the initial attempt (five total). Exponential retry delay begins at 60 seconds for HTTP 429 and 3 seconds for other transient failures. Retry-After seconds and HTTP-date values are supported; a longer server-provided delay is not shortened. MEXC application response code 510 is also retried as a rate-limit condition even when HTTP status is 200; HTTP 401/403/451 remain fail-closed.
- The existing exactly-once request-provenance behavior is retained and regression-tested for failed-then-successful retries.
- Production daily-candle acquisition now quarantines isolated row-local OHLCV validation failures while preserving valid rows from the same structurally valid response. Raw-response and capture hashes, quarantine file hashes, row indices, timestamps and reason codes are retained. No price repair/interpolation is performed. Malformed envelopes, misaligned arrays, duplicate/out-of-order timestamps and invalid time bounds remain fatal.
- Resume validates the quarantine ledger and raw captures (path, symbol, time window, reason counts, row counts and SHA-256) before copying/reusing them.
- The final manifest funding summary now re-opens each persisted funding file and verifies file SHA-256, path, schema, symbol identity, settlement timestamp ordering and UTC text, finite rates, stored row count vs totalCount, and totalPage vs page size. This reconciliation remains independent of candle outcomes.

Latest deterministic validation is GitHub Actions run [48052100746](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/48052100746): 41 acquisition tests, 5 all-category readiness tests, exact pinned-artifact reproduction, and prior-artifact integrity all passed. The companion current-catalogue snapshot run [48052100590](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/48052100590) also passed. That workflow only captures and appends the current contract catalogue; it is not a historical backfill and does not prove the live candle/funding pipeline over all contracts. Earlier successful verification remains recorded in run [48051382999](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/48051382999).

**Still open:** the 15 leading-gap instruments among warm-up-insufficient assets have not been authoritatively classified as expected session/no-trade versus incomplete source history. The 1,184-contract pinned recovery artifact has not been replaced or modified; a newly generated historical acquisition artifact has not been requested or inspected during this hardening pass. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. The repository's MEXC data-workflows skill exists but is marked PROVISIONAL until these gates close. Trend Quality's separate ongoing market-data store also maintains incremental per-instrument candle watermarks; this factory's current collector is a bounded one-time historical/recovery acquisition and does not yet implement ongoing incremental refresh. Do not silently schedule or activate that capability.

## Reproducibility check

GitHub Actions run [48046516232](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/48046516232) completed successfully on the all-category readiness implementation. It passed 35 existing acquisition tests and 5 new readiness tests, downloaded the exact pinned ZIP, verified SHA-256 901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6, regenerated the all-category report, and asserted 1,184 catalogue rows, 1,088 35-bar-ready rows, 1,184/1,184 recomputed funding reconciliations and six quarantined OHLC rows. The independent prior-artifact integrity job also passed. This verifies reproducibility of the pinned evidence, not historical-universe acceptance or completion of the 15 leading-gap review.
