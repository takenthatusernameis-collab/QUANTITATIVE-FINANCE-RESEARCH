# Research specification — synthetic-spread cash overlay

**Experiment ID:** `20261220-synthetic-spread-cash-overlay`  
**Claim class:** chronological cash-overlay sensitivity with a previously inspected underlying-strategy holdout; not pristine independent confirmation or executable alpha.  
**Data mode:** offline replay of the exact pinned MEXC archive; no exchange requests, live trading, paper trading, scheduled-workflow changes, or external automation changes.

## 1. Question and hypothesis

Can a causal indicator calculated from the selected long/short synthetic spread move a Sortino-ranked portfolio into cash before material drawdowns, then re-enter early enough to capture subsequent rebounds, improving geometric annualized Sortino out of sample across different lookback/holding pairs and intrablock rebalance cadences?

The null is that the cash overlay does not improve risk-adjusted performance consistently after incremental overlay costs. A result that only improves one portfolio, one cadence, or one historical drawdown is not sufficient.

## 2. Frozen data and chronological split

- Reuse the exact existing archive SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.
- Preserve the original 1,180-contract MEXC perpetual cohort, exact source rows, ragged observations, UTC timing, and existing missing-data treatment.
- Training/development window: **2022-01-04 through 2024-12-31**.
- OOS evaluation window: **first return 2025-01-03 through 2026-12-08**.
- The holdout has previously been used to evaluate the underlying Sortino portfolios. It is therefore OOS relative to this newly specified overlay-selection procedure, but it is **not an untouched/pristine holdout**. State this limitation prominently in every report.
- Do not use any OOS result to select an indicator, threshold, portfolio configuration, or rebalance cadence.

## 3. Frozen portfolio panel

Use the following eight parameter pairs, selected from the existing training-only geometric-Sortino ranking. The training ranks and parameter pairs are frozen and must not be changed after viewing overlay results.

| Training rank | Lookback | Holding |
|---:|---:|---:|
| 1 | 2 | 279 |
| 2 | 3 | 276 |
| 3 | 44 | 133 |
| 4 | 41 | 133 |
| 10 | 66 | 200 |
| 25 | 291 | 263 |
| 60 | 283 | 263 |
| 99 | 290 | 262 |

For every pair, test all 12 intrablock target-weight reset cadences: **0, 1, 2, 3, 5, 7, 14, 30, 60, 90, 180 and 365 days**. Cadence 0 is fixed quantity; cadence 1 is daily target-weight reset. Preserve the existing scheduled holding-period pair reselection rule. This produces 96 paired portfolio/cadence comparisons before adding overlays.

## 4. Signal construction and information timing

The risk indicator operates on a separate, continuously observable **synthetic spread index**, not on the overlay's own NAV. For each scheduled block, use the same point-in-time selected long/short pair and entry inverse-volatility target weights as the underlying strategy. The shadow spread increment is the weighted long log-price return minus the weighted short log-price return. Accumulate these increments additively across block boundaries. This makes the spread signal observable even when the unfiltered portfolio's compounded NAV would have been exhausted; it is a signal index, not a claim that a bankrupt account can continue trading.

At each daily open, calculate the indicator only from completed open-to-open spread observations available through the preceding open. Apply the resulting risk-on/risk-off state to the next open-to-open return interval. There is no same-bar execution, intraday lookahead, forward filling, interpolation, or future price substitution. Signal warm-up may use the training-period spread history when evaluating OOS; OOS portfolio equity itself starts flat at the OOS boundary, matching the existing OOS methodology.

The selected pair remains unchanged until its scheduled holding-period expiry, whether invested or in cash. A cash exit closes the current legs. Re-entry within a block restores that block's original inverse-volatility target proportions against then-current overlay NAV. At a scheduled expiry, select the next pair using only the already-permitted trailing data; remain in cash if the indicator is risk-off.

## 5. Frozen candidate indicators

Test these six simple, interpretable rules. All values are evaluated on the lagged synthetic spread index.

1. **EMA 12/26:** risk-off when EMA(12) is below EMA(26); risk-on when EMA(12) is at or above EMA(26).
2. **Hysteretic SMA 20/50:** exit when spread index is below SMA(50); re-enter only when it is above SMA(20).
3. **Momentum 20/5:** exit when the trailing 20-day spread-index change is non-positive; re-enter when the trailing 5-day change is positive.
4. **RSI 14:** exit below 40; re-enter above 55; otherwise retain the prior state.
5. **Drawdown 50/10%:** exit when the spread index is at least 10% below its trailing 50-day high; re-enter only when it recovers above SMA(20).
6. **Downside-volatility regime:** exit when trailing 20-day downside RMS exceeds the expanding, past-only 90th percentile of the prior 365 available downside-volatility observations; re-enter when it falls below the prior-only 75th percentile. No threshold may use future observations.

