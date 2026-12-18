# MEXC Sortino spread matrix — results

**Disposition:** exploratory full-sample ranking; not validated or executable trading alpha.

- Universe: 1,180 perpetuals; 1,180 candle members SHA-256 verified.
- Grid: 133,956 combinations (lookback 1–366 × holding 1–366).
- Statuses: {'INSUFFICIENT_HISTORY_OR_COVERAGE': 8616, 'COMPUTED': 125143, 'COMPUTED_PARTIAL': 84, 'NAV_EXHAUSTED': 113}.
- Best eligible Sortino: **4.11018** at lookback **201 days** / scheduled holding **328 days** (COMPUTED; 100.00% coverage).
- Best 100% coverage setting: **4.11018** at lookback **201 days** / holding **328 days**.
- Cumulative return: 24.7838%; annualized volatility: 13.0725%; max drawdown: -4.0522%; valid daily observations: 1,800.
- Best setting's realised holding: **7 position-days** across 6 selected blocks (mean 1.17 days); **6 blocks** were flattened early by the strict 1x gross-to-equity rule. It remained in cash on 1,793/1,800 observed days.
- Highest Sortino among all defined rows (not evidence-eligible): lookback 51 / holding 86, Sortino 23.3315, 172 observations and 9.56% coverage; excluded from the best designation by the minimum evidence rule. Its separate raw-winner curve and ledger are published.

## Frozen implementation choices

One highest raw long-direction Sortino contract long and one lowest raw Sortino contract short; one contract per side; inverse-volatility weights normalized to 1.0x total gross exposure at entry; positions held as fixed quantities and never resized during a scheduled holding block. Signals are formed at UTC close and entered at the next UTC open. At every daily open, if marked gross notional exceeds remaining portfolio equity, both positions are forcibly closed at that observed open and the portfolio remains in cash until the original scheduled expiry; no replacement contracts are selected early. At scheduled expiry, the same lookback is recomputed and the next pair is entered at the next open. The 1-day volatility edge case uses absolute one-day return because sample standard deviation is undefined.

The score is the full-sample annualized zero-target Sortino of daily open-to-open portfolio returns; the denominator is the RMS of negative daily returns, with zero/cash days retained. The final incomplete holding period is marked to the last available open. Coin-margined inverse contract PnL is converted from settlement coin to its USD quote at the current mark, yielding the same quote-normalized price return; stablecoin quotes are treated at par. Funding and transaction costs are excluded.

## Interpretation of the no-leverage constraint

The 201/328 winner did **not** remain invested for 328 days in each block: all six selected blocks triggered the 1.0x gross-exposure-to-current-equity guard after 1–2 days, for seven known invested days in total. The strategy then stayed in cash until each scheduled rebalance date. This is a material interaction between inverse-volatility long/short weights, fixed quantities, the no-leverage constraint and long scheduled horizons. The +24.78% cumulative return and 4.11 Sortino describe this risk-liquidated, mostly-cash path; they must not be interpreted as a continuously held 328-day position strategy. If strict no-leverage is retained, early forced exits are necessary to prevent exposure from exceeding remaining equity while keeping quantities fixed.

## Evidence limits

This is the 1,180-contract current-catalogue survivor cohort observed in one MEXC contract-detail response, not a historically complete or independently proven exhaustive MEXC universe. Historical listing/delisting coverage and catalogue exhaustiveness remain NOT_ESTABLISHED. The snapshot includes 8 `apiAllowed=false` and 5 isolated-only contracts because universe membership was not narrowed by execution eligibility. Data begins 2021-01-01; the common signal formation start is 2022-01-02 and the first portfolio return is 2022-01-04. Ragged bars and missing selected-contract prices are not forward-filled, interpolated or replaced. A selected missing entry remains cash; a held position with an unmeasurable gap stops that parameter path at its last measurable open. The snapshot does not contain a complete category/session calendar, historical spread/depth/fills, or intraday price path. The curve is quote-normalized strategy PnL, not a full collateral/margin account: coin-collateral FX, actual exchange margin tiers, funding, liquidation mechanics, spreads, fees, slippage and market impact are not modeled.

The winner is selected from 133,956 configurations on the same full sample, and the repository has prior exposure to this dataset. The maximum is therefore subject to severe multiple-testing and selection bias; no pristine OOS result is claimed. The 201/328 combination is ranked solely by its own Sortino among evidence-eligible settings, not selected by cumulative return.

## Files

- `GRID_RESULTS.csv.gz`: every parameter combination sorted by its own Sortino; overall and eligible ranks, evidence status and coverage are explicit.
- `SORTINO_MATRIX.csv`: 366 × 366 pivot of each combination's own Sortino.
- `STATUS_MATRIX.csv`: 366 × 366 matrix of history/coverage status.
- `BEST_EQUITY_CURVE.csv`: daily best eligible-configuration curve; unmeasurable dates are blank.
- `BEST_REBALANCE_LEDGER.csv`: selected contracts, entry weights, holding duration and early-exit reason.
- `BEST_RAW_SORTINO_EQUITY_CURVE.csv` and `BEST_RAW_SORTINO_REBALANCE_LEDGER.csv`: the unfiltered raw Sortino leader, explicitly marked as insufficient evidence when it fails the minimum coverage floor.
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
