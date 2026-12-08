# MEXC Amihud source gate

**Task:** MEXC-AMIHUD-LIQUIDITY-PREMIUM-2026-12-10  
**Decision:** PASS WITH DOCUMENTATION LIMITATION — proceed to the frozen descriptive replication only  
**Data mode:** offline replay; no new MEXC requests

## Pinned inputs and cohort

- Recovery artifact: `16097339015`; ZIP SHA-256 `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`.
- Coverage CSV SHA-256: `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f`.
- Sorted 256-symbol digest: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`.
- Catalogue manifest SHA-256: `343faa6e4f5cc1f534f2bcf686ed3f4bbed4e380fa0c0c4a12aaa4b7ef26fae0`.
- Raw `contract_detail.json` SHA-256: `53ad457038f46ef703fd1dbcb0f327ac342645cd59233d839ae688c29b257f51`; compressed catalogue snapshot SHA-256: `8b6aee4664dcf624119e179942233de3975dad40b55e62af5b0784a22c17ac50`.
- All 1,184 raw contract records and 1,184 snapshot records were reconciled by exact symbol, base/quote/settlement coin, product type and contractSize (numeric tolerance `1e-12`).
- Every selected candle member's compressed-file SHA-256 matched its row in the pinned coverage file.
- Every symbol matched exactly one raw catalogue instrument record: `futureType == 1`, `quoteCoin == USDT`, `settleCoin == USDT`, positive `contractSize`. The raw original contract record was used; no ticker-name inference.
- Fixed signal calendar: 731 daily bars per symbol, 2024-12-07 through 2026-12-07 inclusive; 187,136 symbol-bars.

## Official MEXC field semantics

Official MEXC Futures documentation:
- [REST Futures K-line endpoint](https://mexcdevelop.github.io/apidocs/contract_v1_en/#k-line-data) shows `vol` and `amount` together in its K-line response example. Its response-parameter table defines `vol` as volume but omits a separate unit definition for `amount`.
- [Futures WebSocket K-line documentation](https://mexcdevelop.github.io/apidocs/contract_v1_en/) describes `a` as total transaction amount and `q` as total transaction volume.
- [Futures contract detail](https://mexcdevelop.github.io/apidocs/contract_v1_en/#get-the-contract-information) provides the exact contract `contractSize`, `baseCoin`, `quoteCoin`, `settleCoin`, and `futureType`. For the selected instruments, quote and settlement currency are USDT.

The REST response table does **not** explicitly print the denomination of K-line `amount`. The field is therefore not treated as having a perfectly explicit field-level currency label. Its interpretation as USDT notional is supported by MEXC's own amount/volume distinction, the per-contract conversion factor, and the complete OHLC dimensional reconciliation below. No Spot API definition was used.

## Empirical dimensional reconciliation

For each bar, calculate the implied transaction VWAP:

`implied_VWAP = amount / (vol × contractSize)`

If `amount` is quote-currency turnover, this implied price must lie within that bar's low/high range. Across all 187,136 selected bars:

- Positive, finite `amount`, `vol`, OHLC and positive `contractSize`: 187,136 / 187,136.
- Implied VWAP inside [low, high] (1e-8 relative tolerance): 187,136 / 187,136.
- Missing, zero, non-finite, negative or unit-inconsistent rows: 0.
- Median `amount / (vol × contractSize × close)`: 1.00167.
- Mean of that close-relative ratio: 1.00337; 1st/99th percentiles: 0.93084 / 1.09314.
- 213 bars (0.114%) differ from close by more than 20%; all 213 still have implied VWAP inside the observed OHLC range. Eight bars differ from close by more than 50%; none exceed a 2× ratio. These are close-vs-VWAP differences, not unit failures. The largest observed ratios were retained, not clipped or removed.

Contract-size scaling is material: the 256 contracts use 11 distinct `contractSize` values (e.g. BTC_USDT 0.0001, AAVE_USDT 0.01, 1000BONK_USDT 10,000). Applying contractSize is necessary; treating `vol` as base units would be dimensionally wrong.

## Gate conclusion and limitation

**PASS WITH DOCUMENTATION LIMITATION.** The exchange's official field semantics plus the contract-specific dimensional check support interpreting K-line `amount` as USDT traded notional for this pinned USDT-settled perpetual cohort. The complete sample passes the independent OHLC-bound check. The documentation's REST parameter table still omits an explicit quote-currency label; this limitation remains disclosed and no broader claim is made beyond this archived cohort.

All rows used in the frozen 30-day signal are positive and finite. No symbols or rows are silently dropped, no alternative volume proxy is substituted, and no new MEXC request was made. Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`; this remains a fixed current-catalogue survivor cohort.
