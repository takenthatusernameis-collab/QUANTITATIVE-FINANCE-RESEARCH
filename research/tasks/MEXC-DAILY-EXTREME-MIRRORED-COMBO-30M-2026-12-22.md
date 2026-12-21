# MEXC daily-extreme mirrored Futures Combo historical simulation

**Task ID:** MEXC-DAILY-EXTREME-MIRRORED-COMBO-30M-2026-12-22  
**Status:** FROZEN — DATA BLOCKED (no 30-minute execution panel is currently established)  
**User-directed rule set:** two mirrored Futures Combo portfolios, daily 24-hour extreme selection, 30-minute exposure rebalance.  
**Claim class:** historical strategy simulation only; no alpha or tradability claim until costs, funding, universe and execution gates pass.

## Objective

Simulate two equally funded, mirrored long/short portfolios on the MEXC perpetual-futures universe. The only signal is the completed trailing 24-hour return at each UTC daily candle close. The selected contracts remain fixed until the next UTC daily close. Portfolio weights are reset every 30 minutes without changing the selected contracts between daily signal events.

This is a distinct portfolio simulation, not a continuation or reinterpretation of the descriptive extreme-event tracker.

## Frozen strategy rules

### Signal and selection

1. Use completed UTC 1-day MEXC perpetual candles.
2. At each UTC daily candle close t, calculate each eligible contract's trailing 24-hour simple return as C_t/C_(t-1)-1, where C_t and C_(t-1) are adjacent completed daily closes exactly 86,400 seconds apart.
3. Rank all contracts meeting the frozen data-readiness and point-in-time eligibility rules. Select exactly one top gainer (maximum return) and one top loser (minimum return).
4. Resolve exact return ties by exchange symbol ascending; record tie counts and ranking gaps.
5. Freeze the two selected symbols until the next completed UTC daily candle close. Do not recalculate ranks at 30-minute intervals.
6. If either extreme is unavailable or invalid, do not silently substitute another rank. Apply the preregistered missing-signal policy and record the affected portfolio/day.

### Two mirrored portfolios

- **Combo A:** long the daily top gainer; short the daily top loser.
- **Combo B:** long the daily top loser; short the daily top gainer.

Each combo receives 50% of combined strategy NAV. Within each combo, allocate 50% of that combo's NAV to the long leg and 50% to the short leg. Thus, at target weights, each of the four legs represents 25% of combined NAV. Each combo is dollar-neutral at rebalance before costs; combined portfolio weights are also equal across the two combos. Preserve separate Combo A and Combo B equity curves and report the equal-weight combined portfolio.

Base case is 1.0x gross notional to each combo's allocated NAV (100% gross / 0% net per combo), with no leverage or compounding beyond marked-to-market NAV. Any leverage variant must be a separately frozen sensitivity, never silently blended into the base case.

### 30-minute rebalance

- Rebalance at every UTC half-hour boundary (00:00 and 00:30, etc.) using the latest available 30-minute execution mark/open and the current marked-to-market NAV.
- At each rebalance, restore combined NAV allocation to 50% Combo A / 50% Combo B, then restore each combo's long and short notionals to 50% / 50% of that combo's NAV.
- Rebalance quantities/notionals only. Do not change the selected symbols between daily signal closes.
- A new daily signal becomes active at the first valid 30-minute execution timestamp at or after the completed daily close. The execution timestamp and signal-availability ordering must be explicit; no use of a 30-minute bar's close to fill at that same bar's open.
- Maintain target weights after each scheduled rebalance until the next half-hour boundary; mark P&L continuously from available intraday observations.
- Do not invent fills across missing bars. Record skipped rebalance timestamps, stale prices, and any uninvested cash separately.

## Universe and point-in-time controls

The repository's current broad MEXC panel contains 1,167 active cross-margin perpetuals selected from a 1,180-contract catalogue snapshot. The existing manifest explicitly says catalogue exhaustiveness, source acceptance and historical listing/delisting completeness are NOT_ESTABLISHED. This current survivor cohort must not be represented as a historically complete universe.

