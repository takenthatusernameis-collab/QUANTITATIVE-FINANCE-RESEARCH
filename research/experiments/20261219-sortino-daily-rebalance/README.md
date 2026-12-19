# MEXC Sortino spread — daily target-weight rebalance sensitivity

This is a separate, paired sensitivity experiment against [the fixed-quantity baseline](../20261218-sortino-spread-matrix/README.md).

The baseline already reselects and re-sizes at each scheduled holding-period expiry. This variant therefore tests a different mechanic: it keeps the same selected long/short pair and the entry inverse-volatility weights throughout each H-day block, but restores those target weights against current NAV at each intervening daily open. It does not recompute signals during the block.

## Reproduction

The workflow downloads the exact existing MEXC acquisition artifact (SHA-256 pinned in the script), verifies the baseline full-grid file hash, runs the full 366 × 366 grid offline, and compares each parameter pair with the baseline. No exchange requests or source-data regeneration are performed.

The result includes the full grid, paired baseline deltas, top evidence-eligible rows, the best equity curve, a block ledger, daily turnover diagnostics and scalar-reference QA. Turnover diagnostics cover only daily within-block rebalances; scheduled pair close/reselection turnover is not included.

## Claim limits

This is a frictionless gross-return sensitivity on the same historical sample already used by the baseline. Fees, spread, slippage, market impact, funding, financing, collateral/margin mechanics and liquidation are excluded. The full-grid winner is selected on the same sample and is subject to multiple-testing/selection bias; it is not independently validated trading alpha.

See [PREREGISTRATION.md](PREREGISTRATION.md) for the frozen protocol and [RESULTS.md](RESULTS.md) for computed results after the workflow completes.
