# Results — MEXC minimum-order notional feasibility

**Disposition: TEST_COMPLETED_REJECT.** Current-snapshot operational feasibility diagnostic only; not a forecast, causal claim, execution guarantee or trading alpha.

## Source integrity and cohort

- Pinned acquisition: run `48133793141`, artifact `16212166674`; archive SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC passed.
- `coverage.csv` SHA-256 `83002bda103a3c796006f5b8e149fb7ac8baadb30e11efee5e3ba23fb45a8193` matched the source manifest.
- Rebuilt the exact MEXC active cross-margin cohort: **1,167 / 1,180** (`futureType=1`, `positionOpenType∈{2,3}`, `state=0`, `apiAllowed is not false`, non-empty symbol).
- Verified **all 1,167 selected candle-member hashes** against `coverage.csv`; parsed 619,271 candle rows. ZIP member CRC passed; no invalid row remained in the retained candle members. Six row-local source-quarantined observations remain quarantined, not repaired.
- Preserved all categories: crypto 776, equity 162, commodity 22, FX 6, unclassified 201. All quote denominations retained: USD 10, USD1 21, USDC 41, USDT 1,095. All 13 settlement denominations retained.
- 24 symbols had reported internal daily gaps; 2 had zero candle rows. The model/readiness rule did not remove cohort members. Seven contracts had no usable completed close at or before the frozen cutoff; all seven remain in the full 1,167 denominator.
- Last completed bar opening time selected: `2026-12-07T00:00:00Z`. Every one of the 1,160 price-ready contracts had that exact date. The 2026-12-08 bar was not used because the catalogue snapshot was observed later that day, while that daily bar was still forming.

## Frozen calculation

The illustrative budget was 100 quote units of NAV, 2.0x gross exposure (one NAV long and one NAV short), and 20 equal-weight lines per side: **5 quote units per line**. This is a per-quote-denomination diagnostic, not one converted multi-currency portfolio.

For linear contracts (`quoteCoin == settleCoin`), minimum-lot quote notional was `ceil(minVol / volUnit) × volUnit × contractSize × last_completed_close`. For the ten USD-quoted coin-settled contracts, the frozen inverse-style branch was minimum-lot volume × contract size. No USD/USD1/USDC/USDT conversions were applied. All 1,167 records had `minVol=1` and `volUnit=1`.

The last close was selected only from a completed daily bar at or before 2026-12-07 00:00 UTC. No gap bridging, interpolation, row repair, or performance-based symbol selection was used. The frictionless baseline is that every cohort member can accept a 5-unit line; the observed minimum-lot constraint is evaluated against that baseline.

## Primary result

| Per-line budget | Feasible | Over budget | Not assessable | Total not feasible / full cohort |
|---:|---:|---:|---:|---:|
| 5 quote units | 1,109 (95.03%) | 51 (4.37%) | 7 (0.60%) | **58 / 1,167 (4.97%)** |
| 50 quote units | 1,156 (99.06%) | 4 (0.34%) | 7 (0.60%) | **11 / 1,167 (0.94%)** |

The 10× budget improves feasibility by 4.03 percentage points. However, the preregistered advance rule required at least 10% of the full cohort to be over budget or not assessable at 5 quote units. Only 4.97% met that definition. **The hypothesis of a material (>10%) minimum-lot exclusion at this illustrative order size is rejected.** The 50-unit sensitivity cannot override the frozen 10% threshold.

### Minimum-lot notional distribution (assessable contracts only)

| Segment | Cohort | Assessable | Minimum | 25th pct | Median | 75th pct | 90th pct | Maximum |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| commodity | 22 | 22 | 0.3411 | 0.821625 | 1.45301 | 3.74578 | 3.75566 | 3.78203 |
| crypto | 776 | 776 | 0.0003571 | 0.09982 | 0.39135 | 1.34547 | 3.41435 | 214.16 |
| equity | 162 | 155 | 0.01129 | 0.09842 | 0.17815 | 0.361545 | 1.2507 | 10.353 |
| fx | 6 | 6 | 0.6213 | 0.7867 | 1.2362 | 1.64505 | 1.8585 | 1.957 |
| unclassified | 201 | 201 | 0.0002894 | 0.04245 | 0.1244 | 0.3952 | 1.02 | 40.596 |

### Category × quote × settlement coverage

All non-empty category × quoteCoin × settleCoin cells are reported below. Amounts are in each row’s own quote unit; denominations are not converted.

