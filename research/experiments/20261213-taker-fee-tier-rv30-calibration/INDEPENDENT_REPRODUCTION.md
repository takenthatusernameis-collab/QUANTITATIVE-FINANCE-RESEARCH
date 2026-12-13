# Independent reproduction — taker-fee tier / RV30

A materially separate standard-library CSV/gzip and NumPy implementation was used, without pandas or statsmodels. It independently reopened the pinned ZIP, rebuilt the 1,167-member cohort from raw catalogue fields, verified all 1,167 candle-member SHA-256 hashes, parsed the exact 31-close window, rebuilt the 1,100 model-ready observations and reconstructed the OLS and HC3 sandwich covariance.

| Quantity | Primary | Independent |
|---|---:|---:|
| Cohort | 1,167 | 1,167 |
| Model-ready | 1,100 | 1,100 |
| Fee coefficient | −0.7070819073607395 | −0.7070819073607387 |
| HC3 SE | 0.12902156410268176 | 0.12902156410267865 |
| 95% lower | −0.9599595262310217 | −0.9599595262310148 |
| 95% upper | −0.45420428849045735 | −0.4542042884904627 |
| Adjusted R² augmented | 0.03180496231767871 | 0.03180496231767871 |
| Permutation p | 0.0001999600079984003 | 0.0001999600079984003 |

The independent implementation used the same deterministic seed and exact five eligible permutation strata. All reported primary quantities matched to floating-point precision. It also reproduced the maximum leverage (0.1024619484337669).

The independent runner is [independent_reproduce.py](independent_reproduce.py). The primary runner is [analyze.py](analyze.py).

This validates arithmetic and data reconstruction, not the economic interpretation, historical fee schedule, causal identification, historical-universe completeness or tradable alpha.
