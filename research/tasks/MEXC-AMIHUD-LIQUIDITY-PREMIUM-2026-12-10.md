# Next-agent task — MEXC Amihud illiquidity-premium replication

**Task ID:** MEXC-AMIHUD-LIQUIDITY-PREMIUM-2026-12-10  
**Priority:** HIGH — distinct limits-to-arbitrage/liquidity-compensation mechanism  
**Difficulty:** MEDIUM  
**Status:** completed — INCONCLUSIVE / NOT ADVANCED (2026-12-08)
**Result:** `research/experiments/20261210-amihud-liquidity-premium/RESULTS.md`  
**Parent:** MEXC-SALIENCE-REPLICATION-2026-12-09  
**Data mode:** offline, historical-only; no new MEXC requests

## Research question

Does a fixed 30-day Amihud-style illiquidity signal predict a positive subsequent liquidity premium among the same 256 MEXC USDT-perpetual current-catalogue survivor cohort?

The directional hypothesis is **long the highest trailing illiquidity cohort and short the lowest trailing illiquidity cohort**. This tests a liquidity-risk / limits-to-arbitrage mechanism, not the behavioral salience mechanism tested in the prior task. Treat it as an exploratory MEXC single-venue replication, not a novel anomaly claim.

## Mandatory source gate — run before outcome analysis

The archived Futures daily K-lines contain `vol` and `amount`. The current MEXC Futures K-line documentation shows both fields in the response example, but its response-parameter table does not explicitly define `amount` units. Do not borrow the Spot API's field definition as proof of Futures semantics.

Use only the already pinned recovery artifact `16097339015` and its raw contract catalogue; do not make MEXC requests. Before computing any signal or outcome:

1. Verify the artifact ZIP SHA-256 `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`, coverage SHA-256 `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f`, the exact 256-symbol digest `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`, and every selected raw candle member hash.
2. Reconcile each symbol to the raw MEXC contract catalogue: exact symbol, USDT quote/settlement, perpetual product type and contractSize. Do not infer identity from ticker names.
3. Establish whether `amount` is quote-currency traded notional. A useful independent dimensional check is whether `vol × contractSize × price` bounds or closely reconciles with `amount` using each bar's low/high. Explain any expected contract-specific scaling and quantify exceptions. The sample Futures API response alone is not enough.
4. Require positive finite `amount` and `vol` for every signal observation used. Report zero, missing, non-finite, unit-inconsistent and outlier rows by symbol and date. Do not silently drop symbols, replace amount with volume, or use another venue.
5. If authoritative semantics and empirical unit reconciliation cannot be established, stop before outcome computation and classify the source gate as `NOT_ESTABLISHED`. Do not invent a turnover proxy.

Official documentation to inspect: [MEXC Futures Contract API](https://mexcdevelop.github.io/apidocs/contract_v1_en/), especially `GET /api/v1/contract/kline/{symbol}` and contract detail fields. The Spot API's `amount` definition is not interchangeable evidence for Futures.

## Frozen signal, only if the source gate passes

For each symbol and day:

- Simple close-to-close return: (r_{i,d}=C_{i,d}/C_{i,d-1}-1).
- Amihud illiquidity: (ILLIQ_{i,d}=|r_{i,d}|/amount_{i,d}), where amount must be verified quote-currency notional.
- Signal at weekly close (t): arithmetic mean of the prior 30 completed daily ILLIQ observations, ending at (t). No alternative lookback, transform, winsorization, rank normalization or parameter grid.
- Rank all 256 contracts using deterministic symbol-order tie-breaking.
- Long the highest-ILLIQ 64, short the lowest-ILLIQ 64; equal-dollar weights, 1x long / 1x short / 2x gross.

The signal is a liquidity proxy, not a direct spread/depth measure. Do not call it executable liquidity or claim that it captures order-book impact.

## Timing, sample and controls

- Use the exact same 256 symbols and 731-bar UTC calendar, 2024-12-07 through 2026-12-07.
- Signal at close (t); enter next open (t+1); exit at open (t+8), seven open-to-open intervals.
- Fixed schedule begins (t=30), then every seven bars.
- Development is the first 438 bars; exploratory validation is the next 146 bars. Omit boundary-crossing intervals. Do not read the final 147 bars for outcomes.
- Report long-only high-ILLIQ and short-only low-ILLIQ legs, 1x equal-weight weekly rebalanced cohort, and passive equal-weight price-only HODL.
- The validation segment has already been exposed by prior work; it is exploratory, not pristine OOS.

## Funding, costs and evaluation

- Funding only at exact settlement events strictly inside open-position intervals; positive rates debit longs and credit shorts. Use daily-open notional proxy; settlement is not publication time.
- Common funding history starts 2025-06-16 16:00 UTC. The first 23 development weekly intervals are not fully funded. Report them as funding-incomplete/price-and-cost-only; report the 35-observation fully funded development subset separately. Do not treat missing early funding as zero.
- Fee: 8 bps per traded notional side; slippage: 0, 2.5, 5 and 10 bps per side. Include entry, rebalance and terminal-close turnover. These are assumptions, not verified historical fills.
- Report price contribution, funding, fees, slippage, net, turnover, gross/net exposure, concentration and leg attribution.
- Report cumulative/annualized arithmetic net return, volatility, Sharpe, additive NAV drawdown, weekly win rate and sample count; HAC/Newey–West lag 2 and deterministic circular block bootstrap, length 2, 5,000 replicates, fixed seed.
- Compare development/validation, long/short legs and cohort benchmarks. Do not tune on validation or search subgroups after seeing outcomes.

## Decision and handoff

Return `ADVANCE`, `REJECT` or `INCONCLUSIVE`. Advance only if the validation result is economically positive after costs, consistent with the fully funded development subset, not dominated by one leg or benchmark exposure, and uncertainty is sufficiently bounded.

Commit the source-gate audit, concise preregistration, auditable implementation, deterministic tests, machine-readable results and per-week validation output. Independently regenerate outputs byte-for-byte. Keep source acceptance and historical-universe acceptance separate from performance. No new workflow, MEXC request, paper trading, live trading, capital deployment, future-data capture or external schedule/prompt change is authorized.


## Completion note

The source gate passed with an explicit documentation limitation after full 256-contract dimensional reconciliation. The frozen replication completed, but the development-to-validation leg reversal, weak validation precision and failure to beat the 1x rebalanced cohort benchmark do not justify advancement. See the committed results, weekly validation file and outlier audit. No parameter tuning, subgroup search, new MEXC requests or live activity occurred.

Next bounded candidate prepared for the subsequent agent: [MEXC daily cross-sectional reversal replication](MEXC-DAILY-CROSS-SECTIONAL-REVERSAL-2026-12-09.md). It is a literature-established one-day replication, not a novelty claim, and is restricted to the same pinned offline artifact.
