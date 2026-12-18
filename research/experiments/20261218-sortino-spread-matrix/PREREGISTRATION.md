# Research specification — MEXC Sortino-ranked inverse-volatility spread matrix

**Experiment ID:** `20261218-sortino-spread-matrix`  
**Specification date:** 2026-12-18 (revised implementation contract)  
**Claim class:** exploratory historical strategy backtest; no claim of validated or executable alpha  
**Data mode:** offline replay of one pinned MEXC historical acquisition artifact; no new MEXC request, live trading, paper trading, or external automation change.

## Record status and scope

The user supplied the core hypothesis and the 1–366 day lookback/holding-period ranges. This durable specification records the corrected implementation contract. It does **not** falsely claim to be a timestamped preregistration document created before every implementation iteration: earlier runs contained an exposure-triggered forced-exit rule that did not match the user's intended position lifecycle. Those results are superseded. Only the corrected full 133,956-combination result is reported in `RESULTS.*`.

## Hypothesis and fixed parameters

At each scheduled rebalance, rank every MEXC perpetual with sufficient point-in-time history by its trailing raw long-direction Sortino ratio. Hold exactly one distinct contract long (the highest Sortino) and exactly one distinct contract short (the lowest Sortino). Allocate initial gross exposure using inverse realized volatility. The two leg weights are intentionally allowed to differ; they are not equal-weighted or dollar-neutral by construction. Normalize their **combined initial gross notional to 1.0× starting portfolio equity**. Do not select more than one contract per side, add a positive-Sortino gate, substitute the second-best asset after an entry failure, or change the selection rule across matrix cells.

The only two matrix parameters are:

- Sortino/volatility lookback: every integer from 1 through 366 days inclusive.
- Scheduled holding period: every integer from 1 through 366 days inclusive.

This produces exactly 366 × 366 = **133,956** parameter combinations. Each row is ranked by that combination's own full-sample geometric annualized Sortino ratio: annualized compounded growth (CAGR, zero minimum acceptable return) divided by annualized downside deviation. The conventional arithmetic-mean Sortino is also retained as a diagnostic but is not the portfolio grid's ranking statistic. Tie-breaks are shorter lookback and then shorter holding period. The ranking includes every defined row. A separate evidence-eligible rank is published to expose sparse or incomplete rows.

## Signal, entry sizing, and position lifecycle

Signals are formed after the UTC daily close using only completed close-to-close returns. The new holdings enter at the next UTC daily open. At scheduled expiry, the same lookback is recalculated from then-available completed returns and new positions enter at the next daily open. There is no daily rebalance, no interim candidate replacement, and no target-weight reset while a scheduled block is active. Position quantities are fixed at entry and held through the scheduled holding-period expiry, subject only to the explicitly documented data-observability and NAV-solvency boundaries below.

At entry, let `sigma_L` and `sigma_S` be the trailing realized volatilities of the selected long and short. The initial weights are:

`w_L = (1 / sigma_L) / ((1 / sigma_L) + (1 / sigma_S))`

`w_S = (1 / sigma_S) / ((1 / sigma_L) + (1 / sigma_S))`

Thus `w_L + w_S = 1.0`, but `w_L` and `w_S` need not be equal. The lower-volatility leg receives more initial gross notional. For a one-day lookback, sample standard deviation is undefined; the deterministic one-observation proxy is absolute one-day return. Zero/non-finite volatility is not silently replaced: that scheduled block remains in cash.

## Signal and portfolio performance ratios

For each candidate contract and decision date, use its trailing `L` completed daily simple returns. Contract selection retains the original raw long-direction arithmetic Sortino:

`mean(r) / sqrt(mean(min(r, 0)^2)) * sqrt(365)`.

Positive/zero returns contribute zero to the downside-RMS denominator. If downside RMS is zero and mean return is positive, the signal score is positive infinity; if both are zero, score is zero. Symbols are sorted alphabetically before rank selection, providing a deterministic tie-break. The long is the raw maximum; the short is the raw minimum after excluding the selected long.

For ranking portfolio lookback/holding configurations, use **geometric annualized Sortino** with zero minimum acceptable return:

`CAGR / (sqrt(mean(min(portfolio_daily_return, 0)^2)) * sqrt(365))`.

