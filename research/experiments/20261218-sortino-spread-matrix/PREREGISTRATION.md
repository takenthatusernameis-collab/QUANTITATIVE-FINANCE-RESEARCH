# Research specification — MEXC Sortino-ranked inverse-volatility spread matrix

**Experiment ID:** `20261218-sortino-spread-matrix`  
**Specification date:** 2026-12-18  
**Claim class:** exploratory historical strategy backtest; no claim of validated or executable alpha  
**Data mode:** offline replay of one pinned MEXC historical acquisition artifact; no new MEXC request, live trading, paper trading, or external automation change.

## Record status and scope

The user supplied the core hypothesis and the 1–366 day lookback/holding-period ranges. This durable specification records the final implementation contract. It does **not** falsely claim to be a timestamped preregistration document created before every implementation iteration: preliminary runs exposed accounting errors and were discarded. The final, complete 133,956-combination result was generated after the daily-reweighting, missing-data, inverse-contract, and no-leverage accounting corrections below. Only the final run is reported in `RESULTS.*`.

## Hypothesis and fixed parameters

At each scheduled rebalance, rank every MEXC perpetual with sufficient point-in-time history by its trailing raw long-direction Sortino ratio. Hold exactly one contract long (the highest Sortino) and exactly one distinct contract short (the lowest Sortino). Size both legs by inverse realized volatility over the same lookback and normalize their entry weights to 1.0x total gross exposure. Do not select more than one contract per side, add a positive-Sortino gate, substitute the second-best asset after an entry failure, or change the selection rule across matrix cells.

The only two matrix parameters are:

- Sortino/volatility lookback: every integer from 1 through 366 days inclusive.
- Scheduled holding period: every integer from 1 through 366 days inclusive.

This produces exactly 366 × 366 = **133,956** parameter combinations. Each row is ranked by that combination's own full-sample annualized Sortino ratio. Sortino is the sole ranking statistic; tie-breaks are shorter lookback and then shorter holding period. The ranking includes every defined row. A separate evidence-eligible rank is published to expose (not hide) sparse or incomplete rows.

## Signal and execution timing

Signals are formed after the UTC daily close using only completed close-to-close returns. The new holdings enter at the next UTC daily open. At scheduled expiry, the same lookback is recalculated from then-available completed returns and new positions enter at the next daily open. There is no daily rebalance, no interim candidate replacement, and no target-weight reset while a scheduled block is active. Position quantities are fixed at entry; weights are allowed to drift naturally with prices.

## Sortino and inverse-volatility formulas

For each candidate contract and decision date, use its trailing `L` completed daily simple returns. The score is zero-target annualized Sortino:

`mean(r) / sqrt(mean(min(r, 0)^2)) * sqrt(365)`.

Positive/zero returns contribute zero to the downside-RMS denominator; cash days are retained in the portfolio-level Sortino. If downside RMS is zero and mean return is positive, the score is positive infinity; if both are zero, score is zero. Symbols are sorted alphabetically before rank selection, providing a deterministic tie-break. The long is the raw maximum; the short is the raw minimum after excluding the selected long.

Inverse volatility is `1 / sample_std(r)` for each selected leg, normalized so the two positive weights sum to 1.0x initial gross exposure. For a one-day lookback, sample standard deviation is undefined; the deterministic one-observation proxy is absolute one-day return. Zero/non-finite volatility is not silently replaced: that scheduled block remains in cash.

## No leverage, contract P&L, and missing data

The experiment interprets “no leverage” conservatively as a **daily maximum gross marked notional / current equity of 1.0x**. If fixed quantities cause the mark-to-market gross exposure to exceed remaining equity, both positions are flattened at that observed daily open and the portfolio remains in cash until the originally scheduled holding-period expiry. No fresh signal or substitute contract is selected early. This rule can cause a scheduled long holding period to become a much shorter realized hold; every early flat is recorded in the rebalance ledger. It is a transparent synthetic risk constraint, not a reproduction of MEXC margin tiers or its liquidation engine.

All daily strategy P&L is normalized to the contract's USD quote. Linear contracts use price-ratio P&L. For inverse coin-margined contracts, the published MEXC inverse P&L expression is calculated in settlement coin and converted into USD quote at the current mark; this yields the same quote-normalized price-ratio return for a fixed face quantity. USD and stablecoin quote currencies are treated at par. Actual conversion spreads are not modeled.

A missing selected entry price leaves the scheduled block in cash. Missing selected prices after entry are never forward-filled, interpolated, or replaced by another asset. The path is measured only through the last fully observed open-to-open interval, then marked unmeasurable and stopped. No zero return is imputed for a held but unpriceable position. Six quarantined malformed source rows are not repaired; their surrounding valid observations remain usable.

## Sample, evidence floor, and ranking transparency

The common signal-formation start is 2022-01-02 UTC, after the maximum 366-day warm-up. The first strategy return is 2022-01-04 UTC. The final incomplete scheduled block is marked to the last available open; the matrix does not require the last block to complete a full scheduled hold.

The raw all-defined leaderboard includes every finite or infinite Sortino with its observation count, coverage, status, and overall rank. To prevent short paths from being presented as robust results, the separate eligible leaderboard requires at least 365 measured daily portfolio returns and at least three valid holding blocks, and only statuses `COMPUTED`, `COMPUTED_PARTIAL`, or `NAV_EXHAUSTED`. These are evidence-reporting thresholds, not a new strategy parameter and not a filter on the raw ranking.

## Costs, holdout, and claim limits

Funding, fees, spread, slippage, market impact, borrow/financing, intraday execution, collateral conversion, exchange margin tiers, and liquidation mechanics are excluded. Funding `settleTime` is an event timestamp rather than a verified publication/availability timestamp, so it is not used as a signal or cash-flow input in this experiment.

The best parameter pair is chosen from the same full sample used to calculate its performance. No pristine chronological holdout was reserved or evaluated. The 133,956-configuration search is subject to severe multiple-testing and selection bias. The result is exploratory, not a validated trading strategy, forecast, or execution-ready return. The underlying MEXC catalogue is a single observed current catalogue response; historical listing/delisting completeness and independent catalogue exhaustiveness remain `NOT_ESTABLISHED`.
