# Next-agent task — MEXC cross-sectional low-volatility premium replication

**Task ID:** `MEXC-LOW-VOLATILITY-PREMIUM-2026-12-10`  
**Status:** CLOSED — INCONCLUSIVE / NOT ADVANCED  
**Priority:** HIGH — literature-grounded cross-sectional risk-factor replication  
**Difficulty:** MEDIUM  
**Budget:** maximum 4 substantive cycles or 5 calendar days, whichever expires first  
**Mode:** offline historical replication; research-only; no new MEXC requests

## Research question

Does a fixed trailing realized-volatility sort produce a positive subsequent low-volatility premium among the same 256-contract MEXC USDT-perpetual current-catalogue survivor cohort, after separating price return, realized funding and assumed trading costs?

This is a replication of an established risk-characteristic factor, not a novelty claim. It is distinct from prior volatility-compression forecasting: the feature is cross-sectional trailing realized volatility and the target is subsequent portfolio return, not forward realized volatility.

## Literature to review before outcomes

- Kaya and Mostowfi (2022), *Low-volatility strategies for highly liquid cryptocurrencies*: https://doi.org/10.1016/j.frl.2021.102422
- Pyo and Jang (2026), *Revisiting the low-volatility anomaly in cryptocurrency markets*: https://ideas.repec.org/a/eee/finlet/v97y2026ics1544612326003818.html
- Liu (2026 working paper), *What Funding Does to Crypto Factor Returns: Evidence from Perpetual Futures*: https://ssrn.com/abstract=7736138
- Chi et al. (2023), *An empirical investigation on risk factors in cryptocurrency futures*: https://doi.org/10.1002/fut.22425
- Fieberg, Liedtke and Zaremba (2024), *Cryptocurrency anomalies and economic constraints*: https://doi.org/10.1016/j.irfa.2024.103218

The literature is mixed: some studies report low-volatility premia, while perpetual-futures funding and trading constraints may erode them. The experiment must explicitly test the funding decomposition rather than assume spot-factor results transfer to MEXC perpetuals.

## Mandatory first actions

1. Reconcile exact latest `main` HEAD; read README, this task, institutional long/short policy, pair policy, discovery decision, and prior results for momentum, reversal, MAX, salience, Amihud, CLV, volatility compression, cohort breadth, cross-sectional dispersion and downside-shock asymmetry.
2. Record exact UTC start, MEDIUM difficulty rationale, four-cycle maximum, hard implementation/conclusion deadline (no later than five calendar days after start), code/config hash plan and frozen acceptance rules before outcome calculations.
3. Use only the already pinned offline inputs. Verify:
   - Recovery ZIP SHA-256: `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`
   - Coverage SHA-256: `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f`
   - Candle panel SHA-256: `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24`
   - Funding panel SHA-256: `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed`
   - Sorted 256-symbol digest: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`
4. Do not make MEXC or other-venue network requests. Use the shared input loader and its existing validation; do not duplicate or weaken it.

## Evidence boundary

- Fixed cohort: all 256 pinned symbols; no top-N, volume, market-cap, familiarity or performance filter.
- Common calendar: 731 daily bars, 2024-12-07 through 2026-12-07 UTC.
- Development: first 438 bars (indices 0–437).
- Exploratory chronological validation: next 146 bars (indices 438–583).
- Final 147 bars (indices 584–730) are excluded from all strategy outcome code. Do not open, summarize or use them for candidate selection.
- The panel has prior repository exposure. Validation is exploratory, not pristine independent OOS.
- The cohort is current-catalogue survivor-biased. Historical listing/delisting completeness, source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`.

## Frozen signal and portfolio

For each symbol i at completed daily close t:

1. Compute the sample standard deviation of the 30 most recent completed daily close-to-close log returns ending at or before t. Use exactly 30 observations; no annualization is needed for ranking.
2. Rank all 256 symbols ascending by this 30-return realized-volatility estimate. Deterministic tie-break: ascending symbol.
3. Long the lowest-volatility 64 and short the highest-volatility 64, equal-dollar weighted within each leg.
4. Target 1.0x NAV long and 1.0x NAV short: 2.0x gross, initially dollar-neutral only. Do not call this beta-neutral or market-neutral without measured evidence.
5. Signal at close t; enter/rebalance at next daily open t+1; exit at open t+8, seven open-to-open daily intervals. Rebalance every seven bars. First signal index t=30; then t += 7.
6. If any member of the fixed 256-symbol cohort lacks a valid signal or required next-open price, fail closed for that date. Do not silently drop or replace symbols.
7. No alternate lookback, weighting, portfolio width, holding period, transform, winsorization, volatility scaling, subgroup or parameter search.

This is a low-volatility characteristic sort, not a direct measure of market beta, order-book liquidity or executable risk.

## Funding, costs and accounting

