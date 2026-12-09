# MEXC cross-sectional low-volatility premium — results

**Disposition: INCONCLUSIVE — not advanced.** This is a fixed-rule literature replication on the pinned 256-contract MEXC USDT-perpetual current-catalogue survivor cohort, not a novelty claim or a complete-universe result.

## Source gate and reproducibility

- Recovery artifact: run `47902763003`, artifact `16097339015`; ZIP SHA-256 `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`.
- Coverage SHA-256 `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f`.
- Catalogue snapshot SHA-256 `8b6aee4664dcf624119e179942233de3975dad40b55e62af5b0784a22c17ac50`; raw contract detail SHA-256 `53ad457038f46ef703fd1dbcb0f327ac342645cd59233d839ae688c29b257f51`.
- Exact 256-symbol digest `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`.
- Compact candle panel: 347,594 rows, SHA-256 `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24`.
- Compact funding panel: 679,301 rows, SHA-256 `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed`.
- Selected raw member hashes, row counts, UTC timestamps, OHLC/funding values and exact cohort membership were checked while rebuilding the compact panels from the pinned recovery artifact. Both compact-panel hashes and the exact cohort digest matched.
- The repository shared-loader source was reviewed, but the runtime had no checked-out repository tree. The deterministic selection/build validation was independently mirrored from the committed builder and the compact-panel hashes matched; this is a procedural deviation from importing the shared loader directly.

The panel covers 731 daily bars from 2024-12-07 through 2026-12-07. The strategy outcome matrix was truncated at index 583 (2026-07-13); indices 584–730 were not passed to signal, portfolio or outcome calculations. Validation is prior-repository-exposed and exploratory, not pristine OOS. Source acceptance and historical-universe acceptance remain **NOT_ESTABLISHED**; the cohort is current-catalogue survivor-biased.

## Frozen method

- At close `t), compute sample standard deviation (`ddof=1`) of exactly 30 completed close-to-close log returns ending at `t`.
- Rank all 256; long the lowest-volatility 64 and short the highest-volatility 64, equal dollar weights `+1/64` and `-1/64`; 2.0x gross, zero initial dollar net.
- Signal at close `t`, enter at open `t+1`, exit/rebalance at open `t+8`; weekly rebalance anchored at `t=30`, then every 7 bars.
- Development: 58 weekly intervals (`t=30..429)); fully funded development: 35 (`t=191..429`, first entry index 192); exploratory validation: 19 (`t=443..569`, last exit index 577).
- Funding is realized P&L only, strictly `entry_open < settleTime < exit_open`; positive rates debit longs and credit shorts. Use the daily-open notional proxy. Publication availability is not supplied.
- Full close/re-open turnover: 2x at initial entry, 4x at each weekly rebalance, 2x at terminal close; mean 4.0x per LS interval. Fee assumption 8 bp per traded notional side; slippage sensitivities 0, 2.5, 5 and 10 bp per side.
- Additive initial-NAV accounting. No historical fills, spread/depth, market impact, borrow, margin or liquidation model.

## Results at 5 bp slippage per side

| Metric | Development (price/cost only) | Fully funded development | Validation |
|---|---:|---:|---:|
| Intervals | 58 | 35 | 19 |
| Price P&L | +0.363311 | +0.380430 | -0.089631 |
| Realized funding | excluded | -0.075712 | -0.056141 |
| Fees | -0.185600 | -0.112000 | -0.060800 |
| Slippage | -0.116000 | -0.070000 | -0.038000 |
| **Net additive return** | **+0.061711** | **+0.122718** | **-0.244572** |
| Annualized arithmetic mean | +5.55% | +18.29% | -67.17% |
| Annualized volatility | 41.09% | 24.55% | 26.14% |
| Sharpe (rf=0) | 0.135 | 0.745 | -2.569 |
| Additive NAV max drawdown | -41.59% | -12.33% | -26.99% |
| Weekly win rate | 67.24% | 65.71% | 47.37% |

Validation HAC/Newey–West lag-2 t-statistic is `-2.067` (normal-approximation two-sided p `0.0387`). The 5,000-replication circular block bootstrap (length 2, seed `20261210`) gives a 95% CI for mean weekly net return of `[-0.027081, +0.000672]`, narrowly including zero. With only 19 validation intervals, this does not establish a robust negative effect; it does not support the preregistered positive edge.

### Leg attribution

