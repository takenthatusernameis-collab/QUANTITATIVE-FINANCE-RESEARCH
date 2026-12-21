# Preregistration — MEXC daily-extreme mirrored Futures Combo simulation

**Frozen:** 2026-12-22 before any strategy outcome calculation  
**Parent task:** research/tasks/MEXC-DAILY-EXTREME-MIRRORED-COMBO-30M-2026-12-22.md  
**Status:** FROZEN — 30-minute data feasibility unresolved  
**Claim class:** historical strategy simulation; no validated alpha claim.

## Frozen strategy

At each completed UTC daily candle close, calculate trailing 24-hour return for every eligible MEXC perpetual with adjacent completed daily bars: r(i,t)=C(i,t)/C(i,t-1)-1. Select the single highest-return contract and the single lowest-return contract. Resolve ties by symbol ascending. Freeze both symbols until the next daily close.

- Combo A: long top gainer / short top loser.
- Combo B: long top loser / short top gainer.
- Combined strategy NAV is allocated 50% to each combo.
- Each combo allocates 50% of its NAV to each leg.
- Therefore each of four legs targets 25% of combined NAV.
- Base case: 1.0x gross notional per combo allocation, no leverage.
- Every 30 minutes, rebalance notionals/quantities to those target weights using then-current marked-to-market NAV. Do not rerank or change symbols during the day.
- A new daily selection takes effect at the first valid 30-minute execution timestamp at or after the signal close, with strict no-look-ahead ordering.

## Required data gate

The established 1,167-contract repository panel contains 619,271 candle rows, but its manifest describes a daily historical panel and does not establish 30-minute data. The daily panel is insufficient to reconstruct 30-minute rebalances. Before any performance calculation, verify an already-authorized native 30-minute or finer MEXC archive, including interval, timestamp semantics, source hashes, symbol coverage, gaps and point-in-time contract availability. If none exists, stop with BLOCKED_DATA_RESOLUTION. Do not synthesize intraday prices, interpolate, assume fills, or present daily OHLC as a 30-minute simulation.

## Universe and source

Retain the complete observed MEXC perpetual catalogue in coverage reporting, across categories and quote/settlement denominations. The current active 1,167-contract cohort is a current-catalogue survivor cohort, not a proven historical universe. Historical listing/delisting, contract changes, and quote/settlement conversion must be separately established. Membership, signal readiness, intraday execution readiness and account eligibility remain distinct.

## Execution and accounting

Use native 30-minute bars or finer observations with exact timestamps. At each rebalance, record target and actual weights, quantity changes, turnover, price source, stale/missing prices and skipped rebalance events. No fills may be inferred from a bar close at that same bar's open. No missing interval is bridged.

Keep separate cash/P&L/equity for Combo A and Combo B and an equal-weight combined curve. Include fees, spread, slippage and impact only with defensible point-in-time evidence. Include funding only for verifiable historical settlement events and held positions. If exact historical costs are unavailable, report gross results and break-even friction thresholds; do not claim net executable returns. Do not claim leveraged tradability without verified margin/liquidation mechanics.

## Missingness and failure policy

No silent replacement of a missing top gainer/loser with the next-ranked contract. No stale-price execution, interpolated price, synthetic bar or carry-forward fill. Missing signal, missing execution bar, invalid contract, unavailable funding, and unavailable cost data each receive separate reason codes. Any cash fallback must be explicitly recorded and applied symmetrically to the affected combo leg; it must not alter the selected symbol ledger.

## Required reporting and validation

Persist daily signal, 30-minute rebalance, trade, funding, fee, coverage and equity ledgers. Report both combo equity curves and combined equity, drawdown, turnover, exposure, gross P&L, supported net P&L and friction break-even. Test exact 24-hour ranking, daily symbol freeze, mirrored directions, equal portfolio/leg weights, 30-minute schedule, no look-ahead, missingness and deterministic regeneration. Independently reproduce core outputs. Use chronological OOS only where supported by valid point-in-time data.

## Multiplicity and tuning

This is one frozen strategy specification, not a parameter search. Do not optimize the rebalance frequency, selection horizon, weighting, leverage or cost assumptions after seeing results. Any alternative must be separately preregistered before its outcomes are examined.

## Operational boundary

No new MEXC requests, workflow dispatches, schedule/cron changes, protected-panel access, external data, trading, bot creation or capital deployment are authorized by this preregistration. Use only existing authorized autonomous routes. If required data or execution capability is unavailable, preserve the frozen rules and report the blocker.
