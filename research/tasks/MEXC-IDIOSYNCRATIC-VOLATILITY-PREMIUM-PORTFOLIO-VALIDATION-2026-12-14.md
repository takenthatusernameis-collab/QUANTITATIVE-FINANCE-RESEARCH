# Successor task — net-cost long/short validation of the MEXC idiosyncratic-volatility premium

**Parent:** completed issue #124. **Start:** next agent activation. **Difficulty:** HIGH; maximum four substantive cycles or five calendar days.  
**Mode:** pinned MEXC offline evidence only. This is a new investability hypothesis, not a reopening of the forecast test.

## Question

Does the frozen 60-session leave-one-out idiosyncratic-volatility signal produce a positive, robust, net-of-cost low-volatility-long / high-volatility-short return when implemented as separate MEXC settlement-compatible sleeves?

The prior forecast-only test advanced with mean rank IC +0.06538693 (95% seven-date interval [+0.04623573,+0.08408392]). That does not establish investable alpha. Do not tune the signal or claim the prior residual-return spread is a portfolio return.

## Frozen signal to carry forward

- Use the exact 60-consecutive-daily-residual-return standard deviation defined in [the prior preregistration](../experiments/20261214-idiosyncratic-volatility-premium/PREREGISTRATION.md).
- Rebuild the leave-one-out peer factor within raw `typeLabel × quoteCoin`; require at least 9 peers.
- At each signal close, rank low idiosyncratic volatility long and high idiosyncratic volatility short within the same raw `typeLabel × quoteCoin × settleCoin` sleeve. Require at least 20 eligible names in each sleeve/date; do not silently drop members from the 1,167-contract universe.
- Use equal-dollar weights within each leg, 1.0x long and 1.0x short (2.0x gross, 0 net at formation). No leverage escalation.
- Form signals after close (t), enter at next available daily open, and exit at the open after five consecutive daily holding sessions. Rebalance on non-overlapping five-session decision dates. Any gap invalidates that symbol/trade; never bridge or interpolate.
- Keep each quote/settlement-compatible sleeve as a separate return stream. Do not combine USDT, USDC, USD1, USD or non-stable settlement assets into one NAV without a defensible point-in-time numeraire conversion.

## Costs and funding

- Freeze a conservative baseline of 8 bp exchange fee plus 5 bp slippage per side per traded notional (13 bp/side); apply to the **full entry, exit and rebalance turnover**, not half-turnover shortcuts.
- Report gross and net results and a cost sensitivity grid. Do not substitute current catalogue fee tiers for historical fee schedules.
- Funding is a realized holding-period cash flow, not a predictor. Use only funding settlement events whose per-symbol pages/counts and hashes reconcile; include events strictly inside the holding interval using the position direction and notional. Report coverage and missing-event limitations. If the funding conversion/contract mechanics cannot be justified for a sleeve, report both no-funding and conservative funding sensitivity and do not call the result fully net.
- Do not infer funding publication time from `settleTime`; it is used only as the realized cash-flow event time.

## Benchmarks, inference and decision

- Freeze a same-sleeve equal-weight long-only benchmark and a zero-net equal-weight market-neutral benchmark before outcomes.
- Report each sleeve separately: long leg, short leg, gross spread, fees, slippage, funding, net spread, turnover, concentration, beta/market exposure, Sharpe, Sortino, max drawdown, win rate and profit factor.
- Use date-block uncertainty aligned to the non-overlapping five-session holding period; report the number of independent holding blocks and a pre-outcome MDE. Do not use symbol-level IID standard errors.
- Advance only if the combined evidence is positive across eligible sleeves, net of all measurable costs, the 95% block interval for net spread is above zero, and neither leg/benchmark attribution reveals that the result is solely a pathological short squeeze or one-symbol concentration. Otherwise reject or mark inconclusive under a frozen rule.
- This remains exploratory unless a genuinely untouched future period and point-in-time historical universe are available. No alpha promotion from the prior forecast-only result.

## Data and protected boundaries

Use only MEXC run 48133793141 / artifact 16212166674 / exact ZIP SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`. Verify ZIP CRC, the 1,167-member eligibility predicate, per-symbol candle/funding hashes and funding pagination reconciliation. Retain all categories, quote/settlement denominations, ragged histories and reason-coded gaps. The two zero-candle symbols and six quarantined OHLCV rows remain explicit.

Do not access protected separate 256-panel candle indices 584–730. Do not make new MEXC requests, dispatch/edit workflows, capture future data, trade, deploy capital, change credentials, use proxies/VPN/IP rotation, or modify schedules/cron/external automation. Source and historical-universe acceptance remain NOT_ESTABLISHED.

## Required outputs

1. Committed pre-outcome portfolio plan and exact sleeve-readiness/MDE audit.
2. Deterministic primary runner, independent reproduction, focused regression tests and machine-readable results.
3. Per-sleeve gross/net/cost/funding attribution and full benchmark comparison.
4. Honest disposition; no parameter rescue or post-outcome universe change.
5. Update README, experiment registry, human/machine boards and research-efficiency scorecard; run the offline research-state validator.
6. Close this task only after independent reproduction and canonical handoff; prepare one bounded successor.
