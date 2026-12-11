# Independent audit — cross-sectional commonality forecast

**Status: PASS — primary result reproduced independently.**

The audit used the same pinned MEXC acquisition ZIP but a separate implementation path:

1. Recomputed the artifact SHA-256, ZIP CRC, manifest run ID and coverage-file SHA-256.
2. Reapplied the exact Trend Quality active cross-margin predicate to the raw catalogue (1,167 symbols).
3. Rehashed every eligible candle and funding archive member and reconciled decompressed row counts to coverage: 2,334 member checks; 619,271 candle rows; 1,808,234 funding rows. All funding counts matched reported totals and `funding_count_reconciliation=PASS`.
4. Read the persisted daily design matrix independently with pandas and estimated both models using statsmodels OLS.
5. Recomputed training-only correlation standardization, Duan smearing factors, OOS predictions, QLIKE and the 5,000-draw seven-day circular bootstrap.
6. Independently reconstructed five rolling average-correlation features using the full pairwise correlation matrix and compared them with the primary fast identity.

| Metric | Primary | Independent |
|---|---:|---:|
| Baseline QLIKE | 1.1768974970885362 | 1.1768974970886645 |
| Augmented QLIKE | 1.6037021452157967 | 1.6037021452159783 |
| Difference | 0.4268046481272603 | 0.42680464812731406 |
| 95% interval lower | 0.25855726574494503 | 0.25855726574497107 |
| 95% interval upper | 0.6443403820868975 | 0.6443403820869966 |

The maximum direct-pairwise versus fast-identity feature difference over five spot-check windows was 1.11e-16. Training/OOS sample sizes and dates matched exactly. No 256-panel candle indices 584–730 were accessed.

The result and **TEST_COMPLETED_REJECT** disposition are preserved. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. Forecast diagnostics are not trading alpha.
