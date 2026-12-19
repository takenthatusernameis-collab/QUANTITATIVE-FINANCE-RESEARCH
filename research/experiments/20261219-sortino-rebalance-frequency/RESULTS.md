# MEXC Sortino spread — rebalance frequency comparison

**Disposition:** descriptive same-sample sensitivity analysis; not validated or executable trading alpha.

## Protocol

The comparison tests no intrablock rebalance (0), daily (1), and 2, 3, 5, 7, 14, 30, 60, 90, 180 and 365-day target-weight reset cadences. Signals and the selected pair remain fixed within each scheduled holding block. Entry inverse-volatility target weights are held until the next rebalance event; between events, long and short notionals drift naturally with their own contract price behavior. At an event, both legs are reset to their original target weights of then-current NAV. Pair selection is still refreshed only at scheduled holding-period expiry.

Cadence 0 reuses the permanent fixed-quantity baseline grid; cadence 1 reuses the already validated daily-rebalanced grid. Both are hash-checked and are not recomputed. The other cadences are evaluated across the complete 366 × 366 lookback/holding grid using the same pinned MEXC archive.

## Frequency leaders

| Intrablock cadence | Best lookback / holding | Sortino | CAGR | Max drawdown | Turnover / NAV |
|---:|---:|---:|---:|---:|---:|
| no intrablock rebalance | 2 / 267 | 3.4049960971124182 | 0.5988510768270479 | -0.28942656903704 | 0 |
| every 1 day(s) | 9 / 83 | 2.727689825814425 | 1.3642144608129745 | -0.5374627991535786 | 93.62314549291399 |
| every 2 day(s) | 9 / 83 | 2.7829646713923544 | 1.3766421800026043 | -0.548384462923587 | 66.16669476142806 |
| every 3 day(s) | 38 / 306 | 2.8756003174544738 | 1.210442616347374 | -0.46072821687919163 | 43.02663080739977 |
| every 5 day(s) | 41 / 244 | 2.7989922069007442 | 1.3079338380998902 | -0.5010795599547861 | 44.84951227616775 |
| every 7 day(s) | 61 / 198 | 3.002448860217706 | 1.340856575143119 | -0.6012952352853849 | 32.06735674122886 |
| every 14 day(s) | 61 / 198 | 3.395278101808507 | 1.4621825264109494 | -0.5691721318986429 | 22.503021181734812 |
| every 30 day(s) | 66 / 200 | 3.4034003445974195 | 1.3858405396847968 | -0.5134346884186967 | 12.915730232246833 |
| every 60 day(s) | 17 / 119 | 3.3493577932651424 | 2.123530625619281 | -0.6963869333024902 | 7.051863394388278 |
| every 90 day(s) | 38 / 366 | 3.1877747900840028 | 1.4104924917716142 | -0.5479273266468769 | 6.901983483584659 |
| every 180 day(s) | 40 / 133 | 3.34055936054909 | 1.6210687701653845 | -0.5468416641906546 | 0.0 |
| every 365 day(s) | 2 / 267 | 3.4049960971124245 | 0.5988510768270485 | -0.28942656903703967 | 0.0 |

Leaders are independently optimized for lookback/holding parameters at each cadence. They are descriptive and carry substantial same-sample multiple-testing bias. Use MATCHED_PARAMETER_FREQUENCY_COMPARISON.csv for the more controlled comparison of cadence effects at identical parameter pairs.

## Turnover interpretation

Turnover counts intrablock target-weight resets only, measured as the sum of absolute changes in long and short gross quote notional divided by post-return NAV. Scheduled pair close/reselection turnover at holding-period expiry is not included. Linear contracts' marked notionals scale with price; inverse contracts' fixed-face quote notionals do not. Turnover is not converted into costs because spread, fees, slippage and market impact are unavailable in the pinned input.

## Evidence limits

All variants use the same historical sample previously explored by the baseline and daily-rebalance studies. The optimal parameter pair and cadence are selected on this same sample, causing substantial multiple-testing and selection bias. These results are not pristine OOS, nested walk-forward or independent confirmation. Funding, fees, spread, slippage, market impact, borrow/financing, collateral conversion, actual exchange margin tiers and liquidation mechanics are excluded. High-turnover variants may be materially worse after costs.

## Files

- frequency-NNNd/GRID_RESULTS.csv.gz: complete 133,956-row result grid per newly computed cadence.
- frequency-NNNd/TOP_100_ELIGIBLE.csv: top 100 evidence-eligible configurations per new cadence.
- frequency-NNNd/BEST_EQUITY_CURVE.csv, BEST_TURNOVER.csv, BEST_BLOCK_LEDGER.csv: best path and turnover/position diagnostics.
- FREQUENCY_COMPARISON.csv: best configuration at each cadence, including paired baseline and daily deltas.
- MATCHED_PARAMETER_FREQUENCY_COMPARISON.csv: frequency comparison at the same five parameter pairs.
- TOP_100_PER_FREQUENCY.csv: combined top-100 leaderboards.
- QA.json: source hashes, complete-grid counts and generated-file hashes.

The previous baseline and daily-rebalance experiments remain unchanged.