| Category | Quote | Settlement | Cohort | Assessable | ≤5 | >5 | Median | Maximum |
|---|---|---|---:|---:|---:|---:|---:|---:|
| commodity | USD1 | USD1 | 3 | 3 | 3 | 0 | 0.8998 | 3.7328 |
| commodity | USDC | USDC | 4 | 4 | 4 | 0 | 3.75176 | 3.77966 |
| commodity | USDT | USDT | 15 | 15 | 15 | 0 | 1.37639 | 3.78203 |
| crypto | USD1 | USD1 | 15 | 15 | 11 | 4 | 1.0388 | 14.5811 |
| crypto | USDC | USDC | 35 | 35 | 30 | 5 | 0.5565 | 35.88 |
| crypto | USDT | USDT | 716 | 716 | 690 | 26 | 0.3507 | 214.16 |
| crypto | USD | ADA | 1 | 1 | 0 | 1 | 10 | 10 |
| crypto | USD | AVAX | 1 | 1 | 0 | 1 | 10 | 10 |
| crypto | USD | BTC | 1 | 1 | 0 | 1 | 100 | 100 |
| crypto | USD | DOGE | 1 | 1 | 0 | 1 | 10 | 10 |
| crypto | USD | ETH | 1 | 1 | 0 | 1 | 10 | 10 |
| crypto | USD | LINK | 1 | 1 | 0 | 1 | 10 | 10 |
| crypto | USD | LTC | 1 | 1 | 0 | 1 | 10 | 10 |
| crypto | USD | SOL | 1 | 1 | 0 | 1 | 10 | 10 |
| crypto | USD | SUI | 1 | 1 | 0 | 1 | 10 | 10 |
| crypto | USD | XRP | 1 | 1 | 0 | 1 | 10 | 10 |
| equity | USD1 | USD1 | 3 | 3 | 3 | 0 | 0.67217 | 0.9135 |
| equity | USDC | USDC | 1 | 1 | 0 | 1 | 6.6782 | 6.6782 |
| equity | USDT | USDT | 158 | 151 | 149 | 2 | 0.17053 | 10.353 |
| fx | USDT | USDT | 6 | 6 | 6 | 0 | 1.2362 | 1.957 |
| unclassified | USDC | USDC | 1 | 1 | 1 | 0 | 2.325 | 2.325 |
| unclassified | USDT | USDT | 200 | 200 | 197 | 3 | 0.12265 | 40.596 |

### Quote denomination summary

| Quote | Cohort | Assessable | ≤5 | >5 | ≤50 | >50 | Median notional | Maximum notional |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| USD | 10 | 10 | 0 | 10 | 9 | 1 | 10 | 100 |
| USD1 | 21 | 21 | 17 | 4 | 21 | 0 | 0.8998 | 14.5811 |
| USDC | 41 | 41 | 35 | 6 | 41 | 0 | 0.72016 | 35.88 |
| USDT | 1,095 | 1,088 | 1,057 | 31 | 1,085 | 3 | 0.258215 | 214.16 |

The ten USD-quoted, coin-settled contracts were `ADA_USD`, `AVAX_USD`, `BTC_USD`, `DOGE_USD`, `ETH_USD`, `LINK_USD`, `LTC_USD`, `SOL_USD`, `SUI_USD`, and `XRP_USD`. Their minimum-lot quote notional was 10 USD each, except `BTC_USD` at 100 USD. This branch is explicitly separated from linear quote-settled contracts.

## Secondary category heterogeneity check

Among the 1,160 price-ready contracts, quoteCoin-demeaned log minimum-lot notional had category partial R² **0.04795**. A 5,000-draw within-quoteCoin category-label permutation (seed `20261213`; category counts preserved in each quote stratum) produced **0/5,000** null statistics at least as large as observed; add-one p-value **0.000200**. The USD stratum contained only crypto labels and therefore was not exchangeable; 1,150 observations were in quote strata with multiple category labels. This secondary association does not establish a causal category effect and does not change the frozen primary REJECT disposition.

## Independent reproduction and limitations

A materially separate standard-library implementation independently reparsed the ZIP and every eligible candle member, recalculated contract-lot mechanics, and implemented the category partial-R² and within-quote permutation using a Gauss-Jordan solver and Python’s independent `random` generator. It reproduced the cohort, all 1,167 member hashes, all 619,271 candle rows, all 22 category×quote×settlement cells, the 5- and 50-unit counts, partial R² 0.0479523172 and permutation p=0.0001999600. See [independent reproduction](INDEPENDENT_REPRODUCTION.md) and [machine-readable independent output](independent_reproduction.json).

This is only a single 2026-12-08 catalogue snapshot combined with the latest completed daily price available before that snapshot. It does not establish historical lot-size rules, historical listing/delisting completeness, liquidity, order-book depth, actual fees/slippage, margin/account eligibility, capacity, or ability to execute. The data source catalogue is a single list response with undocumented pagination; `source_acceptance` and `historical_universe_acceptance` remain **NOT_ESTABLISHED**. No validated/promotable trading alpha is established.

Files: [pre-outcome freeze](PREREGISTRATION.md), [primary runner](analyze.py), [independent runner](independent_reproduce.py), [machine-readable results](results.json).
