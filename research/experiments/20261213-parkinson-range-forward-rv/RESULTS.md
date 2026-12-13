# Results — daily Parkinson range variance -> five-session forward realized variance

**TEST_COMPLETED_ADVANCE (forecast-only, exploratory; not trading alpha).**

MEXC Futures run 48133793141; artifact 16212166674. ZIP SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC passed. Raw catalogue: 1,180 unique perpetual instruments; exact active cross-margin predicate retained 1,167. All 1,167 eligible candle-member hashes verified against coverage.csv. Cohort: crypto 776, equity 162, commodity 22, FX 6, unclassified 201. No category, quote or settlement filter. Six source-quarantined malformed OHLCV rows were not repaired; no missing days bridged. 64 instruments did not meet model readiness and two had zero candle rows; all remain in membership.

Compared per-symbol HAR-RV (log RV1/5/22) with the same model plus log Parkinson variance `log((log(H/L)^2)/(4 log 2))). Per-symbol OLS predicts log five-session forward RV; training-only lognormal smearing yields positive forecasts. Training ends 2023-12-26; OOS starts 2024-01-01. Exact consecutive UTC daily bars required. Both models use identical rows.

The local pre-outcome plan was written before outcome calculation but committed to GitHub afterward; exploratory, not confirmatory.

| Measure | Baseline | Augmented |
|---|---:|---:|
| Model-ready instruments | 160 | 160 |
| Training observations | 105,491 | 105,491 |
| OOS observations | 170,196 | 170,196 |
| OOS dates | 1,068 | 1,068 |
| Date-first mean QLIKE | 0.6688209415 | 0.6543458019 |

Augmented-minus-baseline QLIKE **−0.0144751397** (2.1643% reduction). 95% circular seven-date block interval **[−0.0201295165, −0.0086058407]** (5,000 draws; seed 20261213). Median fitted log-range coefficient **+0.2227445**, positive in **98.125%** of symbol fits. Model-ready categories: crypto 131, unclassified 28, commodity 1; equity 0, FX 0.

A separate standard-library CSV/gzip + NumPy implementation independently rebuilt the cohort, bars, features, targets, models, smearing, QLIKE and bootstrap. It reproduced counts, both QLIKE values, delta, interval and coefficient diagnostics to floating-point precision (delta difference approximately 1.1e−16). Primary uses pandas; independent implementation does not.

Interpretation: the daily high-low range proxy adds incremental predictive information to this HAR-RV baseline on this current-catalogue survivor cohort. It is not intraday realized variance, order flow, causal evidence, strategy return or trading alpha. Common shocks, current-active survivorship, incomplete historical listing/delisting coverage and sparse model readiness outside crypto remain. Source and historical-universe acceptance remain **NOT_ESTABLISHED**. No validated/promotable trading alpha is established. Do not tune this exact range feature/model in the next session.
