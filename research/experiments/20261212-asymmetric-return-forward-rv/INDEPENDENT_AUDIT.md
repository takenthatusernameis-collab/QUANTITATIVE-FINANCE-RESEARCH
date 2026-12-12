# Independent reproduction audit

**Status: PASS.** The independent implementation is [independent_reproduce.py](independent_reproduce.py). It uses Python standard-library ZIP/JSON/CSV/gzip parsing and NumPy linear algebra. It does not import the primary pandas analysis or consume its intermediate predictions.

## Independent checks

- Recomputed the full source ZIP SHA-256 before parsing.
- Rebuilt the exact 1,167-member MEXC active cross-margin predicate from the raw contract catalogue.
- Applied the exact timestamp-level quarantine and consecutive-UTC-day rule.
- Rebuilt rolling RV1/RV5/RV22 and the next-five-return total RV target from raw per-symbol candle files.
- Refit both per-symbol models from training rows only; verified full ranks 4/4 and 5/5 for all 160 model-ready symbols.
- Recomputed smearing factors, positive forecasts, QLIKE, equal-symbol within-date aggregation and equal-date OOS aggregation.
- Re-ran the 5,000-replication circular seven-date bootstrap with the frozen seed.

## Reproduction comparison

| Metric | Primary | Independent |
|---|---:|---:|
| Eligible contracts | 1,167 | 1,167 |
| Model-ready symbols | 160 | 160 |
| Training rows | 105,491 | 105,491 |
| OOS rows | 170,196 | 170,196 |
| OOS dates | 1,068 | 1,068 |
| Baseline QLIKE | 0.7286533082150248 | 0.7286533082150250 |
| Augmented QLIKE | 0.7264693158669214 | 0.7264693158669215 |
| Difference | −0.0021839923481034224 | −0.0021839923481033956 |
| 95% interval lower | −0.0039349379042512705 | −0.003934937904251264 |
| 95% interval upper | −0.00047763994786897745 | −0.00047763994786896753 |
| Median signed-return coefficient | 0.38190235643882636 | 0.3819023564388266 |

Differences are floating-point summation noise only. The disposition is unchanged: TEST_COMPLETED_ADVANCE under the frozen forecast criterion.

This audit establishes reproducibility of the computation on the pinned artifact. It does not establish historical-universe completeness, external source acceptance, causality or trading alpha.
