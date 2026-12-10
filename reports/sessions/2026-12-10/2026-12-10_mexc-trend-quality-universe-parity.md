# Trend Quality MEXC universe-selection parity — 2026-12-10

## Finding

The 256-contract ceiling was not an MEXC API or acquisition limit. QFR had already acquired a much broader set of official MEXC perpetual histories. The 256 symbols came from a study-specific data-eligibility filter used to construct the pinned 2026-12-07 strategy input: USDT/non-stock selection, minimum historical length, no internal daily gaps, and reconciled funding history.

Trend Quality's broader research universe uses the public MEXC Futures catalogue endpoint `GET /api/v1/contract/detail` and selects active cross-margin perpetuals using this per-instrument rule:

- `futureType == 1`
- `positionOpenType in {2, 3}`
- `state == 0`
- `apiAllowed is not false`
- non-empty symbol

The research-universe selection does not impose a crypto-only, USDT-only, category, minimum-history, or gap-free filter. A separate USDT account may impose its own execution eligibility, but that is not the research universe.

This is the rule copied into [`research/build_mexc_cross_margin_universe.py`](../../../research/build_mexc_cross_margin_universe.py).

## Pinned source and reproducibility

This is an offline transformation of the already acquired official MEXC data. It made no new MEXC market-data requests.

| Field | Value |
|---|---|
| Source acquisition workflow run | `48133793141` |
| Source artifact ID | `16212166674` |
| Source ZIP SHA-256 | `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de` |
| Source commit | `39845f89138f63e844fe29a6de420606a4a2a9e3` |
| Acquisition window | 2021-01-01 inclusive to 2026-12-09 exclusive |
| Catalogue snapshot | `20261208T184438Z` |
| Catalogue source | `https://api.mexc.com/api/v1/contract/detail` |

The source artifact records 1,180 unique perpetual catalogue rows, all classified as `futureType == 1`. Every one of those 1,180 symbols has a completed candle and funding source outcome in the acquisition manifest; two candle files contain zero observations. Funding histories are page-reconciled for all 1,180.

## Resulting broad panel

Applying the Trend Quality cross-margin rule to those 1,180 acquired perpetuals retains **1,167 active cross-margin perpetuals** and records the 13 exclusions with explicit reasons in `catalogue_eligibility.csv`.

| Measure | Result |
|---|---:|
| Catalogue perpetuals | 1,180 |
| Active cross-margin perpetuals retained | **1,167** |
| Excluded by the Trend Quality predicate | 13 |
| Eligible instruments with candle rows | 1,165 |
| Eligible instruments with zero candle rows | 2 |
| Eligible instruments with at least 35 daily bars | 1,085 |
| Eligible instruments with at least 730 daily bars | 278 |
| At least 730 bars and no internal daily gaps | 258 |
| Eligible instruments with internal candle gaps | 24 |
| Combined candle rows | 619,271 |
| Combined funding observations | 1,808,234 |

Explicit metadata classification retained all categories and unknowns: 776 crypto, 162 equity, 22 commodity, 6 FX, and 201 unclassified. Quote-coin counts are 1,095 USDT, 41 USDC, 21 USD1, and 10 USD. Non-USDT instruments have not been excluded.

The resulting panel is intentionally **ragged by symbol**. It does not impose a common intersection period, a 730-bar minimum, or gap-free membership. The 35-bar statistic is only a readiness count; it is not an eligibility rule. Each experiment must define its own warm-up, sample, and missing-data treatment.

## Persisted data layout

The durable dataset is stored under:

`data/mexc/research_universes/20261208-active-cross-margin-all-categories/`

- `universe.csv`: one row per retained contract, including category, quote/settlement assets, product state, contract metadata, USDT account eligibility as metadata, candle rows and warm-up readiness.
- `candles_panel.csv.gz`: combined ragged OHLCV rows, keyed by symbol and UTC daily timestamp.
- `funding_panel.csv.gz`: combined funding settlement-event rows, keyed by symbol and settlement time.
- `coverage.csv`: per-symbol source counts, first/last candle dates, gaps, quarantine counts, funding reconciliation and availability caveats.
- `catalogue_eligibility.csv`: all 1,180 observed catalogue contracts, including the 13 excluded by the cross-margin selection rule.
- `manifest.json`: source lineage, input artifact hash, copied eligibility rule, summary counts, output file hashes, and interpretation limits.

The import is reproducible with:

```bash
python3 research/build_mexc_cross_margin_universe.py \
  --artifact-zip /path/to/mexc-historical-acquisition-48133793141.zip \
  --output-dir /path/to/output
python3 -m unittest discover -s research -p 'test_mexc_build_cross_margin_universe.py' -v
```

The builder verifies the source artifact SHA-256 and ZIP integrity, manifest/run identity, catalogue uniqueness and count, coverage-file digest, one-to-one coverage membership, every per-symbol candle/funding compressed-file digest, CSV schemas, counts, timestamp order/alignment, OHLC invariants, funding settlement timestamp consistency, and funding `totalCount` reconciliation. It accepts signed funding rates. No bad price is repaired or interpolated.

## Limitations retained

- `/api/v1/contract/detail` returns one catalogue list; the response does not document pagination. The 1,180 rows are the observed response, not independent proof of catalogue exhaustiveness.
- The current catalogue is not a full historical listing/delisting archive. Source acceptance and historical-universe acceptance remain **`NOT_ESTABLISHED`**.
- Six malformed OHLCV rows were quarantined in the upstream acquisition; they are not repaired or inserted into the panel.
- Funding `settleTime` is an event timestamp, not proof of when a rate became observable. Do not use the funding panel as a predictive feature without separate point-in-time availability evidence.
- The panel is Futures perpetuals only. It does not establish a complete MEXC spot universe.
- Quote/settlement currencies remain distinct. Do not aggregate non-USDT P&L into a USDT NAV without a defensible point-in-time numeraire conversion.

## Verification

The local build completed from the pinned artifact and its output hashes are recorded in the dataset manifest. The deterministic unit tests cover the copied selection predicate, retention of a non-USDT contract and zero-history instrument, exclusion reason recording, negative funding rates, and rejection of a wrong source-artifact hash. The existing pinned 256-contract strategy inputs and their published results were not modified.

No scheduled automation, workflow schedule, cron, wake-up app or prompt was changed. The import itself is a one-time owner-authorized repository operation, not a scheduled job.
