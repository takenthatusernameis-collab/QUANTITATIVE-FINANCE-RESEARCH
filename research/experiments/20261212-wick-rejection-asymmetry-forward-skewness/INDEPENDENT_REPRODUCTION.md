# Independent reproduction

A materially separate implementation used standard-library ZIP/gzip/CSV parsing and NumPy least squares, rather than the primary pandas pipeline. It independently reconstructed the exact 1,167-symbol predicate, removed the six timestamp-specific quarantined rows, required exact UTC-day adjacency, rebuilt the 22-return historical-skewness predictor and five-return forward-skewness target, standardized wick imbalance on training observations only, and refit both OLS specifications.

| Quantity | Primary | Independent |
|---|---:|---:|
| Ready symbols | 160 | 160 |
| Training rows | 105,863 | 105,863 |
| OOS rows | 170,880 | 170,880 |
| OOS dates | 1,068 | 1,068 |
| Baseline MSE | 0.4279430274924305 | 0.4279430274924305 |
| Augmented MSE | 0.4287798408550656 | 0.4287798408550656 |
| Delta | 0.0008368133626350889 | 0.0008368133626350892 |
| 95% interval | [0.0006169812377375634, 0.0010653909852730958] | [0.0006169812377375662, 0.001065390985273099] |
| Median coefficient | 0.008474361489440488 | 0.008474361489440481 |
| Positive coefficient share | 0.60625 | 0.60625 |

The only differences are floating-point rounding. The archive SHA-256 and ZIP CRC passed. Every candle and funding gzip member matched its coverage-file SHA-256 and row count (2,360/2,360). The independent implementation did not use the primary output file.

The primary and independent source scripts were created before their respective execution. Their local SHA-256 values were:
- Primary: `04586dd50d05623e455aa76273d833e7109145fc63e7851ac17b4ce867c2430a`.
- Independent: `df5eb0e6d9aec11013597fd4a7b9280c915aef5d0b7792ffe61fc1f1a5476615`.

The analysis scripts were executed from the local verified archive. The repository records the method and numerical reproduction; the local scripts were not copied into the repository during this commit.
