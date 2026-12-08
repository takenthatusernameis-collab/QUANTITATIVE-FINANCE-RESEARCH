# MEXC daily cross-sectional reversal replication — 9 December 2026

**Task ID:** `MEXC-DAILY-CROSS-SECTIONAL-REVERSAL-2026-12-09`  
**Status:** COMPLETED — REJECTED FOR THIS FIXED COHORT REPLICATION  
**Difficulty:** MEDIUM  
**Timebox:** 4 substantive cycles; hard deadline 13 December 2026, 04:20 UTC  
**Data mode:** offline replay of the pinned MEXC recovery artifact only  
**Live trading / capital:** prohibited

## Objective

Test one fixed, literature-established one-day cross-sectional reversal rule on the pinned 256-contract MEXC USDT perpetual current-catalogue survivor cohort:

> Does buying the previous day's cross-sectional losers and shorting its winners produce a positive next-day open-to-open return after funding, fees and slippage?

This is a venue/instrument replication, **not a novelty claim**. Cryptocurrency short-horizon reversal is already documented, with important liquidity and universe dependence. The task must not be expanded into a parameter search or a new anomaly claim.

## Literature and novelty boundary

- Zaremba et al., [Up or down? Short-term reversal, momentum, and liquidity effects in cryptocurrency markets](https://doi.org/10.1016/j.irfa.2021.101908): reports that the last day's return predicts subsequent cross-sectional returns, with reversal concentrated in less liquid cryptocurrencies and momentum among the most tradable assets.
- Kozlowski, Puleo and Zhou, [Cryptocurrency return reversals](https://ssrn.com/abstract=4256709): documents reversal at daily, weekly and monthly rebalancing frequencies in an earlier broad crypto sample.
- Dobrynskaya, [Cryptocurrency Momentum and Reversal](https://doi.org/10.3905/jai.2023.1.189): reports short-horizon momentum and longer-horizon reversal, illustrating horizon dependence.
- Kiefer and Nowotny, [Reversal in Cryptocurrency Returns](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6703978): studies 8–10-week formation windows, which are not the one-day horizon specified here.

The MEXC study is a bounded replication of the one-day reversal claim. Do not claim that a venue-specific result is new. Do not condition on Amihud/ILLIQ, volatility, market cap, listing age or any subgroup; those would create additional hypotheses.

## Pinned data and source gate

Use only recovery artifact `16097339015`:

- ZIP SHA-256: `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`.
- Coverage SHA-256: `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f`.
- Sorted 256-symbol digest: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`.
- Raw contract detail SHA-256: `53ad457038f46ef703fd1dbcb0f327ac342645cd59233d839ae688c29b257f51`.
- Catalogue snapshot SHA-256: `8b6aee4664dcf624119e179942233de3975dad40b55e62af5b0784a22c17ac50`.
- Fixed calendar: 731 daily bars per symbol, 7 December 2024 through 7 December 2026.

Before outcomes:
1. Recheck ZIP, coverage, catalogue-manifest, raw-contract and catalogue-snapshot hashes.
2. Reconstruct the exact fixed 256-symbol cohort from the pinned coverage file; verify the sorted symbol digest.
3. Reconcile every symbol to exactly one raw contract record: perpetual product type, USDT quote/settlement, positive contractSize.
4. Verify every selected candle and funding member hash against coverage; verify daily timestamps, duplicates, gaps, OHLC validity and funding settlement ordering/counts.
5. Verify the common funding-history start. Do not assume missing early funding is zero.

No `amount` field is used by this hypothesis. Do not request MEXC data, use Spot endpoints, expand the universe, or change the cohort. The current-catalogue survivor cohort is not a historically accepted MEXC universe; keep `source_acceptance` and `historical_universe_acceptance` as `NOT_ESTABLISHED`.

If any pinned-source invariant fails, stop before outcome analysis and close/park this candidate as `INCONCLUSIVE/INFEASIBLE` with the exact failure. Do not silently drop symbols or rows.

## Frozen hypothesis and portfolio

- Daily signal at completed close (t): `r[i,t] = close[i,t] / close[i,t-1] - 1`.
- Rank all 256 contracts by (r[i,t]), ascending; exact ties break by ascending symbol.
- Long the 64 lowest-return contracts (prior-day losers), equal dollar weight (+1/64) each.
- Short the 64 highest-return contracts (prior-day winners), equal dollar weight (-1/64) each.
- Gross exposure 2.0x; net dollar exposure 0.0x; no volatility scaling or other filters.
- Entry at next daily open (t+1); exit at open (t+2). One-day open-to-open holding period, daily rebalance. No overlapping positions.
- Charge turnover at initial entry, each daily rebalance and terminal close. Track long and short legs separately.
- Controls: long-only prior-day losers; short-only prior-day winners; 1x equal-weight daily-rebalanced 256-contract cohort; passive equal-weight price-only HODL.
- No alternative lookback, holding period, sort width, weighting scheme, universe or parameter grid.

## Chronology and funding treatment

Calendar index 0 is 2024-12-07.

- Development signals: (t=1,ldots,435), 435 daily observations, with (t+2<438).
- Fully funded development subset: (tge191), 245 observations. The first 190 development intervals are not fully funded.
- Exploratory validation: (t=438,ldots,581), 144 daily observations, with (t+2<584).
- The final 147 bars (indices 584–730) are not used for outcomes.
- The validation panel has prior repository exposure; it is **exploratory, not pristine OOS**.

For the full development sample, report price-and-cost-only returns with funding excluded, not assumed zero. Report the 245-observation fully funded development subset separately with funding. Validation funding must use settled events strictly inside the open-position interval; positive rates debit longs and credit shorts. Use daily-open notional as an explicitly labelled proxy. Funding settlement time is not publication time.

## Costs, metrics and inference

- Fee assumption: 8 bp per traded notional side.
- Slippage stress: 0, 2.5, 5 and 10 bp per traded notional side.
- These are assumptions, not observed historical fills. Do not claim executable capacity from daily OHLC.
- Report additive initial-NAV net return (not compounded account return), annualized arithmetic mean, annualized volatility, daily Sharpe, additive maximum drawdown, win rate, HAC/Newey–West lag 7, and circular block bootstrap (block length 7, 5,000 replicates, seed `20261209`).
- Also report price/funding/fees/slippage attribution by leg, turnover, gross/net exposure, holdings count and maximum single-name weight.
- Report daily per-observation validation output, with exact signal/entry/exit dates and leg attribution.
- Keep the 1x equal-weight benchmark risk mismatch explicit; do not describe it as a beta-matched benchmark.

## Decision rule

Advance only if the validation return is positive after costs, directionally consistent with the fully funded development subset, both long and short legs contribute as hypothesized, the result is not dominated by one isolated observation, uncertainty is acceptably bounded, and the strategy offers a defensible improvement over the 1x rebalanced cohort benchmark. Otherwise reject or close as inconclusive. The known literature overlap means a positive result supports only a MEXC replication, not novelty.

## Execution and handoff

1. Read the README and the MEXC data-workflows skill before changing acquisition or analysis code.
2. Implement a small offline replay module and deterministic tests; no new GitHub Actions workflow, command bridge, scheduler or external automation.
3. Freeze and verify the source gate before calculating any strategy outcomes.
4. Run the fixed replication once, then independently regenerate the outputs byte-for-byte.
5. Audit timing, funding boundaries, turnover, fees, short-leg sign, benchmark accounting and all sample boundaries.
6. Commit the task, implementation, tests, machine-readable results, daily validation output and a concise conclusion. Update the README handoff pointer.
7. Do not resume the closed Amihud candidate or tune the reversal specification. Continue independent research if this task is blocked.

No API credentials, private endpoints, live orders, paper-trading loop, capital deployment or future-data capture are authorized.


## Completion record — 8 December 2026

The frozen replication completed on the pinned artifact. The exact 256-symbol cohort and all selected candle/funding member hashes, row counts, daily bars and funding history reconciled. Fourteen deterministic tests passed and the full offline replay regenerated outputs byte-for-byte.

At 8 bp fee plus 5 bp slippage per traded side, the 144-observation validation additive return was -0.7204 initial-NAV units; 95% circular block-bootstrap CI for the daily mean was [-0.006749, -0.003260], with HAC lag-7 t=-5.686. Both legs were net-negative; the long loser leg lost on price, while the short winner leg's positive price contribution was overwhelmed by funding and costs. The result was negative after fees even at zero slippage and materially underperformed the 1x equal-weight daily-rebalanced cohort benchmark. The fully funded development subset was negative.

Disposition: reject this specified one-day reversal replication for this fixed current-catalogue survivor cohort. This is not a rejection of all crypto reversal and does not establish full-universe source acceptance. See [results](../experiments/20261208-daily-cross-sectional-reversal/RESULTS.md), [task closure](../experiments/20261208-daily-cross-sectional-reversal/TASK_CLOSURE.md) and [reproducibility archive](../experiments/20261208-daily-cross-sectional-reversal/REPRODUCIBILITY.zip).

The next bounded task is [MEXC 50-day cross-sectional momentum long/short replication](MEXC-50D-CROSS-SECTIONAL-MOMENTUM-2026-12-09.md). It is a distinct, frozen exploratory replication; it is not a novelty claim.
