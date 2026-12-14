# Independent reproduction — activity autocorrelation → forward RV

**Status: PASS for sample counts and daily loss series.**

The independent implementation re-read the exact ZIP from the original artifact, used Python's standard-library `zipfile`, `gzip` and `csv` readers, and reconstructed the active cross-margin predicate from the raw contract-detail response. It did not use the primary pandas groupby or rolling-window implementation.

It explicitly enumerated each eligible symbol's daily observations, required consecutive UTC timestamps, computed the 20-bar log-amount lag-one Pearson correlation, formed HAR-RV1/RV5/RV22 controls and the five-return forward squared-return sum, fitted per-symbol OLS on training observations only, and calculated the training smearing factor.

| Check | Primary | Independent |
|---|---:|---:|
| Model-ready symbols | 160 | 160 |
| Training rows | 105,491 | 105,491 |
| OOS rows | 170,196 | 170,196 |
| OOS dates | 1,068 | 1,068 |
| Baseline mean date QLIKE | 0.668820941548 | 0.668820941548 |
| Augmented mean date QLIKE | 0.694735672198 | 0.694735672201 |

Maximum absolute difference across the 1,068 daily baseline/augmented loss means: 6.51e-10. Difference in aggregate mean augmented-minus-baseline QLIKE: approximately 3.1e-12.

The independent implementation therefore reproduces the primary sample and forecast-loss conclusion. It is computationally independent on the same pinned archive, not an independent market sample or external replication.
