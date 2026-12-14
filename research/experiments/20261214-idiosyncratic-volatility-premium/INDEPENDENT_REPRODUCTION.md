# Independent reproduction — idiosyncratic-volatility premium

The primary calculation used a pandas-based panel construction and grouped rolling calculations. The independent reproduction used a materially separate standard-library/NumPy path:

1. Open the pinned ZIP with `zipfile`; verify the archive SHA-256 and ZIP CRC.
2. Parse the raw MEXC catalogue and coverage CSV with the standard library.
3. Rebuild the 1,167-member eligibility predicate independently.
4. Verify each eligible candle member SHA-256 and parse each gzip CSV using `gzip` and `csv.DictReader`.
5. Build dense per-symbol NumPy arrays; derive only consecutive-day log returns.
6. Build leave-one-out peer returns from raw `typeLabel × quoteCoin` group sums/counts; derive residuals.
7. Compute 60-day residual volatility, five-day residual momentum, 60-day peer beta and next-five-day residual targets using NumPy sliding windows.
8. Apply the fixed group/date minimum of 20; calculate date-first rank IC, quintile spread and conditional cross-sectional slope.
9. Re-run the 5,000-replication circular seven-date bootstrap with the frozen seeds.

## Reproduced values

| Metric | Primary | Independent |
|---|---:|---:|
| Eligible contracts | 1,167 | 1,167 |
| Verified candle members | 1,167 | 1,167 |
| Candle rows | 619,271 | 619,271 |
| Feature-ready symbols | 989 | 989 |
| OOS rankable symbols | 964 | 964 |
| OOS rows | 357,071 | 357,071 |
| OOS dates | 702 | 702 |
| Mean rank IC | 0.06538693451181418 | 0.06538693451181418 |
| Rank-IC 95% interval | [0.04623572831482295, 0.08408392309423474] | [0.04623572831482295, 0.08408392309423474] |
| Low-minus-high spread | 0.00750175738227822 | 0.00750175738227820 |
| Conditional log-idio-vol slope | −0.003794804255823568 | −0.003794804255823558 |
| Slope 95% interval | [−0.005995980938213005, −0.001662788437458002] | [−0.005995980938213005, −0.001662788437458002] |

Rank inputs were rounded to 12 decimal places before average-rank calculation to make tie handling invariant to harmless floating-point differences between the rolling implementations. Maximum difference in primary/independent date-level rank IC after this rule: zero. Maximum differences in other principal statistics are below (3\times10^{-17}).

**Result: independent reproduction PASS.** This is a numerical reproduction, not an independent data-source acceptance audit. Source and historical-universe acceptance remain NOT_ESTABLISHED.
