# Independent numerical audit — maintenance margin / downside semivariance

## Independent path

The independent reconstruction reads `raw/contract_detail.json`, `coverage.csv` and each required candle gzip member directly from the pinned ZIP using the standard-library JSON/CSV/gzip/ZIP readers. It rebuilds the exact eligibility predicate and 31-close window, then constructs the fixed-effect design matrix and computes least squares, adjusted R² and HC3 sandwich covariance directly with NumPy. It does not import the primary pandas/statsmodels result objects.

## Reproduction

| Output | Primary pandas/statsmodels | Independent NumPy | Difference |
|---|---:|---:|---:|
| Ready sample | 1,100 | 1,100 | 0 |
| Baseline adjusted R² | 0.2834653076828395 | 0.2834653076828397 | <3e-16 |
| Augmented adjusted R² | 0.3141096363565281 | 0.3141096363565280 | <2e-16 |
| log(maintenanceMarginRate) coefficient | −0.6058070192047444 | −0.6058070192041284 | 6.2e−13 |
| HC3 standard error | 0.0869888534473461 | 0.0869888534472866 | 6.0e−14 |
| HC3 p-value | 3.3029546257326397e−12 | 3.3029546252714982e−12 | 4.6e−22 |

The independent implementation explicitly handles the one leverage-one singleton fixed-effect row: its residual is below 4e−14, so its HC3 meat contribution is set to zero rather than allowing numerical 0/0. The coefficient, adjusted R² and HC3 standard error reproduce to floating-point precision.

The stratified residual-permutation calculation was independently reproduced from the fixed residual vectors using 5,000 seeded within-stratum permutations; p-value = 0.00019996.

## Integrity checks

- Pinned ZIP SHA-256 exact match.
- ZIP CRC test passed.
- 1,180 unique catalogue symbols.
- Exact eligibility predicate yielded 1,167 unique active cross-margin contracts.
- 1,100 had exactly 31 consecutive valid closes in the frozen date window.
- No missing dates were filled, interpolated or repaired.
- All category and quote groups were retained; 67 non-ready instruments remain members of the declared cohort.
- No protected separate 256-panel indices 584–730 were accessed.

## Audit conclusion

Numerical reproduction passed. The result remains exploratory because a preliminary descriptive regression preview preceded the final conditional specification. Cross-sectional dependence, omitted contract attributes, risk-tier construction, current-survivor selection and the absence of historical margin snapshots prevent causal or confirmatory interpretation. No forecast or trading-alpha claim is supported.
