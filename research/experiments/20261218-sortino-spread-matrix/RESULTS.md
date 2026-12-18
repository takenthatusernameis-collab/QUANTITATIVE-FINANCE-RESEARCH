# MEXC Sortino spread matrix — results

**Disposition:** exploratory full-sample ranking; not validated or executable trading alpha.

- Universe: 1,180 perpetuals; 1,180 candle members SHA-256 verified.
- Grid: 133,956 combinations (lookback 1–366 × holding 1–366).
- Statuses: {'COMPUTED': 38717, 'NAV_EXHAUSTED': 70906, 'INSUFFICIENT_HISTORY_OR_COVERAGE': 24297, 'COMPUTED_PARTIAL': 36}.
- Best eligible Sortino: **2232.96** at lookback **314 days** / scheduled holding **100 days** (COMPUTED; 100.00% coverage).
- Best 100% coverage setting: **2232.96** at lookback **314 days** / holding **100 days**.
- Cumulative return: -24.8219%; annualized volatility: 364717.6701%; max drawdown: -99.9968%; valid daily observations: 1,800.
- Best setting's realised holding: **1800 position-days** across 18 selected blocks (mean 100.00 days); exposure-guard early exits: **0**.
- Entry gross exposure: **1.0× starting NAV**; inverse-volatility weights are asymmetric where realized volatilities differ. Maximum observed gross exposure/current NAV across selected blocks: **50,722.1×**.
- Highest Sortino among all defined rows: lookback 314 / holding 100, Sortino 2232.96, 1800 observations and 100.00% coverage; this setting also passes the minimum evidence floor. The raw-winner curve and ledger are published separately.
- Tail-risk diagnostic: minimum observed equity was **0.00359%** of starting equity on 2024-12-09; maximum one-day return was **+809,928.348%** on 2024-12-10. The selected Sortino is dominated by a near-total NAV collapse followed by an extreme rebound; it is not an economically credible risk-adjusted result. The largest observed gross/current-NAV ratio is **50,722.1×**.

## Final implementation contract

One highest raw long-direction Sortino contract long and one lowest raw Sortino contract short; one distinct contract per side. Allocate the initial 1.0× total gross exposure using inverse realized volatility: each leg's entry weight is proportional to 1 / its own trailing sample standard deviation, and the two weights sum to 1.0. The legs are not forced to have equal notionals or equal weights. Signals use completed UTC daily closes; entries occur at the next UTC daily open. Contract quantities stay fixed throughout the scheduled holding block. Do not rebalance, resize, or close positions because gross exposure/current NAV, net exposure, or leverage drifts. Close/reselect only at scheduled expiry. The 1-day volatility edge case uses absolute one-day return because sample standard deviation is undefined.

At entry, total gross quote notional is 1.0× starting NAV. There is deliberately **no intraperiod gross-exposure-to-current-equity ceiling**. As prices and NAV change, gross exposure, net exposure and leverage relative to current NAV may move above or below 1.0× until expiry. This is the intended fixed-quantity drift rule, not continuous 1× maintenance. The synthetic calculation does not model exchange margin requirements, maintenance margin, collateral, or liquidation. If NAV reaches or falls below zero, the path is marked `NAV_EXHAUSTED` because subsequent compounding from non-positive equity is not economically meaningful; this is a solvency boundary, not an exposure-triggered early exit. A held position with a missing required price observation is censored at its last measurable open and is never forward-filled or substituted.

The score is the full-sample annualized zero-target Sortino of daily open-to-open portfolio returns; the denominator is the RMS of negative daily returns, with zero/cash days retained. The final incomplete holding period is marked to the last available open. Coin-margined inverse contract PnL is converted from settlement coin to its USD quote at the current mark, yielding the same quote-normalized price return; stablecoin quotes are treated at par. Funding and transaction costs are excluded.

## Evidence limits

This is the 1,180-contract current-catalogue survivor cohort observed in one MEXC contract-detail response, not a historically complete or independently proven exhaustive MEXC universe. Historical listing/delisting coverage and catalogue exhaustiveness remain NOT_ESTABLISHED. The snapshot includes 8 `apiAllowed=false` and 5 isolated-only contracts because universe membership was not narrowed by execution eligibility. Data begins 2021-01-01; the common signal formation start is 2022-01-02 and the first portfolio return is 2022-01-04. Ragged bars and missing selected-contract prices are not forward-filled, interpolated or replaced. A selected missing entry remains cash; a held position with an unmeasurable gap stops that parameter path at its last measurable open. The snapshot does not contain a complete category/session calendar, historical spread/depth/fills, or intraday price path. The curve is quote-normalized strategy PnL, not a full collateral/margin account: coin-collateral FX, actual exchange margin tiers, funding, liquidation mechanics, spreads, fees, slippage and market impact are not modeled.

The winner is selected from 133,956 configurations on the same full sample, and the repository has prior exposure to this dataset. The maximum is therefore subject to severe multiple-testing and selection bias; no pristine OOS result is claimed. The winning combination is ranked solely by its own Sortino among evidence-eligible settings, not selected by cumulative return.

## Files

- `GRID_RESULTS.csv.gz`: every parameter combination sorted by its own Sortino; overall and eligible ranks, evidence status and coverage are explicit.
- `SORTINO_MATRIX.csv`: 366 × 366 pivot of each combination's own Sortino.
- `STATUS_MATRIX.csv`: 366 × 366 matrix of history/coverage status.
- `BEST_EQUITY_CURVE.csv`: daily best eligible-configuration curve; unmeasurable dates are blank.
- `BEST_REBALANCE_LEDGER.csv`: selected contracts, inverse-vol entry weights, holding duration, ending exposures and exposure drift.
- `BEST_RAW_SORTINO_EQUITY_CURVE.csv` and `BEST_RAW_SORTINO_REBALANCE_LEDGER.csv`: the unfiltered raw Sortino leader, with its evidence eligibility status retained.
- `BEST_FULL_COVERAGE_EQUITY_CURVE.csv`: separate full-coverage comparator when available.
- `INDEPENDENT_REPRODUCTION.json`: separate reconstruction of the selected curve and ledger from raw candle members.
- `TOP_100_ALL_DEFINED.csv` and `TOP_100_ELIGIBLE.csv`: explicit raw and minimum-evidence leaderboards.
- `SORTINO_MATRIX_HEATMAP.png`: display-only heatmap (extreme values clipped for legibility; CSV values are exact).
- `BEST_EQUITY_CURVE.png` and `BEST_RAW_SORTINO_EQUITY_CURVE.png`: plots of the evidence-eligible path and separate raw Sortino leader.
- `PREREGISTRATION.md`: user hypothesis and final implementation contract, with explicit record-status caveat.
- `METHODS_AND_REFERENCE_INSPIRATION.md`: public agentic-finance research context and safety/licensing boundaries.
- `TASK_CLOSURE.md`: final disposition and reasons the result is inconclusive.
- `sortino_spread_matrix.py`, `test_sortino_spread_matrix.py`, `independent_reproduce.py`, and `validate_outputs.py`: primary engine, deterministic tests, independent engine, and output validator.
- `FINAL_QA.json`: deterministic post-run invariants and independent reproduction status.
- `RESULTS.json`: machine-readable methodology, coverage, rankings, position diagnostics and output hashes.
