# Session report — 2026-12-14: idiosyncratic-volatility premium

## Execution sequence

The requested preparation period was completed before repository execution: 19 successive 20-second terminal intervals (380 seconds total), each used as a prompt-refinement checkpoint. The final scope preserved the current README contract, exact active assignment, source hash, protected-panel restriction, pre-outcome freeze, independent reproduction and successor handoff.

## Reconciliation

- Latest pre-work main: `4beb8cd6e80ba9d04b1c2f6bee0607f034e2a222`.
- Current canonical assignment: issue #124; environment prerequisite: issue #125.
- Exact task: [MEXC-NEXT-HYPOTHESIS-AFTER-INDEX-ORIGIN-BREADTH-REJECTION-2026-12-13.md](../../../research/tasks/MEXC-NEXT-HYPOTHESIS-AFTER-INDEX-ORIGIN-BREADTH-REJECTION-2026-12-13.md).
- Prior index-origin breadth result remains REJECT and was not reopened.
- A terminal runtime and artifact download were available in this run. Git clone was unavailable because the container could not resolve github.com; GitHub connector reads/writes were used for repository operations.

## Candidate screen and freeze

Three candidates were screened at most: idiosyncratic-volatility premium (selected), volatility-beta premium (too close to existing low-beta/commonality work), and intraday order-flow imbalance (infeasible from daily OHLCV). The selected outcome-level plan was committed as `d08f3c9` before forward-return evaluation. See [PREREGISTRATION.md](../../../research/experiments/20261214-idiosyncratic-volatility-premium/PREREGISTRATION.md).

## Empirical outcome

The frozen low-idiosyncratic-volatility signal predicted higher five-session peer-residual returns. Mean date-first rank IC was +0.06538693, exceeding the predeclared +0.042 MDE; the 95% seven-date circular block interval was [+0.04623573,+0.08408392]. The conditional log-idiosyncratic-volatility coefficient was −0.00379480 (95% interval [−0.00599598,−0.00166279]). The result is TEST_COMPLETED_ADVANCE, forecast-only.

## Independent reproduction and caveats

A separate standard-library/NumPy implementation verified the archive, all 1,167 eligible candle-member hashes, 619,271 rows, 964 OOS rankable symbols, 357,071 observations, 702 dates, primary rank IC, quintile spread, conditional coefficient and block intervals. See [INDEPENDENT_REPRODUCTION.md](../../../research/experiments/20261214-idiosyncratic-volatility-premium/INDEPENDENT_REPRODUCTION.md).

This is not a portfolio backtest, causal result or trading alpha. The current-active survivor cohort is not a historical point-in-time universe; the cross-sectional residual target is not numeraire-normalized P&L. Source and historical-universe acceptance remain NOT_ESTABLISHED.

## Next assignment

The next agent is assigned a separate pre-registered long/short portfolio test of the low-idiosyncratic-volatility signal, including next-open execution, full turnover, conservative fees/slippage, realized funding cash flows where reconciled, separate settlement-compatible sleeves, benchmark and date-block uncertainty. The successor task must not change the signal to rescue performance and must not aggregate unlike settlement currencies into a fictional common NAV.
