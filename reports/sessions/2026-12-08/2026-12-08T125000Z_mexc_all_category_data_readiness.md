# MEXC all-category data-readiness audit

Observed 2026-12-08. Pinned MEXC recovery run 47902763003, artifact 16097339015, ZIP SHA-256 901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6. Official public API host: https://api.mexc.com.

## Reference implementation

Trend Quality's latest scheduled MEXC paper cycle (run 48026109865, Dec 8) discovered 1,171 active cross-margin perpetuals, reported zero API failures and zero missing tickers, and completed its daily refresh gate. Its standalone preflight checks bulk ticker coverage for the full research universe but probes order book, daily candles and funding by category sample; it is not a full historical-data audit for every symbol. The collector's 35 completed daily bars are a model warm-up gate. It retains all asset categories for research ranking; its paper-execution subset is separately restricted to USDT account-eligible instruments.

## Catalogue and categories

The Dec 7 MEXC contract response contains 1,184 unique active perpetual contracts (futureType=1, state=0). No category or quote filter is applied.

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

There are 22 instruments with internal calendar gaps and 55 with leading gaps after a reported opening time. Calendar gaps are diagnostics, not blanket exclusions: equity/ETF and other assets may have non-24/7 sessions. Among the 85 warm-up-insufficient cases, 70 have contiguous returned history from the observed start and 15 have a leading gap after known opening. Eleven symbols have no rows. The 15 leading-gap and 11 no-history cases need targeted follow-up; they must not be hidden with synthetic bars.

Funding reconciliation was independently recomputed from the pinned ZIP. All 1,184 per-symbol rows have a funding file present in the archive, source status COMPLETED or REUSED_VALIDATED, funding_count_reconciliation=PASS, funding_rows equal to funding_total_count_reported, and zero duplicate rows. The original manifest's false aggregate flag is explained by its source commit (d3f4b3c): it set funding_history_all_pages_reconciled to len(failed)==0, where failed also included the two unrelated candle-validation failures. The current main implementation now calls funding_reconciliation_summary(coverage), which evaluates funding independently of candle status; the existing test test_funding_page_reconciliation_is_independent_of_candle_failures covers this separation. The original artifact remains immutable; the derived audit recomputes the funding aggregate as PASS.

## Disposition

- Default to all MEXC categories and all quote/settlement denominations for the relevant product type.
- 35 bars is model-specific warm-up, not a universe-membership gate.
- Keep calendar gaps explicit and interpret them against product sessions.
- Quarantine malformed bars individually; never repair or interpolate prices.
- Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED; the current catalogue is not a delisting archive.
- Do not create the reusable data-completion skill until the 15 leading-gap cases and 11 no-history cases are classified with current MEXC evidence and the corrected aggregate logic is verified on a newly generated artifact.

The app's scheduled automation was not changed. Only repository documentation and reproducible audit code were updated.