Insufficient indicator history defaults to invested, not cash. Hysteresis state carries forward between observations. Do not add indicators or threshold variants after seeing results.

## 6. Baselines, costs and accounting

- Compare every overlay against its exact same-pair, same-cadence portfolio with no cash overlay.
- Keep the original portfolio return, holding-period selection, and cadence accounting unchanged.
- Report gross overlay performance and incremental overlay-only costs separately. Do not label results net of all trading costs.
- Base incremental cost assumption: **13 bp per one-way traded gross notional** (8 bp fee + 5 bp slippage proxy). Apply this to actual gross notional exited or entered at each cash-state transition. Stress at 8 bp and 20 bp per one-way gross notional.
- Existing scheduled pair reselection and intrablock rebalance costs are not fully modeled by this overlay cost proxy; clearly disclose that limitation rather than implying complete net performance.
- Report geometric annualized Sortino (CAGR / annualized downside RMS), CAGR, cumulative return, annualized volatility, maximum drawdown, cash-day fraction, number of exits/re-entries, incremental turnover/cost, and rebound/positive-return capture.
- Rebound capture is the share of the unfiltered shadow portfolio's positive daily P&L opportunities captured while the overlay is invested, with the exact formula documented. Also report the lag from a risk-off exit to re-entry and the largest missed positive-return days.

## 7. Training-only selection and OOS acceptance

Select at most one indicator globally using training data only. Aggregate paired results across the eight parameter pairs and 12 cadences; treat the eight lookback/holding pairs as the independent clustering units, not the 96 correlated cells.

A candidate can be selected only if it has positive median training Sortino improvement, positive median drawdown improvement, median invested fraction of at least 60%, and median positive-return capture of at least 80%. Rank qualifying candidates by median training Sortino improvement; break ties by lower incremental turnover and then higher rebound capture. If none qualifies, select no overlay and report the negative result.

After freezing the single selected rule, evaluate it once on the OOS window. Do not choose an alternative based on OOS. For a positive OOS conclusion require:
- positive median paired OOS Sortino improvement across the 96 cells;
- positive median Sortino improvement in at least 5 of the 8 parameter-pair clusters;
- a paired 20-day circular moving-block bootstrap 95% confidence interval for the median paired Sortino improvement whose lower bound is above zero;
- median maximum drawdown improvement;
- median invested fraction at least 60% and positive-return capture at least 80%;
- the direction of the result must not reverse under the 8 bp and 20 bp overlay-cost sensitivities.

If any acceptance condition fails, classify the result as inconclusive/rejected for promotion. Do not soften thresholds after seeing results. Report all 96 cells, not only winners.

## 8. Required validation and preservation

- Verify archive SHA-256 and ZIP CRC before parsing; verify 1,180 unique perpetual symbols and every candle member's stored hash/row count.
- Validate one-to-one pairing of all 96 portfolio/cadence paths and all overlay/baseline outputs.
- Reproduce cadence 0 on the selected parameter pairs against the permanent chronological OOS ledger within a stated numeric tolerance. Reproduce cadence 1 and at least one intermediate cadence against their corresponding committed source grids where available.
- Use an independently written scalar path/reference check for representative synthetic paths, including cash exit, re-entry, cadence reset, block expiry, missing prices and NAV exhaustion.
- Test no-lookahead timing explicitly: perturb future observations and assert earlier signals and positions remain unchanged.
- Preserve the original baseline, daily-rebalance, rebalance-frequency, permanent OOS ledgers/QA, all existing workflow schedules, and all external automations.
- Hash all generated artifacts, document source lineage and limitations, and publish the full paired panel and QA together.

## 9. Interpretation boundary

This is research on historical synthetic spread signals and overlay mechanics. The holdout was previously inspected for baseline research, the current MEXC cohort is a surviving current-catalogue snapshot rather than a proven historical universe, and full realistic costs, spread/depth, market impact, funding, financing, collateral, margin and liquidation are not all represented. A passing result is a candidate for later confirmation, not evidence of executable alpha or authorization for live trading.
