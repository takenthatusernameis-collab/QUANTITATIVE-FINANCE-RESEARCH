# Exact 60/1 Sortino performance across rebalance frequencies

## Objective and definitions

This report extracts the exact **60-day Sortino lookback / 1-day holding-period (60/1)** parameter pair from every preregistered intrablock rebalance cadence. 60/1 does **not** mean a 60-day rebalance interval. The cadence is a separate dimension: 0 means no intrablock reset; 1, 2, 3, 5, 7, 14, 30, 60, 90, 180 and 365 are calendar-day reset intervals.

The selected long/short pair and entry target weights remain fixed within each scheduled holding block. At a reset event, target weights are restored to the original block proportions of then-current NAV. The scheduled holding-period expiry open closes/reselects the pair and is not an intrablock reset. For a one-day holding period there is no intervening open, so every cadence must produce zero intrablock events and zero intrablock turnover.

## Source provenance and integrity

- Frequency experiment documentation: README.md, PREREGISTRATION.md, QA.json and RESULTS.md in this directory.
- Cadence 0 reuses research/experiments/20261218-sortino-spread-matrix/GRID_RESULTS.csv.gz; it is not a new frequency-000d grid.
- Cadence 1 reuses research/experiments/20261219-sortino-daily-rebalance/DAILY_REBALANCED_GRID_RESULTS.csv.gz; it is not a new frequency-001d grid.
- Cadences 2, 3, 5, 7, 14, 30, 60, 90, 180 and 365 use their respective frequency-NNNd/GRID_RESULTS.csv.gz files.
- All source grids were read directly; no full-grid backtest was run or regenerated.
- Frequency QA Git blob SHA: 637bf04ce19933bf263c5b6925e49fa8035164e8; QA SHA-256: 36d952645d622ba196b27a7b62034df1b58f338ecf9811f563f729de3ba5c446.
- The reused baseline and daily grids were checked against their preregistered SHA-256 values. Each newly computed grid was checked against its hash in the pinned experiment QA.
- Every grid contains exactly 133,956 rows and 133,956 unique pairs spanning the full 366 × 366 parameter space. The selected key is lookback_days=60;holding_period_days=1, exactly once per cadence.
- A second independent csv.reader pass matched the primary csv.DictReader selection for every source grid.
- Existing summary cross-check: Neither summary contains 60/1: FREQUENCY_COMPARISON.csv reports optimized leaders; MATCHED_PARAMETER_FREQUENCY_COMPARISON.csv reports five other matched pairs. The full grids remain authoritative.

### Source inventory

