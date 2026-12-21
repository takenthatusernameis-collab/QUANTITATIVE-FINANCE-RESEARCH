# MEXC Sortino spread matrix — results

**Disposition:** exploratory full-sample ranking; not validated or executable trading alpha.

- Universe: 1,180 perpetuals; 1,180 candle members SHA-256 verified.
- Grid: 133,956 combinations (lookback 1–366 × holding 1–366).
- Statuses: {'INSUFFICIENT_HISTORY_OR_COVERAGE': 24297, 'COMPUTED': 38717, 'COMPUTED_PARTIAL': 36, 'NAV_EXHAUSTED': 70906}.
- Best eligible Sortino: **3.405** at lookback **2 days** / scheduled holding **267 days** (COMPUTED; 100.00% coverage).
- Best 100% coverage setting: **3.405** at lookback **2 days** / holding **267 days**.
- Geometric Sortino: 3.405; arithmetic Sortino diagnostic: 2.93655; CAGR: 59.8851%.
- Cumulative return: 911.7672%; annualized volatility: 31.0672%; max drawdown: -28.9427%; valid daily observations: 1,800.
- Best setting's realised holding: **1800 position-days** across 7 selected blocks (mean 257.14 days); exposure-guard early exits: **0**.
- Entry gross exposure: **1.0× starting NAV**; inverse-volatility weights are asymmetric where realized volatilities differ. Maximum observed gross exposure/current NAV across selected blocks: **1.2×**.
- Highest Sortino among all defined rows: lookback 57 / holding 37, Sortino 36.0652, 172 observations and 9.56% coverage; this setting does not pass the minimum evidence floor. The raw-winner curve and ledger are published separately.
- Tail-risk diagnostic: minimum observed equity was **103.96477%** of starting equity on 2022-01-04; maximum one-day return was **+22.204%** on 2025-10-11. The geometric Sortino numerator is CAGR, so its sign agrees with compounded performance; arithmetic Sortino is retained separately as a diagnostic. The largest observed gross/current-NAV ratio is **1.2×**.

## Final implementation contract

One highest raw long-direction Sortino contract long and one lowest raw Sortino contract short; one distinct contract per side. Allocate the initial 1.0× total gross exposure using inverse realized volatility: each leg's entry weight is proportional to 1 / its own trailing sample standard deviation, and the two weights sum to 1.0. The legs are not forced to have equal notionals or equal weights. Signals use completed UTC daily closes; entries occur at the next UTC daily open. Contract quantities stay fixed throughout the scheduled holding block. Do not rebalance, resize, or close positions because gross exposure/current NAV, net exposure, or leverage drifts. Close/reselect only at scheduled expiry. The 1-day volatility edge case uses absolute one-day return because sample standard deviation is undefined.

At entry, total gross quote notional is 1.0× starting NAV. There is deliberately **no intraperiod gross-exposure-to-current-equity ceiling**. As prices and NAV change, gross exposure, net exposure and leverage relative to current NAV may move above or below 1.0× until expiry. This is the intended fixed-quantity drift rule, not continuous 1× maintenance. The synthetic calculation does not model exchange margin requirements, maintenance margin, collateral, or liquidation. If NAV reaches or falls below zero, the path is marked `NAV_EXHAUSTED` because subsequent compounding from non-positive equity is not economically meaningful; this is a solvency boundary, not an exposure-triggered early exit. A held position with a missing required price observation is censored at its last measurable open and is never forward-filled or substituted.

The portfolio ranking score is geometric annualized zero-target Sortino: annualized CAGR divided by annualized downside deviation (the RMS of negative daily returns multiplied by sqrt(365)); zero-return days remain in the denominator. This deliberately uses compounded growth rather than arithmetic mean daily return in the numerator, preventing isolated rebound days from generating a strongly positive ranking when compounded ROI is negative. The conventional arithmetic-mean Sortino is separately reported as `arithmetic_sortino_diagnostic` and is not used to rank the portfolio parameter grid. Per-contract signal selection remains based on the original raw long-direction arithmetic Sortino, as specified. The final incomplete holding period is marked to the last available open. Coin-margined inverse contract PnL is converted from settlement coin to its USD quote at the current mark, yielding the same quote-normalized price return; stablecoin quotes are treated at par. Funding and transaction costs are excluded.

## Evidence limits

This is the 1,180-contract current-catalogue survivor cohort observed in one MEXC contract-detail response, not a historically complete or independently proven exhaustive MEXC universe. Historical listing/delisting coverage and catalogue exhaustiveness remain NOT_ESTABLISHED. The snapshot includes 8 `apiAllowed=false` and 5 isolated-only contracts because universe membership was not narrowed by execution eligibility. Data begins 2021-01-01; the common signal formation start is 2022-01-02 and the first portfolio return is 2022-01-04. Ragged bars and missing selected-contract prices are not forward-filled, interpolated or replaced. A selected missing entry remains cash; a held position with an unmeasurable gap stops that parameter path at its last measurable open. The snapshot does not contain a complete category/session calendar, historical spread/depth/fills, or intraday price path. The curve is quote-normalized strategy PnL, not a full collateral/margin account: coin-collateral FX, actual exchange margin tiers, funding, liquidation mechanics, spreads, fees, slippage and market impact are not modeled.

