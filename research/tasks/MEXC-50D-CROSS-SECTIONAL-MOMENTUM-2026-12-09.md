# MEXC 50-day cross-sectional momentum long/short replication — 9 December 2026

**Task ID:** `MEXC-50D-CROSS-SECTIONAL-MOMENTUM-2026-12-09`  
**Status:** COMPLETED — frozen replication rejected for the pinned 256-contract survivor cohort  
**Difficulty:** MEDIUM  
**Timebox:** 4 substantive cycles; hard deadline 14 December 2026, 04:55 UTC  
**Data mode:** offline replay of pinned MEXC recovery artifact only  
**Live trading / capital:** prohibited

## Objective

Test one fixed, literature-established 50-day cross-sectional momentum rule on the pinned 256-contract MEXC USDT perpetual current-catalogue survivor cohort:

> Does buying the strongest 50-day performers and shorting the weakest 50-day performers produce positive next-day open-to-open returns after realized funding, fees and slippage?

This is a replication of an established momentum mechanism, not a novelty claim. It is materially distinct from the completed one-day reversal task: the signal uses a frozen 50-day formation return and the expected direction is continuation, not reversal. Do not add a parameter grid, subgroup filters or alternate horizons.

## Pinned data and source gate

Use only recovery artifact `16097339015` from Actions run `47902763003`:

