# Pair-data quality and MOCA concentration audit

**Completed:** 2026-12-08  
**Scope:** Offline forensic audit of the pinned MEXC recovery archive and the already-committed 256-contract pair screen.  
**Disposition:** No raw-file defect was found that explains the MOCA hub. The 67 MOCA-linked BY discoveries are statistically dependent and should not be treated as 67 independent pair opportunities. No pair is promoted.

## 1. Evidence and exact reproducibility

The audit used only recovery artifact `16097339015` from Actions run `47902763003`; no MEXC request or new market-data acquisition was made.

| Check | Result |
|---|---:|
| Recovery ZIP SHA-256 | `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6` |
| Recovery ZIP size / members | 30,192,876 bytes / 2,376 |
| `coverage.csv` SHA-256 | `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f` |
| Catalogue rows / unique symbols | 1,184 / 1,184 |
| Fixed eligible cohort | 256 contracts |
| Rebuilt candle panel | 347,594 rows; 4,944,738 bytes |
| Candle-panel SHA-256 | `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24` — exact match |
| Rebuilt funding panel | 679,301 rows; 5,014,495 bytes |
| Funding-panel SHA-256 | `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed` — exact match |

The 256 selected candle and funding source members were checked against the SHA-256 values and counts in the pinned recovery coverage. The deterministic raw-to-compact rebuild reproduces both committed compact panels byte-for-byte, including sorting, timestamp conversion and decimal formatting. This rules out a raw-to-compact transformation mismatch for the tested cohort.

First-failed-gate counts from the 1,184-row catalogue were: 464 explicit Stock Futures exclusions; 72 non-USDT products; 371 with fewer than 730 daily candle rows; 20 with internal daily gaps; and one incomplete candle source. The 256 remaining entries passed the frozen price/funding data gates. These are first-failed-gate counts, not a ranking or performance filter.

**Scope limitation:** this is a current-catalogue survivor cohort. The underlying catalogue's independent exhaustiveness and historical listing/delisting acceptance remain `NOT_ESTABLISHED`. The result is not proof of a complete historical MEXC universe.

## 2. Candle, volume and amount diagnostics

Across the full raw per-symbol histories for all 256 selected contracts:

- Zero duplicate timestamps and zero missing daily intervals were found.
- Zero non-positive/non-finite OHLC rows and zero OHLC-order violations were found.
- Zero zero/negative/non-finite volume rows and zero zero/negative/non-finite amount rows were found.
- There were no consecutive identical OHLC bars. The median longest consecutive-close run was 2 bars; the maximum was 4.
- The median fraction of adjacent repeated closes was 0.294%; p90 0.690%; p99 1.821%; maximum 2.560%.

The exact 731-bar common window used by the pair screen is 2024-12-07 through 2026-12-07. In that window, 158 daily close returns exceeded 50% in absolute value across 96 assets; 27 exceeded 100%, seven exceeded 150%, and four exceeded 200%. These are material market/contract-event outliers. OHLC rows were internally coherent, but a MEXC-only archive cannot establish whether each shock represents a genuine market move, a contract adjustment or another exchange-specific event. Do not silently winsorize, delete or forward-fill them. A strategy relying materially on these observations requires specific event/lifecycle review and sensitivity analysis.

### MOCA-specific inspection

`MOCA_USDT` has 879 raw daily bars from 2024-07-12 through 2026-12-07. It has no duplicate timestamps, gaps, malformed OHLC, non-positive volume/amount, or consecutive identical OHLC bars. Its longest constant-close run is two bars. Nine adjacent pairs have a repeated close (1.025% of intervals), placing it at approximately the 96.9th percentile for repeated-close frequency: elevated, but not a flat or obviously corrupted series.

Its absolute daily-return p99 is 18.91% (about the 38.7th cohort percentile); p99.9 is 72.38% (about the 89.5th percentile). Its largest positive daily move is +74.41%; its largest negative move is -32.80%. In the common study window, two positive moves exceed 50%: +74.41% on 2024-12-16 and +72.09% on 2024-12-20. On 2024-12-16, MOCA was the only cohort contract above 50%; on 2024-12-20, only ZEN and MOCA exceeded 50%. These early-sample moves are potentially influential observations and should be treated as such, not automatically labelled data errors.

**MOCA finding:** no basic candle, timestamp, volume/amount, or raw-to-compact defect was found. The two early large moves and elevated repeated-close percentile remain data/event caveats; instrument lifecycle and independent venue corroboration are not established.

## 3. Pair-screen concentration and dependence

The committed `PAIR_LEVEL_SCREEN.csv` has SHA-1 Git blob `185499b9e6a07044da464667b4d57663c94b8abf`, 32,640 unordered pairs, and two frozen pair families. Its cointegration family selected 74 pairs at the predeclared 5% Benjamini–Yekutieli threshold:

- 67/74 (90.5%) of selected pairs contain `MOCA_USDT`.
- The other seven selected pairs are listed below.
- MOCA is the largest degree node in the raw p-value screen: 176 of 255 possible MOCA pairs have symmetric raw p < 0.05 (157 have p < 0.01; 121 have p < 0.001). It is not unique: PHA has 148 raw p < 0.05 links, GAS 140 and AIXBT 138. Across the complete screen, 2,539/32,640 pairs have raw symmetric p < 0.05.
- The selected graph's next largest degrees are PHA 4, AVA 3, then several symbols with degree 2. MOCA's degree 67 is an extreme selected-hub concentration, not 67 independent observations.

An independent recomputation used `statsmodels.tsa.stattools.coint` on log-close series, `trend='c'`, `maxlag=5`, `autolag=None`, both regression directions, and the same first 438 development bars. For all 67 MOCA-selected pairs, the symmetric maximum p-value ranged from 8.98e-13 to 4.53e-6 (median 4.32e-8). Their log-price correlation ranged 0.901–0.963 (median 0.939); daily log-return correlation ranged 0.349–0.615 (median 0.556). Thus the selected relationships share very strong level and return co-movement. This is consistent with a broad common crypto/altcoin component and highly dependent hypotheses; it is not evidence that each pair has a distinct relative-value mechanism.

The all-255 MOCA check reinforces that interpretation: 176/255 symmetric raw p-values are below 0.05, while the independent level correlation median is 0.893 and daily log-return correlation median is 0.509. Strong broad co-movement is not confined to the BY-selected 67. This audit does not identify a unique economic driver or prove the cointegration null assumptions are valid.

### The 67 MOCA-linked selected relationships

The following table reports an independent two-direction Engle–Granger recomputation on the development segment. `p(sym)` is the larger of the two directional p-values; correlations are over the same first 438 daily observations. The committed BY q-values remain in `PAIR_LEVEL_SCREEN.csv`.

| Partner | p(sym) | Corr(log price) | Corr(daily log return) |
|---|---:|---:|---:|
| AVA | 8.98e-13 | 0.913 | 0.349 |
| BLUR | 7.29e-11 | 0.939 | 0.583 |
| IO | 1.26e-10 | 0.953 | 0.513 |
| ASTR | 4.39e-10 | 0.953 | 0.592 |
| WAXP | 6.18e-10 | 0.955 | 0.557 |
| GMT | 1.03e-09 | 0.939 | 0.562 |
| ID | 1.14e-09 | 0.953 | 0.586 |
| ENJ | 1.18e-09 | 0.934 | 0.572 |
| JOE | 1.37e-09 | 0.944 | 0.551 |
| ZIL | 1.95e-09 | 0.945 | 0.564 |
| EGLD | 2.64e-09 | 0.942 | 0.577 |
| SCR | 4.02e-09 | 0.958 | 0.549 |
| YGG | 4.29e-09 | 0.935 | 0.574 |
| AKT | 5.28e-09 | 0.951 | 0.567 |
| GRT | 7.68e-09 | 0.940 | 0.591 |
| POLYX | 7.69e-09 | 0.944 | 0.555 |
| WOO | 8.46e-09 | 0.942 | 0.568 |
| SAND | 1.29e-08 | 0.939 | 0.615 |
| GALA | 1.30e-08 | 0.940 | 0.612 |
| VET | 1.49e-08 | 0.946 | 0.578 |
| PIXEL | 1.74e-08 | 0.937 | 0.563 |
| THETA | 1.86e-08 | 0.950 | 0.588 |
| TLM | 2.13e-08 | 0.927 | 0.566 |
| APT | 2.40e-08 | 0.941 | 0.554 |
| ZETA | 2.40e-08 | 0.943 | 0.570 |
| PHA | 2.66e-08 | 0.963 | 0.437 |
| XEC | 2.87e-08 | 0.939 | 0.569 |
| METIS | 2.87e-08 | 0.945 | 0.576 |
| ONG | 3.15e-08 | 0.949 | 0.543 |
| POWR | 3.37e-08 | 0.950 | 0.544 |
| SAFE | 3.71e-08 | 0.947 | 0.506 |
| G | 4.10e-08 | 0.955 | 0.554 |
| SAGA | 4.31e-08 | 0.942 | 0.551 |
| DYDX | 4.32e-08 | 0.937 | 0.583 |
| 1000000BABYDOGE | 4.63e-08 | 0.905 | 0.485 |
| CELO | 4.71e-08 | 0.942 | 0.568 |
| ARKM | 5.68e-08 | 0.934 | 0.584 |
| ZRX | 5.71e-08 | 0.924 | 0.548 |
| ALICE | 5.85e-08 | 0.929 | 0.535 |
| OP | 6.65e-08 | 0.934 | 0.539 |
| XAI | 1.09e-07 | 0.934 | 0.532 |
| STEEM | 1.16e-07 | 0.950 | 0.409 |
| BICO | 1.38e-07 | 0.935 | 0.565 |
| DOT | 1.52e-07 | 0.938 | 0.574 |
| OGN | 1.53e-07 | 0.931 | 0.517 |
| RARE | 1.86e-07 | 0.929 | 0.414 |
| AEVO | 2.23e-07 | 0.925 | 0.540 |
| HOT | 2.60e-07 | 0.923 | 0.572 |
| GMX | 3.13e-07 | 0.901 | 0.504 |
| SHIB | 3.46e-07 | 0.917 | 0.572 |
| MTL | 3.69e-07 | 0.943 | 0.560 |
| ALT | 4.21e-07 | 0.915 | 0.556 |
| ETHW | 4.52e-07 | 0.942 | 0.557 |
| NOT | 6.28e-07 | 0.943 | 0.554 |
| STX | 9.11e-07 | 0.917 | 0.550 |
| MOVR | 9.20e-07 | 0.931 | 0.564 |
| COTI | 1.12e-06 | 0.936 | 0.498 |
| MINA | 1.53e-06 | 0.922 | 0.550 |
| TIA | 1.95e-06 | 0.943 | 0.558 |
| DYM | 2.39e-06 | 0.925 | 0.489 |
| DOGS | 2.55e-06 | 0.922 | 0.567 |
| DODO | 2.84e-06 | 0.932 | 0.543 |
| ILV | 3.08e-06 | 0.908 | 0.522 |
| TAIKO | 3.09e-06 | 0.938 | 0.539 |
| ATOM | 4.09e-06 | 0.922 | 0.542 |
| REZ | 4.14e-06 | 0.908 | 0.489 |
| T | 4.53e-06 | 0.930 | 0.495 |