| Cadence | Authoritative source | SHA-256 | Grid rows | Selected row |
|---:|---|---|---:|---|
| 0 | research/experiments/20261218-sortino-spread-matrix/GRID_RESULTS.csv.gz | c0358202665e16342eae6c4660997dd97022bf7bc46f3e44c6193257fedfb9c6 | 133,956 | lookback_days=60;holding_period_days=1 |
| 1 | research/experiments/20261219-sortino-daily-rebalance/DAILY_REBALANCED_GRID_RESULTS.csv.gz | b903f4670e84073c0c71d361385772f009a170283da9a2eb88df26039b68dcad | 133,956 | lookback_days=60;holding_period_days=1 |
| 2 | research/experiments/20261219-sortino-rebalance-frequency/frequency-002d/GRID_RESULTS.csv.gz | 0a5dc1c040a588d1d2db9138cac5a3c6dbc6e2ec22391ebb3095019e50736016 | 133,956 | lookback_days=60;holding_period_days=1 |
| 3 | research/experiments/20261219-sortino-rebalance-frequency/frequency-003d/GRID_RESULTS.csv.gz | 8be05462cbfd535067c5ad7ea461fb02543d2a9ba30ebb4932acee9894853a67 | 133,956 | lookback_days=60;holding_period_days=1 |
| 5 | research/experiments/20261219-sortino-rebalance-frequency/frequency-005d/GRID_RESULTS.csv.gz | f0d632e78008c3a73348470f341237ed276b2bf336856d3d6983d8e016a37a19 | 133,956 | lookback_days=60;holding_period_days=1 |
| 7 | research/experiments/20261219-sortino-rebalance-frequency/frequency-007d/GRID_RESULTS.csv.gz | d00edb048b29b8985fde61d5348ba2f9547bc7345e0ed52de99da2b6d8148848 | 133,956 | lookback_days=60;holding_period_days=1 |
| 14 | research/experiments/20261219-sortino-rebalance-frequency/frequency-014d/GRID_RESULTS.csv.gz | 9c591bc56266499edf829baf718c38e4eededbd5b210d3384bf598ef44dbb789 | 133,956 | lookback_days=60;holding_period_days=1 |
| 30 | research/experiments/20261219-sortino-rebalance-frequency/frequency-030d/GRID_RESULTS.csv.gz | efaf0757d02521a55210d349585ba198abb59f6e083114fbec6aa03421bc4d08 | 133,956 | lookback_days=60;holding_period_days=1 |
| 60 | research/experiments/20261219-sortino-rebalance-frequency/frequency-060d/GRID_RESULTS.csv.gz | d9d2e32a1121cd7ff5f8b3e0b8d6a3933487a194c0a27da91bb15ca88467a710 | 133,956 | lookback_days=60;holding_period_days=1 |
| 90 | research/experiments/20261219-sortino-rebalance-frequency/frequency-090d/GRID_RESULTS.csv.gz | 88383e65a598e10f5b3e199eca9aee1ccca0baaf1cf2fdbb263300c4ff5c4e29 | 133,956 | lookback_days=60;holding_period_days=1 |
| 180 | research/experiments/20261219-sortino-rebalance-frequency/frequency-180d/GRID_RESULTS.csv.gz | 7383858cb7b2aeb27626498049f453b13ed24d82fdb8ea934507bf4042e36775 | 133,956 | lookback_days=60;holding_period_days=1 |
| 365 | research/experiments/20261219-sortino-rebalance-frequency/frequency-365d/GRID_RESULTS.csv.gz | c462c0b18d9bce9521181967abf8dc817ea974a715e74779cf8c0d76d8ab858f | 133,956 | lookback_days=60;holding_period_days=1 |

## Complete 60/1 performance

Metric conventions: Sortino is the experiment's geometric annualized Sortino (CAGR divided by annualized downside deviation, zero minimum acceptable return). CAGR is geometric annualized return; cumulative return is compounded return over valid daily observations; annualized volatility uses sample daily standard deviation × √365; maximum drawdown is measured from the running NAV peak including initial NAV. Return, volatility and drawdown values below are percentages; CSV values retain the source decimal fractions.

