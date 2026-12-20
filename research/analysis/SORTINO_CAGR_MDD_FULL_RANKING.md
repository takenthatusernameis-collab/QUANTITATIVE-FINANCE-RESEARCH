# Exhaustive CAGR / maximum-drawdown ranking across Sortino grids

This task ranks the existing complete backtest result grids, not merely their Sortino-selected top-100 shortlists.

## Scope

- Lookback: every integer from 1 through 366 days.
- Scheduled holding period: every integer from 1 through 366 days.
- Intrablock target-weight reset cadence: 0, 1, 2, 3, 5, 7, 14, 30, 60, 90, 180 and 365 days.
- Total: 366 × 366 × 12 = 1,607,472 parameter/cadence combinations.

Cadence 0 is the fixed-quantity baseline; cadence 1 is the daily target-weight rebalance; the remaining cadences use the previously computed full grids. A cadence greater than or equal to a configuration's holding period may naturally have no intrablock reset events, as specified by the source experiment.

## Metric and ranking

The primary metric is CAGR / abs(max_drawdown). The ranking uses unrounded values, then deterministic ascending tie-breaks by rebalance cadence, lookback and holding period. Drawdown remains negative in the source files and is made absolute only for the denominator.

Every grid row is retained in FULL_CAGR_MDD_RANKING.csv.gz. Rows with missing/non-finite CAGR or drawdown, invalid positive drawdown, or the indeterminate zero-drawdown/nonpositive-CAGR case remain in the file but receive no metric rank. Positive CAGR with exactly zero drawdown is assigned positive infinity, because the ratio is mathematically unbounded.

## Eligibility columns

The output deliberately publishes three eligibility definitions rather than silently mixing incompatible historic rules:

1. CAGR/MDD evidence eligible (common cross-cadence comparison): status COMPUTED or COMPUTED_PARTIAL, at least 365 measured daily observations, at least 3 valid holding blocks, and a defined CAGR/MDD ratio. It does not require Sortino to be finite because Sortino is not the ranking metric.
2. Repository Sortino eligible: reproduces the rebalance-frequency experiment's code gate: COMPUTED or COMPUTED_PARTIAL, at least 365 observations, at least 3 blocks, and a finite Sortino.
3. Original cadence-0 preregistration eligible: only for cadence 0; additionally retains the original baseline rule permitting NAV_EXHAUSTED paths that meet the minimum observation/block floor.

The full ranking contains an all-defined rank, a common CAGR/MDD evidence rank, a repository Sortino-eligible rank, and the original cadence-0 rank where applicable.

## Validation and preservation

The script checks the SHA-256 checksum of every source gzip, checks each grid has 133,956 unique pairs and exactly covers the 1..366 × 1..366 Cartesian product, and inserts each cadence/lookback/holding key into a unique database constraint. It fails closed on a hash mismatch, missing file, duplicate pair, missing column or row-count mismatch.

This is a read-only reranking utility. It must not regenerate, overwrite, edit or delete the source grids, prior experiments, permanent OOS ledgers or automation schedules. It makes no MEXC requests and does not run a new backtest.

## Interpretation

All 12 variants use the same historical sample. The highest in-sample ratio is therefore exploratory and subject to multiple-testing/selection bias. Source backtests omit fees, spreads, slippage, funding, financing, market impact, collateral conversion, exchange margin tiers and liquidation mechanics. The instrument cohort reflects a current MEXC catalogue snapshot; historical listing/delisting completeness is not established. No out-of-sample or net-profitability claim is made.
