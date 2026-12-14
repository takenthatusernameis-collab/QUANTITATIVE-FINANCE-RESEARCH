# Results — activity autocorrelation → five-session forward realized variance

**Disposition: TEST_COMPLETED_REJECT.** The frozen directional prediction was that persistent daily trading activity would improve HAR-RV forecasts. The augmented model instead materially worsened OOS QLIKE.

## Source and universe
- Run 48133793141 / artifact 16212166674.
- ZIP SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; independently verified exact match and ZIP integrity.
- Raw catalogue: 1,180 perpetuals; exact active cross-margin predicate: 1,167.
- All 1,167 eligible candle members were present and parsed; all categories and quote/settlement denominations remained in membership.
- Model-ready: 160 contracts; all raw typeLabel 0, quoteCoin USDT 158 and USD 2. This is a model-specific readiness outcome, not a universe restriction.
- Training observations: 105,491 across 1,068 dates.
- OOS observations: 170,196 across 1,068 dates.
- OOS date range: 2024-01-01 through 2026-12-03.

## Primary results
| Metric | HAR-RV baseline | HAR-RV + activity autocorrelation |
|---|---:|---:|
| Date-first OOS QLIKE | 0.6688209415 | 0.6947356722 |

Augmented-minus-baseline QLIKE: **+0.0259147306**, or **+3.8747%** relative to baseline (worse).

The 5,000-draw circular seven-date block-bootstrap 95% interval is **[+0.01862033, +0.03430452]**, wholly above zero. The frozen reject criterion is met.

The median fitted activity-autocorrelation coefficient across the 160 model-ready contracts was +0.156847; 65% of coefficients were positive. This coefficient summary does not override the worse OOS forecast loss.

## Independent reproduction
A materially separate standard-library CSV/gzip implementation rebuilt the raw series, features, per-symbol OLS models, smearing factors and date-first loss series. It reproduced 160 ready contracts, 105,491 training rows, 170,196 OOS rows and 1,068 OOS dates. Maximum absolute difference in daily baseline/augmented QLIKE means versus the primary vectorized implementation was 6.51e-10; aggregate means matched to approximately 3.1e-12.

## Interpretation and limitations
The frozen activity-persistence predictor adds no useful information to this HAR-RV specification on the pinned current-active MEXC survivor cohort; its addition significantly worsens the chosen forecast metric under the declared block bootstrap. This does not establish that volume is generally uninformative, nor reject intraday volume-volatility dynamics. The daily amount field is not signed order flow, spread, depth or market impact. Model-ready coverage is concentrated in raw typeLabel 0 and USD/USDT quotes. Current catalogue survivorship remains; source acceptance and historical-universe acceptance remain **NOT_ESTABLISHED**.

This is forecast-only. It is not causal evidence, a portfolio test or trading alpha. No validated/promotable trading alpha is established.