### Seven selected pairs not containing MOCA

| Pair | Symmetric raw p | BY q |
|---|---:|---:|
| AGLD / AVA | 4.83e-6 | 0.049739 |
| AGLD / G | 4.38e-6 | 0.046290 |
| AKT / PHA | 3.66e-6 | 0.041005 |
| ALGO / GAS | 3.21e-6 | 0.036530 |
| AVA / PHA | 2.88e-6 | 0.034280 |
| CGPT / PHA | 4.20e-7 | 0.006055 |
| RARE / ZETA | 4.17e-6 | 0.044732 |

### Independent implementation spot-checks

The independent `statsmodels` two-direction calculation reproduced the committed symmetric p-values to displayed precision for a selected MOCA pair (`1000000BABYDOGE/MOCA`), a non-selected MOCA pair (`AAVE/MOCA`), a raw-significant-but-BY-rejected MOCA pair (`ADA/MOCA`), and three non-MOCA pairs (`ADA/SOL`, `BTC/ETH`, `LINK/UNI`). The directional p-values also matched as an unordered two-value set; symmetric maxima match the screen. This is an independent spot-check, not a full independent rerun of all 32,640 pair hypotheses and BY adjustment.

## 4. Interpretation and disposition

1. **No basic MOCA source-file corruption detected.** Exact raw-member hashes, candle/funding panel rebuild hashes, timestamps, OHLC, volume and amount checks passed. This does not establish historical instrument lifecycle completeness or rule out an exchange-wide price/contract adjustment.
2. **The pair screen is dominated by common-factor exposure and shared observations.** MOCA is a high-degree node, but several other contracts also have many low raw p-values. All 67 selected MOCA relationships use the same MOCA series and the same period; they are not independent confirmations. Strong common price and return correlations can make the screen look like dozens of pair edges without supplying a distinct relative-value mechanism.
3. **Outlier and market-event influence remains unresolved.** MOCA has two early +70% daily moves; 20 of the 67 partners have at least one >50% daily move in the common window, and five have a >100% move. These do not show malformed OHLC rows, but a MEXC-only source cannot classify each as normal price discovery versus contract/event adjustment.
4. **No pair passed the already-frozen validation.** The pair experiment reported 74 development BY candidates and zero passing its validation, stability, exposure and cost gates. Its nominal final holdout was compromised by earlier output exposure and was correctly left unused in the final run. Do not reopen it or search for a winning pair within this screen.
5. **No parameter or sample change is justified.** Do not remove MOCA, winsorize extreme returns, modify the Engle–Granger test or FDR method, adjust pair thresholds, or rerun the pair screen to force a candidate.

**Final classification:** raw data integrity for this fixed cohort = **PASS for audited file/schema/continuity checks**; historical MEXC universe/source acceptance = **NOT_ESTABLISHED**; MOCA-linked pair relationships = **common-factor / cross-hypothesis dependence suspected, mechanism unresolved**; pair strategy validation = **no candidate promoted**.

## 5. Evidence references

- Recovery artifact: run [47902763003](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/47902763003), artifact `16097339015`, SHA above.
- Pair screen: [PAIR_LEVEL_SCREEN.csv](PAIR_LEVEL_SCREEN.csv) (blob `185499b9e6a07044da464667b4d57663c94b8abf`).
- Pair strategy outcome: [RESULTS.md](RESULTS.md) and [RESULTS.json](RESULTS.json).
- Frozen pair audit task: [MEXC-PAIR-CANDIDATE-DATA-QUALITY-AUDIT-2026-12-08.md](../../../tasks/MEXC-PAIR-CANDIDATE-DATA-QUALITY-AUDIT-2026-12-08.md).

No forward portfolio, paper simulation, new data-capture workflow, MEXC request, live trading, or external automation was created or modified.
