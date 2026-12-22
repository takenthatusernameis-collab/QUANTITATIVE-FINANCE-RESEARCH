# Chronological OOS rebalance cadence neighbourhoods

- OOS: 2025-01-01 signals; first return 2025-01-03; through 2026-12-08.
- Unique parameter pairs: 36; cadence rows: 144.
- Metrics are gross of fees, funding, spread and slippage.

| Cadence | Centre | Centre Sortino | CAGR | Cum. return | Volatility | Max DD | Neighbour Sortino median / min | Computed / 9 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0d | 290/262 | 2.778 | 37.780% | 85.713% | 20.605% | -18.077% | 2.777 / 2.574 | 9/9 |
| 0d | 38/306 | 2.924 | 91.869% | 252.067% | 48.317% | -23.323% | 2.755 / 0.962 | 9/9 |
| 0d | 61/198 | 1.933 | 107.640% | 310.100% | 82.928% | -55.411% | 1.697 / 0.480 | 9/9 |
| 0d | 66/200 | 1.270 | 64.317% | 160.972% | 72.792% | -63.869% | 1.270 / 0.326 | 7/9 |
| 3d | 290/262 | 1.813 | 68.488% | 173.917% | 51.946% | -48.167% | 1.843 / 1.812 | 9/9 |
| 3d | 38/306 | 0.982 | 69.641% | 177.548% | 96.001% | -65.723% | 0.992 / 0.375 | 9/9 |
| 3d | 61/198 | 2.427 | 151.184% | 492.360% | 89.475% | -67.177% | 1.031 / -0.542 | 9/9 |
| 3d | 66/200 | 0.358 | 20.949% | 44.394% | 76.030% | -63.384% | 0.310 / -0.239 | 8/9 |
| 14d | 290/262 | 1.983 | 86.395% | 232.923% | 62.765% | -54.778% | 1.982 / 1.936 | 9/9 |
| 14d | 38/306 | 1.496 | 122.632% | 369.212% | 132.986% | -78.162% | 1.599 / 0.933 | 9/9 |
| 14d | 61/198 | 1.889 | 121.685% | 365.364% | 92.782% | -74.583% | 0.533 / -0.356 | 9/9 |
| 14d | 66/200 | 0.586 | 43.453% | 100.764% | 120.163% | -81.021% | 0.670 / -0.750 | 8/9 |
| 30d | 290/262 | 1.384 | 70.484% | 180.218% | 74.642% | -67.552% | 1.384 / 1.359 | 9/9 |
| 30d | 38/306 | -0.541 | -54.425% | -78.080% | 123.196% | -97.102% | 1.756 / -0.541 | 8/9 |
| 30d | 61/198 | 1.949 | 132.218% | 409.016% | 100.058% | -70.658% | 1.615 / -0.144 | 9/9 |
| 30d | 66/200 | 0.763 | 46.329% | 108.611% | 84.086% | -57.300% | 1.005 / 0.076 | 7/9 |

## Interpretation limits

These are OOS results for a small, previously examined candidate set, not a pristine confirmatory holdout. Cadence/centre choices informed by prior full-sample exploration; multiple testing and data reuse remain. No trading costs or funding are deducted.
GROSS; funding, fees, spread, slippage and market impact are not modeled. Gross rebalance turnover is reported for later cost sensitivity.