| Validation leg | Price | Funding | Fees | Slippage | Net |
|---|---:|---:|---:|---:|---:|
| Low-volatility long 64 | -0.086152 | +0.035356 | -0.030400 | -0.019000 | **-0.100196** |
| High-volatility short 64 | -0.003479 | -0.091497 | -0.030400 | -0.019000 | **-0.144376** |

Both legs are net-negative in validation. The high-volatility short is especially hurt by funding: its price contribution is near flat while funding is materially negative. Across 81,868 validation funding cash-flow events, net funding was `-0.056141` (long `+0.035356`, short `-0.091497`). Of 41,347 negative cash-flow events, the largest 1% by absolute amount accounted for 42.6% of total negative funding cash flows; the largest 5% accounted for 64.8%. Funding drag is concentrated on the short leg and is heavy-tailed.

In fully funded development, combined LS net was positive `+0.122718`, but the low-vol long leg was negative `-0.433193` and the high-vol short leg positive `+0.555911`: the apparent combined gain came from the opposite of the hypothesized low-volatility premium. Validation reverses and both legs lose.

### Benchmarks and exposures

- Validation 1x equal-weight daily-rebalanced cohort: `-0.293854` net, Sharpe `-1.363`, mean turnover 14x per 7-day block. LS is less negative in total but has worse Sharpe; this is not a defensible risk-adjusted improvement.
- Validation passive equal-weight price-only HODL: `-0.073709` (no funding or trading-cost charge; not directly cost-comparable).
- LS mean gross/net dollar exposure: 2.0x / 0.0x; 128 holdings; maximum absolute single-name weight 1.5625%.
- Validation beta/correlation to the net equal-weight cohort proxy: `-0.190 / -0.430`. Equal-dollar neutrality is not beta neutrality.

### Slippage sensitivity — LS validation

| Slippage per traded side | Net additive return |
|---:|---:|
| 0 bp | -0.206572 |
| 2.5 bp | -0.225572 |
| 5 bp | -0.244572 |
| 10 bp | -0.282572 |

Validation is negative even with zero slippage because price P&L and realized funding are already negative.

## Literature context and novelty

This is a replication, not a novel factor claim. Kaya and Mostowfi (2022), [“Low-volatility strategies for highly liquid cryptocurrencies”](https://doi.org/10.1016/j.frl.2021.102422), already study volatility-sorted long/short crypto portfolios, multiple lookbacks/holding periods and transaction costs. Pyo and Jang (2026), [“Revisiting the low-volatility anomaly in cryptocurrency markets”](https://ideas.repec.org/a/eee/finlet/v97y2026ics1544612326003818.html), report a post-2017 low-volatility premium across several windows. Liu (1 December 2026), [“What Funding Does to Crypto Factor Returns: Evidence from Perpetual Futures”](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7736138), reports that funding can materially erode perpetual-futures low-volatility returns, especially through the short leg. The MEXC test's short-leg funding drag is consistent with that documented mechanism, not evidence of novelty.

## Decision

**INCONCLUSIVE — NOT ADVANCED.** The preregistered positive low-volatility premium does not replicate in this sample: validation is negative at every slippage scenario, both legs are net-negative, fully funded development is directionally inconsistent at the leg level, and the portfolio has no risk-adjusted advantage over the daily equal-weight benchmark. The bootstrap interval narrowly overlaps zero and the validation has only 19 observations, so do not overstate this as proof of a universal negative low-volatility effect. Do not tune, reverse, change the window or reopen this experiment identity.

## Reproducibility and process notes

- Ten deterministic invariant tests passed locally against the independently mirrored execution harness: input hashes/cohort, 30-return sample-volatility definition, weekly timing, tie handling/fail-closed behavior, signed price/funding cash flows, strict settlement boundaries, turnover arithmetic, final-segment exclusion and byte-identical result regeneration. The committed 11-test suite and committed implementation were not executed by GitHub Actions in this run; no push-triggered workflow run was returned, so their CI status is unverified.
- Results JSON and validation weekly CSV regenerated byte-for-byte on repeated runs. Their SHA-256 values are in `SOURCE_MANIFEST.json`.
- The preregistration timestamp and frozen rules were recorded before outcome calculation. The implementation hash itself was not captured in that pre-outcome record; the final code hash is recorded after execution. This is a procedural limitation, not a change to the frozen signal or sample.
- No new MEXC requests, other-venue data, paper/mock trading, live orders, capital deployment, future-data capture, workflow creation or external automation changes occurred.