| Cadence (days) | Status | Eligible | Sortino | CAGR | Cumulative return | Ann. volatility | Max drawdown | Valid daily observations | Valid holding blocks | Intrablock events | Gross turnover / NAV |
|---:|---|:---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | INSUFFICIENT_HISTORY_OR_COVERAGE | no | -0.125215 | -10.39% | -5.04% | 114.23% | -52.18% | 172 | 172 | 0 | 0.000000 |
| 1 | INSUFFICIENT_HISTORY_OR_COVERAGE | no | -0.125215 | -10.39% | -5.04% | 114.23% | -52.18% | 172 | 172 | 0 | 0.000000 |
| 2 | INSUFFICIENT_HISTORY_OR_COVERAGE | no | -0.125215 | -10.39% | -5.04% | 114.23% | -52.18% | 172 | 172 | 0 | 0.000000 |
| 3 | INSUFFICIENT_HISTORY_OR_COVERAGE | no | -0.125215 | -10.39% | -5.04% | 114.23% | -52.18% | 172 | 172 | 0 | 0.000000 |
| 5 | INSUFFICIENT_HISTORY_OR_COVERAGE | no | -0.125215 | -10.39% | -5.04% | 114.23% | -52.18% | 172 | 172 | 0 | 0.000000 |
| 7 | INSUFFICIENT_HISTORY_OR_COVERAGE | no | -0.125215 | -10.39% | -5.04% | 114.23% | -52.18% | 172 | 172 | 0 | 0.000000 |
| 14 | INSUFFICIENT_HISTORY_OR_COVERAGE | no | -0.125215 | -10.39% | -5.04% | 114.23% | -52.18% | 172 | 172 | 0 | 0.000000 |
| 30 | INSUFFICIENT_HISTORY_OR_COVERAGE | no | -0.125215 | -10.39% | -5.04% | 114.23% | -52.18% | 172 | 172 | 0 | 0.000000 |
| 60 | INSUFFICIENT_HISTORY_OR_COVERAGE | no | -0.125215 | -10.39% | -5.04% | 114.23% | -52.18% | 172 | 172 | 0 | 0.000000 |
| 90 | INSUFFICIENT_HISTORY_OR_COVERAGE | no | -0.125215 | -10.39% | -5.04% | 114.23% | -52.18% | 172 | 172 | 0 | 0.000000 |
| 180 | INSUFFICIENT_HISTORY_OR_COVERAGE | no | -0.125215 | -10.39% | -5.04% | 114.23% | -52.18% | 172 | 172 | 0 | 0.000000 |
| 365 | INSUFFICIENT_HISTORY_OR_COVERAGE | no | -0.125215 | -10.39% | -5.04% | 114.23% | -52.18% | 172 | 172 | 0 | 0.000000 |

## Coverage and path diagnostics

| Cadence | Calendar coverage | Scheduled blocks | Invalid blocks | No-signal blocks | Invalid-volatility blocks | Missing-entry blocks | NAV exhausted | Stop index |
|---:|---:|---:|---:|---:|---:|---:|---|---:|
| 0 | 9.56% | — | 1 | 0 | 0 | 0 | False | 540 |
| 1 | 9.56% | 173 | 1 | 0 | 0 | 0 | False | 540 |
| 2 | 9.56% | 173 | 1 | 0 | 0 | 0 | False | 540 |
| 3 | 9.56% | 173 | 1 | 0 | 0 | 0 | False | 540 |
| 5 | 9.56% | 173 | 1 | 0 | 0 | 0 | False | 540 |
| 7 | 9.56% | 173 | 1 | 0 | 0 | 0 | False | 540 |
| 14 | 9.56% | 173 | 1 | 0 | 0 | 0 | False | 540 |
| 30 | 9.56% | 173 | 1 | 0 | 0 | 0 | False | 540 |
| 60 | 9.56% | 173 | 1 | 0 | 0 | 0 | False | 540 |
| 90 | 9.56% | 173 | 1 | 0 | 0 | 0 | False | 540 |
| 180 | 9.56% | 173 | 1 | 0 | 0 | 0 | False | 540 |
| 365 | 9.56% | 173 | 1 | 0 | 0 | 0 | False | 540 |

## Differences versus the two baselines

0d is the no-intrablock-rebalance fixed-quantity baseline. 1d is the daily target-weight-rebalanced experiment. Each cell reports the **absolute difference first** and **percentage change second**. For return, volatility and drawdown metrics, the absolute difference is expressed in percentage points; Sortino differences are in ratio units. Percentage change is (cadence value − baseline value) / baseline value × 100; it is n/a when the baseline is zero or undefined. For negative baselines, the percentage retains the ordinary signed denominator and is not an improvement score.

