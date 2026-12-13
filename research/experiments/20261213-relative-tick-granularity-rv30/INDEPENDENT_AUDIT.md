# Independent audit — relative tick granularity / RV30

**Status: PASS for numerical reproduction; inference remains exploratory.**

The primary path used pandas, statsmodels HC3 and SciPy rank correlation. The independent path used Python standard-library ZIP/JSON/GZIP/CSV parsing, explicit NumPy dummy-matrix construction, NumPy least squares, an independently coded HC3 sandwich covariance and a separately executed 5,000-replication residual permutation.

Both paths independently checked the exact archive SHA-256 and ZIP CRC, reconstructed 1,167 eligible contracts, verified all 1,167 selected raw candle-member SHA-256 values against `coverage.csv`, and required the same 31 exact UTC dates for the 1,100 model-ready symbols. No missing dates were filled, no returns bridged a gap, and no quarantined row was repaired.

| Quantity | Primary | Independent |
|---|---:|---:|
| Eligible cohort | 1,167 | 1,167 |
| Model-ready N | 1,100 | 1,100 |
| Baseline adjusted R² | 0.3374301432 | 0.3374301432 |
| Augmented adjusted R² | 0.3529439277 | 0.3529439277 |
| Added-feature coefficient | +0.1801461165 | +0.1801461165 |
| HC3 SE | 0.0422584009 | 0.0422584009 |
| Permutation p | 0.0001999600 | 0.0001999600 |

Permutation null quantiles and stratum sizes also matched to floating-point precision. The independent rank implementation reproduced Spearman rho to displayed precision.

## Limitations

This is a one-date catalogue metadata cross-section. It cannot establish the historical price tick in force during the preceding 30 return intervals. The largest two permutation strata contain 687 and 339 observations; several strata are tiny. Within-stratum exchangeability and independent-contract assumptions are imperfect because contracts share market shocks and quote/currency factors. The nominal p-values should not be read as causal or confirmatory significance.

The directional prediction was positive? No: it was frozen as negative. The positive estimate contradicts it; the test is therefore REJECT under the committed rule, despite higher adjusted R².
