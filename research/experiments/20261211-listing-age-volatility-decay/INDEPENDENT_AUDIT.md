# Independent numerical audit

The primary runner uses pandas-independent standard-library ZIP/CSV/gzip parsing plus NumPy for the frozen bootstrap. A second calculation path was separately executed using Python standard-library CSV/gzip parsing, explicit timestamp dictionaries, direct OHLC checks, and scalar `math.log` / sum-of-squares calculations.

| Check | Primary | Independent |
|---|---:|---:|
| Exact active cross-margin cohort | 1,167 | 1,167 |
| Missing/zero openingTime | 297 | 297 |
| Incomplete 15-bar event window | 79 | 79 |
| Eligible events | 791 | 791 |
| Mean log variance ratio | 0.241129847448012 | matched within 1.9e-13 |
| Median log variance ratio | 0.279031150775545 | matched within floating-point tolerance |
| Positive / negative | 473 / 318 | 473 / 318 |

The analysis runner was executed twice from the same pinned archive; the resulting JSON files were byte-identical. Archive SHA-256 and ZIP CRC were checked before analysis.

The independent implementation reconstructed each event ratio from raw CSV values rather than reusing the runner's event rows. The bootstrap was then applied to the independently reconstructed ordered vector with the frozen seed and settings. The 95% interval and one-sided bootstrap p-value matched the primary calculation.

This audit establishes arithmetic reproducibility for the selected current-active cohort only. It does not resolve historical survivorship, openingTime provenance across all historical versions, omitted delisted contracts, or causal identification.