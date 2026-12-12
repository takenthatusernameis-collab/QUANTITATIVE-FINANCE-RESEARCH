# Results — signed-shock asymmetry → forward downside semivariance

**Disposition: TEST_COMPLETED_INCONCLUSIVE.** Exploratory forecast diagnostic only; not trading alpha or causal evidence.

## Source and universe
- Exact MEXC archive: run 48133793141 / artifact 16212166674.
- ZIP SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC passed.
- Raw catalogue: 1,180 perpetuals; exact active cross-margin predicate: 1,167 eligible.
- Membership retained: crypto 776, equity 162, commodity 22, FX 6, unclassified 201.
- Quote membership: USDT 1,095; USDC 41; USD1 21; USD 10.
- 1,165 eligible symbols had candle rows; two had none. Six malformed rows were quarantined in the source artifact and not repaired.
- Model-ready: 160 symbols, 107,023 training rows, 169,760 OOS predictions over 1,061 dates (2024-01-08 to 2026-12-03).

## Forecast comparison
| Metric | Baseline | Signed-shock augmented |
|---|---:|---:|
| Date-first mean OOS QLIKE | -3.9830605615 | -3.9726838992 |

- Augmented-minus-baseline loss: **+0.0103766623** (worse).
- 95% circular seven-date block interval: **[-0.0005522044, +0.0231535680]**.
- 5,000 replications; seed 20261212.
- Median per-symbol negative-shock coefficient: +0.017084 (per 1 percentage-point shock).
- Median positive-shock coefficient: +0.045883.
- Negative-shock coefficient positive for 73.1% of fitted symbols; positive-shock coefficient positive for 89.4%.

The augmented model's point estimate is worse, but the block interval crosses zero. The frozen incremental forecast claim is therefore inconclusive, not advanced and not statistically rejected.

## Readiness
All 1,167 eligible contracts remain in universe membership. OOS-ready symbols: crypto 131, unclassified 28, commodity 1; equity and FX did not meet the 100-training-observation model rule. OOS quote groups: USDT 158 symbols / 167,638 rows; USD 2 / 2,122 rows. No cross-quote aggregation was performed.

## Procedural limitation
The model specification was settled in-session before fitting, but the written plan was persisted after the calculation. There is no independently timestamped pre-outcome preregistration; this result is explicitly exploratory.

## Limitations
- Current-active survivor cohort; not a point-in-time historical universe.
- Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.
- OOS period and underlying archive have been inspected in prior research; this is chronological exploratory evidence, not pristine confirmation.
- The downside target is zero on some observations; forecasts are strictly positive and QLIKE is computed as log(mu)+y/mu.
- This is not a causal leverage-effect estimate, strategy return, trading alpha or execution-cost test.
- No funding predictor was used; funding settleTime is not availability time.