| Cadence | Δ Sortino vs 0d | Δ CAGR vs 0d | Δ cumulative return vs 0d | Δ ann. vol vs 0d | Δ max DD vs 0d | Δ Sortino vs 1d | Δ CAGR vs 1d | Δ cumulative return vs 1d | Δ ann. vol vs 1d | Δ max DD vs 1d |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | +0.000000 (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.000000 (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) |
| 1 | +0.000000 (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.000000 (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) |
| 2 | +0.000000 (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.000000 (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) |
| 3 | +0.000000 (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.000000 (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) |
| 5 | +0.000000 (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.000000 (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) |
| 7 | +0.000000 (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.000000 (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) |
| 14 | +0.000000 (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.000000 (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) |
| 30 | +0.000000 (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.000000 (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) |
| 60 | +0.000000 (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.000000 (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) |
| 90 | +0.000000 (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.000000 (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) |
| 180 | +0.000000 (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.000000 (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) |
| 365 | +0.000000 (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.000000 (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) | +0.0000 pp (+0.00%) |

## Eligibility and status interpretation

The experiment's evidence-eligibility rule is: status COMPUTED or COMPUTED_PARTIAL, at least 365 valid daily observations, at least three valid holding blocks, and a defined Sortino value. NAV_EXHAUSTED, INSUFFICIENT_HISTORY_OR_COVERAGE, INSUFFICIENT_HISTORY_OR_GAP and any other non-eligible status are preserved verbatim and are not treated as successful results. Undefined metrics are not replaced with zero.

Strongest valid result: none; all twelve cadences fail evidence eligibility.
Weakest valid result: none; no ineligible cadence is ranked as a successful strategy.

Eligibility diagnosis for the common 60/1 result: 172 valid daily observations, below the 365-observation minimum; path stop_index=540, invalid_holding_blocks=1.0, nav_exhausted=False; one held-price data-gap block stopped the path; NAV was not exhausted. The source status is retained as INSUFFICIENT_HISTORY_OR_COVERAGE; this diagnosis does not promote the partial path to an eligible result.

## Turnover and execution-cost caveats

All 60/1 rows report zero intrablock rebalance events and zero intrablock gross turnover / NAV. This does **not** imply zero total trading turnover: the experiment's turnover diagnostic excludes the scheduled block-expiry close and pair reselection. For a one-day holding period those scheduled boundaries occur every day. The experiment is frictionless and does not model fees, bid/ask spreads, slippage, funding, financing, market impact, collateral conversion, margin tiers or liquidation mechanics. These are gross historical backtest metrics, not net profitability or executable alpha.

## Validation evidence

- Expected cadence set: 0, 1, 2, 3, 5, 7, 14, 30, 60, 90, 180, 365; extracted exactly 12 rows.
- Exact 60/1 key: one row per cadence; duplicate keys rejected; complete grid cardinality and full parameter-pair coverage checked.
- Independent extraction: second csv.reader pass matched the selected csv.DictReader row for every grid.
- Rebalance invariant: zero events and zero intrablock turnover for all 12 rows.
- Cadence invariance across status, eligibility, five performance metrics and both evidence counts: **PASS**.
- Reused baseline SHA-256: c0358202665e16342eae6c4660997dd97022bf7bc46f3e44c6193257fedfb9c6.
- Reused daily-grid SHA-256: b903f4670e84073c0c71d361385772f009a170283da9a2eb88df26039b68dcad.
- Permanent OOS ledger Git blob SHA: e49a3ce0756969bee39743ad8aaf8dab677384bd; SHA-256: 0c6e1f0bba752ca02b7767867151294bc43735fd8129296dca6ce565c6e32bf1.
- Permanent OOS QA Git blob SHA: fbdb4479afaf87c9824b1622d1ca2d847cc5b77e.
- The extraction workflow separately verifies that neither historical experiment tree nor the permanent OOS ledger/QA changes in the publication commit.

## Conclusion and limitations

All 12 cadence rows reproduce the same 60/1 metrics, status and evidence counts. Rebalance frequency therefore has no effect on this one-day holding configuration. This follows from the protocol: the scheduled expiry open closes/reselects the pair and is expressly excluded from intrablock resets.

This is a fixed-parameter, same-sample extraction, not an independently optimized configuration or a fresh out-of-sample test. The cadence experiment itself is a same-sample sensitivity study. No claim of net profitability, statistical significance or tradable alpha is made.

## Reproduction

Run: python research/analysis/sortino_60_1_frequency_analysis.py --repo-root .

The script uses only the Python standard library, reads the committed full grids, verifies their hashes and complete parameter coverage, performs an independent second-pass extraction, checks the 60/1 invariants and writes this report plus the CSV. It never runs a backtest.