- Price P&L: signed notional, with deterministic long/short sign tests.
- Funding: include only settlement events strictly inside the open-position interval: `entry_open < settleTime < exit_open`. Exclude exact entry and exit boundaries. Positive funding rates debit longs and credit shorts. Use the existing daily-open notional proxy.
- `settleTime` is an event timestamp, not proof of publication availability. Funding is realized P&L only, never a predictor.
- Common funding coverage begins 2025-06-16 16:00 UTC. Identify exactly which intervals are fully funded from the pinned panel. Do not treat missing early funding as zero; report price-and-cost-only intervals separately from fully funded development and validation.
- Fee: 8 bps per traded notional side.
- Slippage sensitivities: 0, 2.5, 5 and 10 bps per traded notional side.
- Charge full close plus full open turnover at every rebalance, including entry, terminal close and all leg membership changes. Derive turnover from actual weights; for a 2x gross long/short book it should be approximately 4x NAV per full rebalance interval.
- Fees/slippage are assumptions, not observed historical fills or a verified current fee schedule.

## Required comparisons and reporting

Report development, fully funded development subset and validation separately:
- Primary low-volatility long/short net and gross returns.
- Low-volatility long-only leg and high-volatility short-only leg.
- 1x equal-weight daily-rebalanced cohort and passive equal-weight price-only HODL.
- Price P&L, realized funding, fees, slippage and net separately.
- Cumulative and annualized arithmetic return, annualized volatility, Sharpe, additive NAV maximum drawdown, weekly win rate and observation count.
- Turnover, realized funding, fee/slippage drag, gross/net exposure, concentration and cohort-proxy beta.
- 0/2.5/5/10 bp slippage sensitivities.
- Explain whether funding drag is concentrated in one leg or extreme funding events; do not add a new conditional strategy.
- HAC/Newey–West with lag 2 and a deterministic circular block bootstrap (block length 2, 5,000 replicates, fixed seed 20261210), or document a mathematically justified equivalent frozen before outcomes.

Validation has only about 20 weekly observations and has prior dataset exposure. Explicitly assess low power and uncertainty. A positive point estimate alone is not sufficient.

## Required implementation and outputs

Use existing repository dependencies/patterns. No new package, workflow, dispatch bridge or framework.

Suggested paths:
- `research/mexc_low_volatility_premium.py`
- `tests/test_mexc_low_volatility_premium.py`
- `research/experiments/20261210-low-volatility-premium/PREREGISTRATION.json`
- `research/experiments/20261210-low-volatility-premium/RESULTS.md`
- `research/experiments/20261210-low-volatility-premium/RESULTS.json`
- `research/experiments/20261210-low-volatility-premium/WEEKLY_RESULTS.csv`

Deterministic tests must cover:
1. exact input hashes and 256-symbol digest;
2. 30 completed prior returns, exact close-time signal and no look-ahead;
3. signal at close t, entry at open t+1, exit at open t+8;
4. deterministic low/high 64 ranking and tie handling;
5. fixed-cohort fail-closed behavior;
6. signed long/short price P&L;
7. strict funding settlement entry/exit boundaries and sign;
8. entry/rebalance/terminal-close turnover and cost accounting;
9. final 147 bars are never read by outcome code;
10. byte-identical result regeneration.

## Decision standard

Return `ADVANCE`, `REJECT` or `INCONCLUSIVE`.

Advance only if:
- validation net is positive at 5 bp slippage per side;
- direction is consistent with the fully funded development subset;
- the result is not dominated by one leg, residual cohort beta or a handful of extreme observations;
- it offers a defensible risk-adjusted improvement over the 1x equal-weight cohort baseline;
- uncertainty is sufficiently bounded given the short validation sample; and
- funding and costs do not erase the apparent premium.

Do not lower the gates to obtain a positive conclusion. If evidence is weak or imprecise, close as `INCONCLUSIVE` or `REJECT` as appropriate; do not retune.

## Boundaries and handoff

No new MEXC requests, alternate-venue data, final-147-bar access, future-data capture, paper/mock trading, live orders, capital deployment, credentials, new Actions workflow, schedule change or external automation modification.

Commit reproducible implementation, tests, machine-readable outputs and concise report. Independently regenerate byte-for-byte, run existing deterministic tests through an already authorized path only, verify final `main` HEAD, and record one evidence-led next question. Do not automatically start a parameter variation.


## Execution closure — 2026-12-09

**Status: CLOSED — INCONCLUSIVE / NOT ADVANCED.** The fixed 30-return, weekly 64/64 long-short replication was executed on the pinned 256-contract survivor cohort. At 8 bp fees and 5 bp slippage per side, the 19-interval exploratory validation net additive return was -0.244572. Both legs lost net; funding drag was concentrated in the high-volatility short leg. The 95% block-bootstrap interval narrowly included zero, so do not generalize this as proof against the factor. Do not tune, reverse or reopen this experiment.

See [results](../experiments/20261210-low-volatility-premium/RESULTS.md), [closure](../experiments/20261210-low-volatility-premium/TASK_CLOSURE.md) and [machine-readable results](../experiments/20261210-low-volatility-premium/RESULTS.json). Ten deterministic invariant tests passed locally. The implementation and test files are [here](../mexc_low_volatility_premium.py) and [here](../test_mexc_low_volatility_premium.py). Source and historical-universe acceptance remain NOT_ESTABLISHED; the final 147 bars were not used.