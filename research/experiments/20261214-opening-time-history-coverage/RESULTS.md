# Results — MEXC opening-time metadata and observed-history coverage

**Disposition: TEST_COMPLETED_ADVANCE (operational/source-coverage diagnostic only).**  
**Pre-outcome freeze:** [PREREGISTRATION.md](PREREGISTRATION.md), committed first at `496bc3622f9ec32d295508d61dc08b9bb3e16678`.  
**Not a forecast, causal claim, market alpha or trading strategy.**

## Source integrity and cohort

- Pinned run: 48133793141; artifact: 16212166674.
- Exact ZIP SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC passed.
- Catalogue: 1,180; exact active cross-margin perpetual cohort: 1,167.
- All 1,167 eligible candle-member and 1,167 eligible funding-member SHA-256 hashes independently verified.
- Active-cohort candle rows in coverage: 619,271; funding rows: 1,808,234.
- Two active-cohort contracts have zero candle rows; six malformed OHLCV rows remain quarantined and are excluded from the validated-row outcome, not repaired.
- All categories, quote denominations, settlement denominations and ragged histories remain in cohort accounting.

## Coverage by current opening-time metadata

| Current snapshot field | Contracts | Mean validated candle rows | Median |
|---|---:|---:|---:|
| Opening time present | 870 | 255.37 | 174 |
| Opening time absent | 297 | 1,337.02 | 1,311 |

The unadjusted mean difference (known minus unknown) is −1,081.66 validated daily rows; the median difference is −1,137 rows.

## Primary stratified result

The frozen inference compares known versus unknown opening-time groups within mixed raw `typeLabel × quoteCoin` strata. Four mixed strata contain 1,139 contracts. The remaining 28 contracts belong to strata with only one opening-time group and remain in total cohort accounting but do not identify the within-stratum contrast.

- Stratum-weighted mean difference (known minus unknown): **−764.364 validated daily rows**.
- 10,000 within-stratum label permutations; two-sided p-value: **0.00009999** (Monte Carlo minimum resolution 1/10,001).
- 10,000 stratified contract-bootstrap replications; primary standard-library 95% interval: **[−809.05, −717.97] rows**.
- Independent pandas/NumPy reproduction: same point estimate and permutation p-value; 95% bootstrap interval **[−808.95, −719.39] rows**.

Mixed strata:

| Raw typeLabel | quoteCoin | N | Known | Unknown |
|---|---|---:|---:|---:|
| 0 | USD | 10 | 8 | 2 |
| 0 | USDC | 36 | 31 | 5 |
| 0 | USDT | 697 | 419 | 278 |
| 2 | USDT | 396 | 384 | 12 |

The directional prediction is supported under the frozen rule. The diagnostic advances only as evidence that current opening-time metadata is strongly associated with observed-history coverage in this pinned survivor cohort.

## Interpretation and limitations

The result is consistent with known opening times being more common among contracts with shorter observed histories. It does **not** prove that openingTime is a complete or historically accurate listing timestamp, that contracts without openingTime are older, or that candle inception equals listing. The acquisition begins on 2021-01-01, is left-censored, and the current catalogue is not a delisting archive.

Only four mixed `typeLabel × quoteCoin` strata identify the adjusted contrast. The permutation and bootstrap are contract-level diagnostics; common market history and catalogue selection may still induce dependence. The result is not used to exclude any asset, redefine the universe, or change historical eligibility.

Source acceptance and historical-universe acceptance remain **NOT_ESTABLISHED**. No predictive mechanism, portfolio, trading alpha, paper simulation or live strategy is advanced.
