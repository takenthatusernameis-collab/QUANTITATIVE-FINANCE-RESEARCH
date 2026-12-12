# Five-session path directional efficiency → forward total RV

**Disposition: TEST_COMPLETED_INCONCLUSIVE (forecast-only).**

## Source and universe

The existing MEXC archive was downloaded from the already-retained GitHub Actions artifact 16212166674 (run 48133793141). SHA-256 verified as `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC/integrity passed. The raw catalogue contained 1,180 perpetuals; the exact active cross-margin predicate retained 1,167 unique contracts.

The canonical explicit-label classifier yields 776 crypto, 162 equity, 22 commodity, 6 FX and 201 unclassified contracts. Quote groups: 1,095 USDT, 41 USDC, 21 USD1 and 10 USD. The 160 model-ready contracts comprise 131 crypto, 28 unclassified and one commodity. Equity and FX remain in catalogue membership but did not satisfy the model-specific 100-training/20-OOS-row threshold. Current-catalogue survivors only; historical listing/delisting completeness remains NOT_ESTABLISHED.

## Frozen design

See [PLAN.md](PLAN.md). Predictor is five-session path choppiness, one minus absolute cumulative prior-five-session log return divided by cumulative absolute prior-five-session log return. Target is five-session forward total squared close-to-close log returns. Baseline is per-symbol HAR-RV with log RV1/RV5/RV22; augmented adds the one choppiness term. Training dates: 2021-01-21–2023-12-26. OOS: 2024-01-01–2026-12-03. Both models use identical rows and training-only smearing. Missing days are never bridged.

## Results

| Measure | HAR-RV baseline | HAR-RV + path choppiness |
|---|---:|---:|
| Model-ready symbols | 160 | 160 |
| Training observations | 105,491 | 105,491 |
| OOS observations | 170,196 | 170,196 |
| OOS dates | 1,068 | 1,068 |
| Date-first mean QLIKE | **0.6688209415** | **0.6727592957** |

Augmented-minus-baseline QLIKE: **+0.0039383542**, a **0.58885% deterioration** relative to baseline. The 95% circular seven-date block interval (5,000 draws; seed 20261212) is **[−0.0006140811, +0.0094761760]**, crossing zero. The median fitted choppiness coefficient is **−0.24659**; 18.125% of symbol coefficients are positive and 81.875% negative, opposite the preregistered positive direction in the pooled median.

The point estimate is worse, but the interval crosses zero; under the frozen rule the result is INCONCLUSIVE, not REJECT. Do not reverse the hypothesis after seeing the coefficient sign.

## Independent reproduction

A materially separate standard-library CSV/gzip implementation with NumPy least squares and bootstrap independently rebuilt the 1,167-member cohort, exact daily adjacency, features, targets, per-symbol fits, date-first QLIKE and bootstrap. It reproduced 160 ready symbols, 105,491 training rows, 170,196 OOS rows, 1,068 dates, both QLIKE values, delta, interval, median coefficient and sign share to floating-point precision. See [independent results](INDEPENDENT_REPRODUCTION.md).

## Interpretation and limitations

The path-choppiness feature did not improve the HAR-RV forecast in point estimate; uncertainty does not establish a reliable deterioration or improvement. The negative median coefficient is opposite the frozen directional hypothesis and is descriptive only. This daily close-to-close path proxy does not observe intraday order flow, quote depth, trader disagreement or the actual within-day path. The target is a daily squared-return proxy, not intraday realized variance.

No strategy, portfolio, turnover, funding, fees, slippage, capacity or net return was tested. This is neither causal evidence nor trading alpha. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. **No validated/promotable trading alpha is established.**


## Reproduction code

- [Primary pandas runner](analyze.py)
- [Independent standard-library/NumPy runner](independent_reproduce.py)
- [Independent audit notes](INDEPENDENT_REPRODUCTION.md)