- ZIP SHA-256: `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`.
- Coverage SHA-256: `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f`.
- Sorted 256-symbol digest: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`.
- Raw contract detail SHA-256: `53ad457038f46ef703fd1dbcb0f327ac342645cd59233d839ae688c29b257f51`.
- Catalogue snapshot SHA-256: `8b6aee4664dcf624119e179942233de3975dad40b55e62af5b0784a22c17ac50`.
- Common calendar: 731 daily bars per selected contract, 2024-12-07 through 2026-12-07 UTC.
- Common settled-funding history begins 2025-06-16T16:00:00Z; funding publication availability is not supplied.

Before outcomes, repeat the full source gate from the completed reversal task: ZIP/coverage/catalogue/raw-contract hashes; exact 256-symbol digest; one raw perpetual USDT contract record per symbol; every selected candle/funding member hash and row count; timestamp/duplicate/gap/OHLC checks; funding page/count/time/symbol reconciliation; at least 365 days of settled funding per selected symbol. Do not rely solely on the prior task's pass status—rerun the checks independently.

No new MEXC requests, Spot endpoints, universe expansion, external venue data or raw-data substitutions. This is a current-catalogue survivor cohort, not a complete point-in-time historical MEXC universe. Keep `source_acceptance` and `historical_universe_acceptance` as `NOT_ESTABLISHED`.

## Frozen hypothesis and portfolio

- At completed close `t`, compute the 50-calendar-day close return `close[i,t] / close[i,t-50] - 1` for every one of the 256 fixed contracts.
- Rank all 256 by that return; exact ties break by ascending symbol.
- Long the 64 highest-return contracts, equal dollar weight `+1/64` each; short the 64 lowest-return contracts, equal dollar weight `-1/64` each.
- Gross exposure 2.0x; net dollar exposure 0.0x; no volatility scaling, liquidity screen or additional factor neutralization.
- Enter at next daily open `t+1`; exit at open `t+2`. One-day open-to-open holding period, daily rebalance, no overlapping positions.
- Charge turnover at initial entry, each daily rebalance and terminal close. Track both legs separately.
- Controls: long-only top-64 winners; short-only bottom-64 losers; 1x equal-weight daily-rebalanced cohort; passive equal-weight price-only HODL.
- No alternate formation horizon, sort width, holding period, weighting, universe or parameter search.

## Chronology

Calendar index 0 is 2024-12-07.

- Development signals: `t=50..435` inclusive (386 observations). Report price-and-cost-only returns; do not treat unavailable earlier funding as zero.
- Fully funded development subset: `t=191..435` inclusive (245 observations), with settled funding.
- Exploratory validation: `t=438..581` inclusive (144 observations), with settled funding.
- Final bars `584..730` are excluded from all outcome functions. The validation period has prior repository exposure; it is exploratory, not pristine OOS. Do not claim independent confirmation.

## Funding, costs and accounting

- Funding is a realized cash flow only for settlement events strictly inside the open-position interval. Positive funding rates debit longs and credit shorts. Use daily-open notional as a disclosed proxy; never use funding as a predictive feature.
- Fee assumption: 8 bp per traded notional side.
- Slippage stress: 0, 2.5, 5 and 10 bp per traded notional side.
- A one-day 2x gross long/short book has 4x initial-NAV turnover per interval (open 2x plus close 2x); model the resulting fees and slippage explicitly. These costs are assumptions, not measured fills.
- Use additive initial-NAV accounting, not compounding. State that daily OHLC cannot model intraday spread, depth, impact, borrow/short constraints, margin or liquidation.

## Metrics and inference

Report additive net return, annualized arithmetic mean, annualized volatility, daily Sharpe, additive max drawdown, win rate, HAC/Newey–West lag 7, circular block bootstrap (block length 7, 5,000 replicates, seed `20261209`), price/funding/fees/slippage attribution by leg, turnover, gross/net exposure, holdings and maximum single-name weight. Persist the full daily validation series with exact signal/entry/exit dates and leg attribution. Compare with all frozen controls and the 1x benchmark; state the benchmark is not beta-matched.

## Decision rule

Advance only if the validation return is positive after costs, development direction is consistent, both legs contribute as hypothesized, the result is not dominated by one isolated observation, uncertainty is acceptably bounded, and it improves defensibly on the 1x rebalanced cohort benchmark. Otherwise reject or close as inconclusive. A positive result is only an exploratory MEXC survivor-cohort replication, not a novelty claim or full-universe result.

## Execution and handoff

1. Reconcile current `main` and README; read `.agents/skills/mexc-data-workflows/SKILL.md` before changing any acquisition code (no acquisition changes are expected).
2. Use a small offline replay module and deterministic tests. No new Actions workflow, command bridge, scheduler or external automation.
3. Freeze and verify the source gate before calculating outcomes.
4. Run the fixed replication once, independently regenerate outputs byte-for-byte, and audit timing, funding boundaries, turnover, costs, leg signs, benchmark accounting and sample limits.
5. Commit implementation, tests, machine-readable results, daily validation output, source manifest and concise conclusion. Update the README handoff pointer and close this task.
6. Do not reopen the rejected one-day reversal task or tune its specification. Continue independent research if this task is blocked.

No API credentials, private endpoints, live orders, paper-trading loop, capital deployment or future-data capture are authorized.


## Completion record — 2026-12-08

The pinned source gate passed for the exact 256-contract current-catalogue survivor cohort. The frozen daily 50-day momentum replay was executed and persisted under [the experiment results directory](../experiments/20261209-50d-cross-sectional-momentum/RESULTS.md).

At 8 bp fee plus 5 bp slippage per traded side, exploratory validation additive net return was -35.70% of initial NAV across 144 daily intervals. The fully funded development subset was also negative; both long and short legs were net-negative in validation; and the portfolio underperformed the 1x daily-rebalanced cohort benchmark. The rule is rejected for this fixed cohort and must not be tuned or reopened under this identity.

The validation period is exploratory, not pristine OOS. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. No outcomes from the final 147 bars were used.

The next task is [independent implementation and accounting audit](MEXC-50D-CROSS-SECTIONAL-MOMENTUM-INDEPENDENT-AUDIT-2026-12-09.md).


## Post-audit correction — 2026-12-08 (supersedes the original cost result above)

The independent implementation audit found that the original result charged drift-netted turnover (~0.545x mean) even though the frozen specification requires a full close plus full open on every one-day interval. The corrected replay charges 4.0x turnover for the 2.0x-gross long/short book and 2.0x for each 1.0x one-leg/cohort control. The original -0.3570416 validation figure above is superseded and must not be used.

Corrected validation at 8 bp fees plus 5 bp slippage per traded side is -1.0038059514485727 additive initial-NAV units across 144 observations; mean turnover is 4.0x. Price P&L is -0.3095617170735725, funding +0.054555765625, fees -0.4608 and slippage -0.288. Fully funded development is -1.3507189199614666. The long and short legs are both net-negative, and the strategy underperforms the 1x cohort control (-0.42070352065749606). The 144-row validation core fields reconcile to the previous file at six decimals; the full close/re-open cost fields are the corrected difference.

The corrected audit task is completed. See [corrected results](../experiments/20261209-50d-cross-sectional-momentum/RESULTS.md), [source manifest](../experiments/20261209-50d-cross-sectional-momentum/SOURCE_MANIFEST.json), [task closure](../experiments/20261209-50d-cross-sectional-momentum/TASK_CLOSURE.md) and [audit report](../../reports/sessions/2026-12-08/2026-12-08T094500Z_session-momentum-independent-audit-turnover-correction.md). Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED; the validation period remains exploratory and final indices 584–730 were not used for outcomes. The next task is [fresh candidate discovery](MEXC-FRESH-CANDIDATE-DISCOVERY-2026-12-08.md).