For this simulation:
- Retain the full observed catalogue and all categories/quote/settlement denominations in coverage accounting; do not impose an arbitrary top-N, crypto-only or USDT-only filter.
- Establish point-in-time instrument eligibility, listing/delisting intervals, contract identity changes, and quote/settlement numeraire conversion before claiming cross-sectional historical completeness.
- Separate universe membership, 24-hour signal readiness, 30-minute execution readiness, and portfolio/account eligibility.
- Do not drop short-history or unavailable contracts from catalogue accounting; mark them ineligible only for the affected timestamp with a reason code.
- No ranking on today's surviving contracts may be described as a historical all-MEXC universe without an explicit survivor-cohort caveat.

## Data feasibility gate — must pass before simulation

The existing data/mexc/research_universes/20261208-active-cross-margin-all-categories/candles_panel.csv.gz is the established historical panel. Its manifest records 619,271 candle rows across the 1,167-member cohort and a requested daily-history interval; it does not establish a 30-minute execution panel. Daily OHLCV cannot reconstruct 30-minute marks, fills, turnover, intraday drawdown or 30-minute rebalancing.

Before any outcome calculation:
1. Inspect existing repository data/manifests for native MEXC 30-minute OHLCV or finer bars and verify interval, timestamps, symbol coverage, source hashes and exact historical coverage.
2. If the required intraday panel is absent, mark BLOCKED_DATA_RESOLUTION; do not synthesize 30-minute bars from daily OHLCV, interpolate prices, assume fills at daily closes, or report a 30-minute backtest.
3. Use only already-authorized data-acquisition routes. This task does not itself authorize new MEXC requests, workflow dispatches, schedule/cron changes, protected-panel access or external data.
4. If a valid already-authorized intraday archive exists, pin its exact artifact/run/hash and freeze the usable cohort and period before computing strategy outcomes.

## P&L, costs and accounting

- Track quantity, notional, mark price, cash, realized/unrealized P&L, turnover, rebalance trades, and separate equity for both combos and the combined portfolio.
- Apply contract-specific linear-perpetual mechanics and defensible quote/settlement conversion. Never mix non-USD-denominated contract P&L into a common NAV without a documented conversion series.
- Include realized funding cash flows only where the historical funding event, rate, settlement timestamp and contract position are verifiable. Preserve missing funding as missing; do not forward-fill or infer settlement schedules.
- Include point-in-time maker/taker fees appropriate to the modeled fills, bid/ask spread, slippage and market impact. If reliable historical costs are unavailable, report gross results and break-even friction thresholds only; do not label returns net or executable.
- Charge costs on every entry, exit and 30-minute rebalance trade, including both legs and both mirrored combos. Prevent double-counting where netting is explicitly modeled; otherwise keep the two bots' accounting separate.
- Include liquidation/margin only if the required historical margin tiers and contract mechanics are verified. Otherwise clearly exclude them and prohibit leveraged-tradability claims.

## Required outputs and validation

- Frozen source/universe/execution coverage manifest and reason-coded coverage ledger.
- Daily signal ledger with each date's top gainer/loser, returns, tie counts, breadth and exact signal timestamp.
- 30-minute target-weight/rebalance ledger with quantities, pre/post weights, turnover, skipped events and price provenance.
- Trade/funding/fee ledger; separate Combo A, Combo B and combined equity curves; drawdown and exposure reports.
- Gross, cost-adjusted (only where costs are supported), and friction break-even results.
- Unit tests for signal timing, exact 24-hour adjacency, ties, daily symbol freeze, mirrored directions, 50/50 bot allocation, 50/50 leg allocation, 30-minute schedule, missing intraday bars, stale marks, costs, funding signs and no look-ahead.
- Independent reproduction through a materially separate calculation path and deterministic byte-identical outputs.
- Chronological OOS validation where the available point-in-time history supports it. If not, report infeasibility or exploratory evidence without weakening the frozen design.

## Boundaries

Research only. No live/paper trading, exchange bot creation, account access, capital deployment, schedule changes, workflow dispatch, credential changes or new data acquisition without separate authorization. No manual user intervention as an implementation dependency. If the 30-minute source gate cannot be satisfied through an already-authorized autonomous route, preserve this frozen design and record BLOCKED_AUTONOMOUS or BLOCKED_DATA_RESOLUTION; do not fabricate a pass.
