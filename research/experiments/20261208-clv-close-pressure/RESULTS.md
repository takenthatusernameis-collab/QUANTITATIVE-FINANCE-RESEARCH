# MEXC daily close-location pressure — historical hypothesis test

**Disposition: INCONCLUSIVE_OR_PREDICTIVE_BUT_NOT_NET_PROFITABLE**

- Cohort: 256 current-catalogue MEXC USDT perpetuals; historical-universe acceptance is NOT_ESTABLISHED.
- Common funded daily window: 2025-06-17T00:00:00Z to terminal open 2026-12-07T00:00:00Z.
- Events: 179 non-overlapping three-day cross-sectional events.
- Development/holdout: 125/54 events.
- Holdout dates: 2026-06-27T00:00:00Z through 2026-12-03T00:00:00Z; final exit 2026-12-07T00:00:00Z.

> The source window was previously used in a separate 50-day trend-versus-HODL study. The final segment is a hypothesis-specific chronological holdout, not pristine independent OOS market history.

## Base-case portfolio results

| Segment | Events | Net additive return | Mean rank IC | Sharpe | Max drawdown | Turnover | Realized funding | Costs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| full | 179 | -44.63% | -0.0109 | -2.4039049371394405 | -46.24% | 276.96x | -4.02% | 36.00% |
| development | 125 | -18.43% | -0.0053 | -1.3930640297180188 | -22.18% | 192.57x | -1.01% | 25.03% |
| holdout | 54 | -26.20% | -0.0238 | -5.043734559415209 | -26.20% | 84.39x | -3.01% | 10.97% |

## Holdout uncertainty (descriptive)

- Mean rank IC 95% block-bootstrap interval: [-0.0544, 0.0059].
- Cumulative net P&L 95% block-bootstrap interval: [-39.21%, -13.30%].

## Slippage sensitivity

| Slippage bp/side | Full net return | Development | Holdout |
|---:|---:|---:|---:|
| 0 | -30.78% | -8.80% | -21.98% |
| 2.5 | -37.71% | -13.62% | -24.09% |
| 5 | -44.63% | -18.43% | -26.20% |
| 10 | -58.48% | -28.06% | -30.42% |

## Interpretation

The primary predictive statistic is the average cross-sectional Spearman rank IC. The top-minus-bottom portfolio is a secondary historical trading diagnostic after the stated realized funding and assumed costs. A predictive relationship does not establish a fully executable strategy.

## Limitations

- The 256 symbols are selected from a current catalogue with data-quality filters and may be survivorship biased.
- Historical listing/delisting completeness and full MEXC universe acceptance are NOT_ESTABLISHED.
- The underlying data window was previously used in a separate strategy study; this is not pristine independent OOS history.
- Daily OHLC execution at the next UTC open is a historical price proxy, not a guaranteed fill.
- Fees and slippage are assumptions; order-book depth, market impact, margin and liquidation are not modelled.
- Funding timestamps indicate settlement events, not publication/availability; funding is included only after settlement as realized cash flow.
- P&L is additive on fixed initial capital; this is not a compounded account or live-trading simulation.

Reproduce with: python3 research/mexc_clv_close_pressure.py
