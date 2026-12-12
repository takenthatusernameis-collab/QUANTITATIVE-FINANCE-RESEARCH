# Independent audit — MEXC maxLeverage / RV30 calibration

## Independent method

The primary runner reads the archive with Python's gzip/CSV modules and computes the fixed-effects OLS and HC3 sandwich covariance directly with NumPy. The independent runner rebuilds the exact 1,167-member cohort and 1,100-contract sample directly from the original ZIP using pandas, then estimates both models with statsmodels OLS and `cov_type="HC3"`. It does not import the primary runner or consume its sample CSV/results.

## Reproduction

| Output | Primary | Independent | Absolute difference |
|---|---:|---:|---:|
| Ready sample | 1,100 | 1,100 | 0 |
| Baseline adjusted R² | 0.21272508816918145 | 0.21272508816918145 | <1e-16 |
| Augmented adjusted R² | 0.22124865126611049 | 0.22124865126611037 | 1.2e-16 |
| log(maxLeverage) coefficient | -0.18018607519446977 | -0.18018607519446864 | 1.2e-15 |
| HC3 standard error | 0.05552950704543481 | 0.055529507045425835 | 9.0e-15 |
| HC3 p-value | 0.0011750392933646795 | 0.0011750392933625978 | 2.1e-15 |
| Spearman rho | 0.02747711882599865 | 0.02747711882599865 | 0 |

The 95% HC3 interval also matches to floating-point precision. The primary runner was executed twice from the same ZIP; the two result JSON files were byte-identical (SHA-256 `63b5d55f5bf1319d6ac9f62a9cb446d4f0dd035e02e4a4cd55991be2d5301fa8`).

## Integrity

- Original archive SHA-256 matched the frozen value.
- ZIP CRC test passed.
- All 1,180 candle gzip-member SHA-256 values matched their exact `coverage.csv` entries (0 mismatches). Both committed runners now enforce this check before analysis.
- Raw catalogue contained 1,180 unique perpetual records.
- Exact active cross-margin predicate reconstructed 1,167 unique symbols.
- 1,100 had the exact 31 closes needed for 30 consecutive returns through 2026-12-07.
- All 1,100 had positive catalogue maxLeverage and finite positive RV30.
- All quote denominations and raw typeLabel values represented in the ready sample were retained.

## Audit conclusion

The primary numerical result is independently reproduced. The inferential finding is conditional on raw typeLabel and quote fixed effects. The unadjusted Spearman correlation is not significant. The study remains exploratory and contemporaneous; the current snapshot does not establish historical maxLeverage values. HC3 handles heteroskedasticity but not cross-sectional dependence across contracts, so the nominal p-value may overstate precision. No causal, predictive or trading-alpha claim is supported.
