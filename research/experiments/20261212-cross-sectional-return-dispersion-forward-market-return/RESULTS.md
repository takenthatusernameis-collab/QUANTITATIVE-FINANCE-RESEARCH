# Cross-sectional return dispersion → five-session aggregate cohort return

**Disposition: TEST_COMPLETED_REJECT**  
**Claim class:** Forecast-only; not trading alpha or causal evidence.  
**Source:** MEXC run 48133793141 / artifact 16212166674.  
**Artifact SHA-256:** `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.

## Frozen design

See [pre-outcome freeze](PREREGISTRATION.md). The selected hypothesis predicted a negative relation between same-day cross-sectional variance of daily log returns and the next five-session equal-weighted mean log return, controlling for trailing market return. The primary metric was date-first MSE; improvement is baseline MSE minus augmented MSE.

The separately frozen dispersion → forward-market-RV candidate required at least 500 signal-ready contracts per date. It produced 394 eligible dates, all beginning 2025-11-05, and **zero training dates** through 2023-12-26. It was closed INFEASIBLE without lowering its threshold or calculating model outcomes. The fallback return hypothesis was frozen separately before its outcome calculation.

## Source and universe

- Acquisition ZIP: 30,437,152 bytes; exact SHA-256 above; ZIP CRC test passed.
- Catalogue: 1,180 unique MEXC perpetual records.
- Exact active cross-margin eligibility predicate matched 1,167 unique contracts.
- All 1,167 contracts were retained in the membership ledger; 1,115 supplied usable series with the frozen 21-close readiness and forward-target requirements at some point in the archive. Short/absent histories were not converted into membership exclusions.
- Category counts: crypto 776, equity 162, commodity 22, FX 6, unclassified 201.
- Quote counts: USDT 1,095, USDC 41, USD1 21, USD 10. All were retained.
- Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. Current-catalogue survivor conditioning and historical listing/delisting uncertainty remain.

## Sample

| Segment | Dates | Observations |
|---|---|---:|
| Training | 2022-10-19 to 2023-12-26 | 434 |
| Purge | 2023-12-27 to 2023-12-31 | excluded |
| Exploratory OOS | 2024-01-01 to 2026-12-03 | 1,068 |

Across included dates, signal-ready contracts ranged from 101 to 1,115; target coverage ranged from 99.8466% to 100%. The date threshold of 100 signal-ready contracts and target coverage >=80% was applied exactly. No category or quote filter was applied.

## Results

Training-only coefficients for the augmented OLS (intercept, 20-day market-return baseline, cross-sectional return variance):

| Term | Coefficient |
|---|---:|
| Intercept | -0.00030216 |
| Trailing market-return predictor | -0.03425808 |
| Cross-sectional return variance | **+2.53380467** |

The dispersion coefficient is positive, contrary to the frozen negative prediction.

OOS forecasts were generated from two training-only models: baseline OLS on intercept plus trailing market-return predictor; augmented OLS adds cross-sectional return variance.

| Metric | Baseline | Augmented |
|---|---:|---:|
| Date-first OOS MSE | 0.00718900 | 0.00727377 |
| OOS R² vs training-mean target | +0.000460 | -0.011326 |

- Paired MSE improvement (baseline minus augmented): **-0.0000847743**.
- Augmented MSE worsened **1.1792%**.
- 95% circular seven-date moving-block bootstrap interval for paired improvement (5,000 replications, seed 20261212): **[-0.00016023, -0.00001102]**.
- The interval is wholly below zero, and the dispersion coefficient has the opposite sign to the preregistered prediction.

**Decision: REJECT.** Do not tune, reverse, re-window, change the target, or reopen this dispersion mechanism.

## Independent reproduction

A second vectorized pandas calculation independently reconstructed the daily panel from the same hash-pinned ZIP. It matched the primary loop-based panel on all 1,507 retained dates; maximum absolute difference was 1.11e-16 for the five-session target and exactly zero for cross-sectional dispersion. A separate normal-equation OLS calculation matched coefficients within 2.23e-15, both OOS MSE values to floating-point precision, and the 5,000-replication bootstrap interval within 8.2e-20. See [independent reproduction record](INDEPENDENT_REPRODUCTION.md).

## Interpretation and limitations

This is an exploratory predictive diagnostic on a current-catalogue survivor cohort, not a long/short portfolio, executable strategy, causal finding or trading-alpha result. Daily bars span crypto, equities, commodities, FX and unclassified instruments with heterogeneous trading sessions. Cross-sectional dispersion rose from a training mean of 0.001383 to an OOS mean of 0.002664 (1.93×), indicating a distribution shift worth noting but not grounds for post-hoc adjustment. No validated/promotable trading alpha is established.

No new market-data requests, workflows, dispatches, future capture, trading, capital deployment, credentials or external automation changes occurred. Protected separate 256-panel indices 584–730 were not accessed.
