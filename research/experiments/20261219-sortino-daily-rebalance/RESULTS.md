# MEXC Sortino spread — daily target-weight rebalance sensitivity

**Disposition:** descriptive same-sample sensitivity analysis; not validated or executable trading alpha.

## Variant tested

The original experiment already reselects and re-sizes at each scheduled holding-period expiry. This variant therefore tests a genuinely different mechanism: it keeps the selected long/short pair and the entry inverse-volatility target weights fixed for the same H-day block, but rebalances both legs at each intervening daily open so gross exposure returns to 1.0× current NAV. Signals are not recomputed within the block.

The baseline fixed-quantity strategy, universe, signal rule, lookback/holding grid, data, sample dates, and entry timing are retained. The comparison is intended to isolate within-block weight/exposure maintenance.

## Best evidence-eligible configuration

- Lookback / holding: **9 / 83 days**.
- Daily-rebalanced geometric Sortino: **2.727689825814425**; baseline: **2.3591921882626257**.
- Daily-rebalanced CAGR: **1.3642144608129745**; baseline: **1.4362534194256034**.
- Daily-rebalanced cumulative return: **68.6368881859265**; baseline: **79.74664165564454**.
- Daily-rebalanced annualized volatility: **0.7402175233572672**; baseline: **1.071562184188618**.
- Daily-rebalanced maximum drawdown: **-0.5374627991535786**; baseline: **-0.7681138070308506**.
- Within-block rebalance events: **1778**; cumulative gross turnover / post-return NAV: **93.62314549291399**.

## Execution and interpretation limits

This is a frictionless gross-return sensitivity. Daily turnover is reported but fees, spread, slippage, market impact, funding, financing, margin, collateral conversion and liquidation are not modeled. Daily rebalancing may materially reduce returns after realistic costs. The pair is held constant within each H-day block; only holdings are reselected at the next scheduled block boundary.

The full 133,956-combination result is ranked on the same historical sample previously used by the baseline experiment. Parameter selection and multiple testing remain; this is not a pristine OOS or nested walk-forward test. The existing baseline source files and permanent OOS ledger are not modified.

## Files

- DAILY_REBALANCED_GRID_RESULTS.csv.gz: complete 366 × 366 grid with paired baseline metrics and deltas.
- TOP_100_DAILY_REBALANCED.csv: top 100 evidence-eligible configurations.
- BEST_DAILY_REBALANCED_EQUITY_CURVE.csv: winning configuration daily curve.
- BEST_DAILY_REBALANCE_TURNOVER.csv: daily within-block gross turnover diagnostics.
- BEST_DAILY_REBALANCE_BLOCK_LEDGER.csv: selected pairs, weights, blocks and turnover.
- BEST_CONFIG_COMPARISON.json: paired winner metrics and deltas.
- QA.json: grid completeness, input hashes and scalar reference replay.
