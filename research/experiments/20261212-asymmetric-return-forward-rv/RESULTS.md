# Asymmetric return shock → five-session forward total realized variance — 2026-12-12

**Disposition: TEST_COMPLETED_ADVANCE (forecast-only).** Adding the signed daily return to a per-symbol HAR-RV benchmark improved exploratory OOS QLIKE by 0.2997%; the 95% seven-date block interval for augmented-minus-baseline loss was wholly negative. This is not trading alpha or causal evidence.

## Source and universe integrity

The existing MEXC Futures archive was downloaded from the already-retained GitHub Actions artifact 16212166674 (run 48133793141). Its SHA-256 independently matched the frozen value: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`. The archive contains 1,180 observed perpetuals. The exact active cross-margin predicate (futureType=1; positionOpenType in {2,3}; state=0; apiAllowed is not false; nonempty unique symbol) retained **1,167** contracts.

All category and quote groups were retained: 776 crypto, 162 equity, 22 commodity, 6 FX and 201 unclassified; quote denominations USDT 1,095, USDC 41, USD1 21 and USD 10. The settlement denomination counts include USDT 1,095, USDC 41 and one each in BTC, SOL, ETH, XRP, ADA, AVAX, LTC, DOGE, SUI and LINK, plus USD1 21 and USD 10. These are current-catalogue survivors; historical listing/delisting completeness is NOT_ESTABLISHED.

Six malformed OHLC rows remain quarantined and were excluded by exact symbol/timestamp. No missing daily bars were interpolated or bridged. A valid return requires adjacent UTC daily bars exactly 86,400 seconds apart.

## Frozen design

See [the pre-outcome freeze](PLAN.md). Predictor is the signed close-to-close return at t. Target is the sum of the next five consecutive daily squared close-to-close returns. The baseline is per-symbol HAR-RV using log RV1, log RV5 and log RV22; the augmented model adds the signed return. Both use identical rows, training-only OLS and training-residual exponential smearing.

Training dates were 2021-01-21 through 2023-12-26; OOS dates were 2024-01-01 through 2026-12-03. Five forward returns are fully contained before the training cutoff. Each symbol required at least 100 complete training rows and 20 OOS rows. No protected 256-panel indices 584–730 were accessed.

## Results

| Measure | HAR-RV baseline | HAR-RV + signed return |
|---|---:|---:|
| Model-ready symbols | 160 | 160 |
| Training observations | 105,491 | 105,491 |
| OOS observations | 170,196 | 170,196 |
| OOS dates | 1,068 | 1,068 |
| Date-first mean QLIKE | **0.7286533082** | **0.7264693159** |

Augmented-minus-baseline QLIKE was **−0.0021839923**, a **0.29973%** reduction relative to baseline. The 95% circular seven-date block bootstrap interval (5,000 replications; seed 20261212) was **[−0.0039349379, −0.0004776399]**, wholly below zero.

The median fitted signed-return coefficient was **+0.38190**; 65% of eligible per-symbol coefficients were positive and 35% negative. Thus the pooled median sign is consistent with an *inverse* leverage association (positive return shocks linked to higher subsequent variance), not the conventional negative-return leverage effect. Coefficients are heterogeneous and are descriptive diagnostics, not the primary decision statistic.

The 160 model-ready contracts comprise 131 crypto, 28 unclassified and one commodity. Equity and FX remain in the full 1,167-member universe but did not satisfy this experiment's model-specific readiness rule; they are not permanently excluded.

## Independent reproduction

A separate standard-library CSV/gzip and NumPy implementation, which does not import the primary pandas analysis, independently rebuilt the cohort, daily returns, rolling features, forward target, per-symbol OLS, forecasts, date-first QLIKE and bootstrap. It reproduced 1,167 eligible contracts, 160 model-ready symbols, 105,491 training rows, 170,196 OOS rows, 1,068 dates, both QLIKE values, the loss difference, median coefficient and bootstrap interval to floating-point precision. See [independent audit](INDEPENDENT_AUDIT.md) and [independent runner](independent_reproduce.py).

## Interpretation and limitations

The signed-return term adds a small but statistically distinguishable improvement to this exploratory HAR-RV forecast on a current-catalogue survivor cohort. The positive median coefficient points toward inverse asymmetry in the pooled median, while the 35% negative-coefficient share and wide coefficient dispersion caution against a universal directional claim. This is not causal evidence: daily OHLCV cannot identify news, leverage, trader positioning or the mechanism behind asymmetric volatility. The target is a daily squared-return proxy aggregated over five sessions, not intraday realized variance. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.

No portfolio, trading rule, turnover, funding, fee, slippage, capacity or net strategy return was tested. **No validated/promotable trading alpha is established.**
