# Independent reproduction — MEXC funding interval normalization

**Status: PASS.** A separate parser and calculation path independently reproduced the frozen primary estimate, chronological splits, event counts, timestamp integrity and per-member input hashes.

## Independent calculation path

`independent_reproduce.py` reopens the pinned ZIP, repeats the SHA-256 and ZIP-CRC checks, rebuilds the exact MEXC cross-margin cohort from `raw/contract_detail.json`, and verifies every cohort candle and funding file against `coverage.csv`. It decompresses the funding panels with Python's gzip module and uses pandas `Series.diff()` to derive immediately preceding settlement intervals. It then uses `DataFrame.groupby(['symbol','date']).agg(...)` to build symbol-date means.

The independent weighted two-way fixed-effect projection uses pandas `groupby(...).transform('sum')` alternating projections. Cluster sums are independently accumulated with pandas `groupby` over symbol, date and symbol-date keys. This differs from the primary analysis' standard-library CSV parser, per-symbol dictionary aggregation, NumPy `bincount` projections and score accumulation.

## Reproduction results

| Statistic | Primary | Independent | Difference |
|---|---:|---:|---:|
| Eligible event intervals | 1,801,193 | 1,801,193 | 0 |
| Symbol × date cells | 362,960 | 362,960 | 0 |
| Symbols | 1,164 | 1,164 | 0 |
| Dates | 540 | 540 | 0 |
| Full-sample coefficient | −0.240898871299 | −0.240898871299 | <1e−12 |
| Two-way clustered SE | 0.042253986188 | 0.042253986188 | <1e−12 |
| 95% lower bound | −0.323901543791 | −0.323901543791 | <1e−12 |
| 95% upper bound | −0.157896198807 | −0.157896198807 | <1e−12 |
| Within partial R² | 0.019416112550 | 0.019416112550 | <1e−12 |
| Weighted within-feature variance | 0.076189169034 | 0.076189169034 | <1e−12 |

The independent train estimate was −0.093058168945 (95% interval [−0.183460150758, −0.002656187132]); holdout estimate was −0.565501594376 (95% interval [−0.695419955739, −0.435583233014]). Event counts by duration also match exactly: 124,911 one-hour, 1,213,247 four-hour and 463,035 eight-hour observations.

Archive SHA-256 matched `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC passed; all 1,167 candle and 1,167 funding member hashes matched. The independent parse found 1,808,234 funding rows, zero invalid rows, zero duplicate timestamps, zero backwards timestamps and 5,874 irregular consecutive gaps outside the frozen 1/4/8-hour grid.

## Interpretation

The independent result confirms **TEST_COMPLETED_REJECT** under the frozen rule. It is a descriptive event-measurement association only. It does not establish a real-time predictor, causal mechanism, carry return or tradable alpha; funding settlement timestamps do not prove publication/availability time. Source and historical-universe acceptance remain **NOT_ESTABLISHED**.