The winner is selected from 133,956 configurations on the same full sample, and the repository has prior exposure to this dataset. The maximum is therefore subject to severe multiple-testing and selection bias; no pristine OOS result is claimed. The winning combination is ranked solely by its own Sortino among evidence-eligible settings, not selected by cumulative return.

## Files

- `GRID_RESULTS.csv.gz`: every parameter combination sorted by geometric Sortino; arithmetic Sortino diagnostic, CAGR, overall and eligible ranks, evidence status and coverage are explicit.
- `SORTINO_MATRIX.csv`: 366 × 366 pivot of each combination's own geometric Sortino (CAGR / annualized downside deviation).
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


## Monthly-holding configuration check — current committed grid

The user-requested one-year Sortino / monthly reselection configuration is already represented in this experiment's 366 × 366 grid. The current committed baseline grid was re-ranked after correcting the full-ranking input hash to match the committed RESULTS.json manifest.

The exact fixed-day monthly approximations below use lookback_days=365 and rebalance_days=0 (no intrablock reset; the pair is reselected at scheduled holding expiry). The ranking artifact passed its full 1,607,472-row QA check and records the current baseline source SHA-256 as c0358202665e16342eae6c4660997dd97022bf7bc46f3e44c6193257fedfb9c6.

| Holding days | CAGR | Maximum drawdown | Geometric Sortino | Valid holding blocks | Status |
|---:|---:|---:|---:|---:|---|
| 28 | -68.4223% | -99.9011% | -0.738548 | 65 | COMPUTED |
| 29 | +0.0575% | -85.6821% | 0.000939 | 63 | COMPUTED |
| 30 | -100.0000% | -100.0000% | Undefined | 28 | NAV_EXHAUSTED |
| 31 | -100.0000% | -100.0000% | Undefined | 27 | NAV_EXHAUSTED |

**Disposition:** the 30- and 31-day variants exhaust NAV. The 29-day result is effectively flat after an 85.7% drawdown; the 28-day result loses 68.4% annualized and experiences a 99.9% drawdown. This is not evidence of a robust monthly edge.

### Refreshed downstream lineage and ranking (2026-12-21)

The earlier `STALE_BASELINE_REFERENCE` warnings have been resolved by regenerating the downstream experiments against the committed source hashes:

- Daily target-weight rebalance was fully recalculated over all 133,956 parameter pairs using the pinned MEXC archive. Workflow run 50717130148 passed regression tests, full-grid validation, scalar-reference replay and output-hash checks. The regenerated grid SHA-256 is `b903f4670e84073c0c71d361385772f009a170283da9a2eb88df26039b68dcad`.
- Rebalance-frequency sensitivity was recalculated for all ten additional cadences (2, 3, 5, 7, 14, 30, 60, 90, 180 and 365 days), each across all 133,956 parameter pairs. Workflow run 50717364541 passed cadence-accounting regression tests, source-grid integrity checks, scalar-reference checks and output hashes. Its QA manifest records the refreshed baseline and daily-grid hashes.
- The exact 60/1 extraction was rerun against all 12 current grids. Workflow run 50719880856 passed. All twelve rows are cadence-invariant and correctly report zero *intrablock* rebalance events/turnover, but the configuration is **not evidence-eligible**: it has only 172 valid daily observations (below 365) and one held-price data-gap block. This is not a successful 60/1 result.
- The full CAGR / absolute maximum-drawdown ranking was rebuilt from the 12 current grids. Workflow run 50719880859 passed its contract tests and QA with **1,607,472 / 1,607,472** combinations and no source-lineage warnings. The current ranking artifact is GitHub Actions artifact **17403289728**; the complete input and output SHA-256 manifest is in its QA file.

The highest same-sample CAGR / absolute-drawdown ratio in the refreshed evidence-eligible ranking is 3.2647 at a 21-day lookback, 90-day holding period and 7-day intrablock reset (CAGR 155.41%, maximum drawdown -47.60%, gross turnover / NAV 35.97). This is an in-sample, full-grid-selected leader with substantial multiple-testing bias; it is not OOS validation or net profitability. Fees, spread, slippage, funding, financing, collateral/margin, market impact and liquidation remain unmodeled.

The original fixed-quantity baseline grid and permanent OOS ledger/QA were not overwritten. The refreshed daily and cadence experiments are separate sensitivity variants, and the 365/28–31 monthly-approximation rows above remain sourced from the hash-verified fixed-quantity baseline grid.
