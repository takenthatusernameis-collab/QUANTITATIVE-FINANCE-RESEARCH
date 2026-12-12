# Independent reproduction audit

A second implementation was written separately from the primary pandas pipeline. It parses ZIP members with Python's standard-library zipfile, gzip and csv, constructs consecutive-return windows directly, performs per-symbol least-squares fits, and independently aggregates daily QLIKE and repeats the circular seven-date bootstrap.

| Quantity | Primary | Independent |
|---|---:|---:|
| Valid feature/target rows | 577,319 | 577,319 |
| OOS symbols | 160 | 160 |
| OOS dates | 1,068 | 1,068 |
| Baseline QLIKE | 0.6707189020417051 | 0.6707189020417053 |
| Augmented QLIKE | 0.6945483476119889 | 0.6945483476119888 |
| Delta | 0.02382944557028367 | 0.02382944557028362 |
| 95% interval lower | 0.012550751263299645 | 0.012550751263299586 |
| 95% interval upper | 0.036632383772680244 | 0.036632383772680195 |
| Median DD20 coefficient | 0.43086322499869595 | 0.4308632249986958 |

Numerical differences are floating-point noise. Both paths use the same pinned source bytes but distinct data-ingestion and feature-construction implementations. Independent reproduction passed.

The audit does not establish historical-universe completeness, point-in-time historical membership, or tradable alpha.