CAGR is `(ending_equity / starting_equity) ** (365 / measured_daily_observations) - 1`. Zero-return days are retained in the downside-deviation denominator. The conventional arithmetic-mean portfolio Sortino is reported separately as a diagnostic only. This distinction is explicit because arithmetic mean returns can be dominated by a single extreme rebound after a near-total loss, yielding a positive arithmetic Sortino despite negative compounded ROI. Geometric Sortino's sign necessarily follows compounded ROI. If terminal NAV is non-positive, the score is undefined and the path is classified as NAV exhausted.

## 1.0× initial gross exposure and unrestricted drift

The combined long-plus-short quote notional equals **1.0× starting portfolio equity at entry**. The inverse-volatility weights can create unequal long and short notionals. Both contract quantities are then fixed until scheduled expiry.

There is **no continuous 1.0× gross/current-equity ceiling**. As prices change and portfolio NAV changes, gross exposure, net exposure, each leg's portfolio weight, and gross leverage relative to current NAV are allowed to drift naturally. They may exceed or fall below 1.0×. The system must not resize, rebalance, flatten, or enter cash merely because any of these measures crosses 1.0×. Normal position closure and reselection happen only at scheduled holding-period expiry.

The backtest records each selected block's inverse-volatility entry weights, end gross/net exposure relative to starting NAV and current NAV, and maximum observed gross/current-NAV exposure. These diagnostics make drift inspectable.

A non-positive marked NAV is recorded as `NAV_EXHAUSTED` and ends that parameter path because compounding from non-positive equity is not economically meaningful. This is a mathematical solvency boundary, not a synthetic gross-exposure cap or a MEXC liquidation simulation. Actual exchange margin, maintenance requirements, collateral conversion, and liquidation mechanics are not modeled; therefore a path whose gross/current-NAV exposure rises above 1.0× is not proof that the exchange account could sustain it.

## Contract P&L and missing data

All daily strategy P&L is normalized to the contract's USD quote. Linear contracts use price-ratio P&L. For inverse coin-margined contracts, the published MEXC inverse P&L expression is calculated in settlement coin and converted into USD quote at the current mark; this yields the same quote-normalized price-ratio return for a fixed face quantity. USD and stablecoin quote currencies are treated at par. Actual conversion spreads are not modeled.

A missing selected entry price leaves the scheduled block in cash. Missing selected prices after entry are never forward-filled, interpolated, or replaced by another asset. The path is measured only through the last fully observed open-to-open interval, then marked unmeasurable and stopped; this is a data-censoring boundary, not a discretionary trading exit. Six quarantined malformed source rows are not repaired; their surrounding valid observations remain usable.

## Sample, evidence floor, and ranking transparency

The common signal-formation start is 2022-01-02 UTC, after the maximum 366-day warm-up. The first strategy return is 2022-01-04 UTC. The final incomplete scheduled block is marked to the last available open; the matrix does not require the last block to complete a full scheduled hold.

The raw all-defined leaderboard includes every finite or infinite Sortino with its observation count, coverage, status, and overall rank. To prevent short paths from being presented as robust results, the separate eligible leaderboard requires at least 365 measured daily portfolio returns and at least three valid holding blocks, and only statuses `COMPUTED`, `COMPUTED_PARTIAL`, or `NAV_EXHAUSTED`. These are evidence-reporting thresholds, not a new strategy parameter and not a filter on the raw ranking.

## Costs, holdout, and claim limits

Funding, fees, spread, slippage, market impact, borrow/financing, intraday execution, collateral conversion, exchange margin tiers, and liquidation mechanics are excluded. Funding `settleTime` is an event timestamp rather than a verified publication/availability timestamp, so it is not used as a signal or cash-flow input in this experiment.

The best parameter pair is chosen from the same full sample used to calculate its performance. No pristine chronological holdout was reserved or evaluated. The 133,956-configuration search is subject to severe multiple-testing and selection bias. The result is exploratory, not a validated trading strategy, forecast, or execution-ready return. The underlying MEXC catalogue is a single observed current catalogue response; historical listing/delisting completeness and independent catalogue exhaustiveness remain `NOT_ESTABLISHED`.
