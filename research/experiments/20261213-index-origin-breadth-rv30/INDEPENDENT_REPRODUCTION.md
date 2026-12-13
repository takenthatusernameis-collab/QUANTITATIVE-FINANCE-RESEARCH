# Independent reproduction — index-origin breadth and RV30

A separate pandas/statsmodels implementation was written after the preregistration. It independently parsed the JSON catalogue and coverage CSV, recomputed all 1,167 active cross-margin symbols, verified each candle-member SHA-256, selected the exact 31-bar UTC window, built the fixed-effect model through formula design matrices, used statsmodels HC3 covariance, and performed its own within-stratum residualized-feature permutation.

| Metric | NumPy primary | pandas/statsmodels independent |
|---|---:|---:|
| Estimation n | 1,087 | 1,087 |
| Coefficient | +0.17594858711814113 | +0.17594858711813086 |
| HC3 SE | 0.030276122959225958 | 0.030276122959225958 |
| 95% CI lower | +0.11660847652655201 | +0.11660847652654174 |
| 95% CI upper | +0.23528869770973024 | +0.23528869770971997 |
| Two-sided p | 6.192899304480193e-9 | 6.192899277908298e-9 |
| Baseline adjusted R² | 0.23494547973568114 | 0.2349454797356808 |
| Augmented adjusted R² | 0.26233355975839834 | 0.26233355975839834 |
| Permutation two-sided p | 0.0001999600079984003 | 0.0001999600079984003 |
| Permutation negative-tail p | 1.0 | 1.0 |
| Maximum leverage | 0.10083687967433583 | 0.1008368796743347 |
| Candle-member hashes | 1,167 | 1,167 |

The coefficient difference is approximately 1.0e-14. Both implementations reproduce the same opposite-direction positive association and the frozen REJECT disposition.

The permutation test is conditional on the predeclared typeLabel × quoteCoin strata and is not a correction for every possible cross-contract dependence structure. HC3 also does not fully address common market shocks. Independent reproduction establishes numerical consistency, not causal identification or external validity.
