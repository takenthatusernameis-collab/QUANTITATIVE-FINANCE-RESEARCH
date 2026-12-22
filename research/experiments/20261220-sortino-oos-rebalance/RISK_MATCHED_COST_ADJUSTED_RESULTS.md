# Risk-matched, cost-adjusted OOS: 39/306 vs 290/262

- OOS: 2025-01-01 signals; first return 2025-01-03; through 2026-12-08.
- Common gross-volatility target: 20.6049%. Cost sensitivities: 2/5/10 bps per one-way gross notional.
- Funding unavailable in pinned archive; excluded, not assumed zero.

| Centre | Cost bps | Net Sortino | Net CAGR | Net cumulative | Net vol | Net MDD | Ann. gross turnover | Neighbour Sortino median / min |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 290/262 | 2 | 2.771 | 37.69% | 85.49% | 20.61% | -18.11% | 3.106x | 2.726 / 2.563 |
| 290/262 | 5 | 2.760 | 37.56% | 85.15% | 20.61% | -18.16% | 3.106x | 2.715 / 2.553 |
| 290/262 | 10 | 2.742 | 37.35% | 84.59% | 20.62% | -18.24% | 3.106x | 2.697 / 2.536 |
| 39/306 | 2 | 2.656 | 35.63% | 80.15% | 20.61% | -9.95% | 3.106x | 2.664 / 1.599 |
| 39/306 | 5 | 2.651 | 35.57% | 80.01% | 20.61% | -9.95% | 3.106x | 2.659 / 1.596 |
| 39/306 | 10 | 2.644 | 35.48% | 79.78% | 20.61% | -9.95% | 3.106x | 2.652 / 1.593 |

## Method and limitations

Each completed holding block incurs 1.0x gross turnover on entry and 1.0x on exit. All-in execution cost sensitivity is 2/5/10 bps per one-way traded notional. Each cell's gross return stream is scaled to 20.6049% annualized volatility before costs.
Unavailable in pinned OHLC archive; excluded, not assumed zero.
- Execution costs are sensitivities, not verified historical MEXC fee/spread/slippage observations.
- Daily OHLC cannot identify intraday fills, market impact, queue position or liquidation path.
- No intrablock rebalancing; this compares the fixed-quantity variants.
- Candidate selection used earlier research; this is not a pristine confirmatory holdout.
