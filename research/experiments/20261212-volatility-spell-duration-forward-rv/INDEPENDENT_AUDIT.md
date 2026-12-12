# Independent reproduction — volatility-spell duration test

`independent_reproduce.py` is a separate standard-library/NumPy implementation. It does not import the primary feature, fitting or evaluation functions. It independently verifies the pinned archive SHA-256 and ZIP CRC, reads the MEXC contract catalogue and coverage file, rebuilds the exact eligibility set and candle data, calculates returns/rolling features/spell age/forward targets, fits per-symbol models and recomputes QLIKE plus the circular seven-date bootstrap.

| Quantity | Primary | Independent | Absolute difference |
|---|---:|---:|---:|
| Eligible instruments | 1,167 | 1,167 | 0 |
| Model-ready instruments | 149 | 149 | 0 |
| Training observations | 85,870 | 85,870 | 0 |
| OOS observations | 159,132 | 159,132 | 0 |
| OOS dates | 1,068 | 1,068 | 0 |
| Baseline mean date-first QLIKE | 0.6874411358996959 | 0.6874411358996960 | 1.11e-16 |
| Augmented mean date-first QLIKE | 0.7140655541957392 | 0.7140655541957396 | 3.33e-16 |
| Augmented-minus-baseline | 0.02662441829604334 | 0.02662441829604348 | 1.42e-16 |
| Relative worsening (%) | 3.872974267272844 | 3.872974267272866 | 2.22e-14 |
| Bootstrap 95% lower | 0.019453773150216076 | 0.019453773150216076 | 0 |
| Bootstrap 95% upper | 0.03505852753223415 | 0.03505852753223424 | 9.02e-17 |

Both implementations show baseline ranks 4/4 for all 149 symbols and augmented ranks 5/5 for all 149; no rank-deficient symbols. Median spell-age coefficients and their positive share match to floating-point precision. Both return TEST_COMPLETED_REJECT.

Five deterministic tests pass: (1) the q75 threshold uses exactly the prior 126 RV5 values; (2) equality to the threshold is not a high state and a low day resets duration; (3) a gap resets spell age and requires a fresh threshold warm-up; (4) the target uses t+1 through t+5 and predictors at t are unchanged by altering later closes; (5) a nonconsecutive daily timestamp invalidates the return and subsequent rolling windows.

The primary results were regenerated a second time byte-for-byte. The updated audit run additionally records per-symbol OLS rank and singular values and rejects invalid numerical forecasts; its metrics are unchanged. The source remains a current-catalogue survivor cohort, not an accepted point-in-time historical universe. This is forecast-only and not trading alpha.
