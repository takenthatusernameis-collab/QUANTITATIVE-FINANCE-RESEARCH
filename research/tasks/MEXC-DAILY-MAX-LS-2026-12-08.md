# Next-agent task — MEXC daily MAX cross-sectional long/short replication

**Task ID:** `MEXC-DAILY-MAX-LS-2026-12-08`  
**Status:** READY FOR NEXT AGENT  
**Priority:** HIGH — literature-grounded, materially distinct price-based cross-sectional mechanism  
**Difficulty:** MEDIUM  
**Budget:** maximum 4 substantive cycles or 5 calendar days, whichever expires first  
**Mode:** offline historical replication; research-only  
**Decision report:** [candidate discovery](../experiments/20261208-funding-carry-candidate-discovery/DECISION.md)

## Objective

Test whether the maximum daily return over the prior month (MAX), a lottery-demand/extreme-return characteristic, predicts subsequent returns across the pinned 256-contract MEXC USDT-perpetual current-catalogue survivor cohort.

The directional hypothesis is **high prior-month MAX predicts higher subsequent crypto-perpetual returns**, so the primary portfolio is long high-MAX and short low-MAX. This direction follows the closest daily crypto study (Ozdamar, Akdeniz and Sensoy, 2021), not the negative equity MAX result. This is a replication, not a novelty claim. Do not reverse the sign after seeing results.

## Literature rationale

- Bali, Cakici and Whitelaw (2011), *Maxing Out: Stocks as Lotteries and the Cross-Section of Expected Returns*, documents a negative MAX-return relation in equities: https://www.nber.org/papers/w14804.
- Ozdamar, Akdeniz and Sensoy (2021), *Lottery-like preferences and the MAX effect in the cryptocurrency market*, reports a positive relation between prior-month maximum daily return and expected cryptocurrency returns: https://doi.org/10.1186/s40854-021-00291-9.
- *Intraday lottery demands in cryptocurrency market* (2025) reports a negative relation at an hourly/intraday horizon, making daily-frequency replication especially important: https://doi.org/10.1108/SEF-07-2024-0461.

Do not claim the MAX effect is novel in crypto. The research question is whether the published daily crypto direction replicates on MEXC USDT-margined perpetuals after realized funding and conservative trading-cost assumptions.

## First actions and frozen timebox

1. Reconcile exact `main` HEAD and read the root README, the institutional long/short policy and this complete task.
2. Before any strategy outcome calculation, record in this task or a concise preregistration:
   - exact UTC implementation start timestamp;
   - MEDIUM difficulty rationale;
   - maximum four substantive cycles;
   - exact implementation deadline and final conclusion deadline, no later than five calendar days after start;
   - the source hashes, frozen cohort, sample split and acceptance criteria below.
3. Verify the pinned input hashes and exact sorted 256-symbol cohort using the existing shared input loader. Do not rely on a status label alone.
4. Use only checked-in data under `data/mexc/strategy_inputs/20261207-data-eligible-crypto-usdt-perps/`. No MEXC or other-venue network requests.

## Frozen input and evidence boundary

- Fixed cohort: all 256 symbols in the pinned source manifest; no named-symbol exclusions, top-N, volume, price, market-cap, familiarity or convenience filters.
- Expected candle panel SHA-256: `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24`.
- Expected funding panel SHA-256: `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed`.
- Sorted cohort digest: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`.
- Common daily calendar: 731 bars, 2024-12-07 through 2026-12-07.
- Development: first 438 bars.
- Hypothesis-specific chronological validation: next 146 bars.
- Do not read the final 147 bars for strategy outcomes. That segment was exposed in prior repository research and is not an untouched holdout.
- The underlying panel has extensive prior research exposure. Label the validation period **exploratory chronological validation**, not pristine independent OOS.
- The 256 instruments are current-catalogue survivors. Historical listing/delisting and complete-universe acceptance remain `NOT_ESTABLISHED`. Do not generalize to the complete historical MEXC universe.

## Frozen MAX signal and portfolio

For each symbol (i) at each weekly signal close (t), calculate:

[
MAX_{i,t}=max_{d=t-29,ldots,t}left(rac{C_{i,d}}{C_{i,d-1}}-1ight)
]

Use the 30 completed daily close-to-close simple returns ending at signal day (t). No future observations, forward filling or return clipping.

- Rank all 256 eligible contracts by MAX ascending.
- Long the top 51 (highest MAX); short the bottom 51 (lowest MAX).
- Use equal dollar weights within each leg.
- Target 1.0x NAV long and 1.0x NAV short: 2.0x gross and zero initial dollar net.
- Use deterministic ascending-symbol tie-breaks.
- Rebalance every seven daily bars.
- No parameter sweep, alternate MAX window, top-N, quantile-width, weighting scheme, holding period or sign reversal.
- If any instrument is invalid at a signal date, document the exact source/data cause. Do not silently drop it and substitute another instrument; the fixed-cohort rebalance is unavailable unless all 256 observations pass.

## Execution timing and accounting

- Signal is formed at daily close (t); enter/rebalance at next daily open (t+1).
- Hold until the next weekly rebalance at open (t+8), i.e. seven open-to-open intervals.
- Use signed position notional for price P&L. Add deterministic tests for long and short sign handling.
- Attribute funding only to actual settlement events strictly inside an open-position interval. Positive funding means longs pay shorts; negative funding reverses the cash flow. Apply the rate to signed notional using the existing documented daily-open notional proxy.
- Funding `settleTime` is an event timestamp, not proof of publication/availability. Funding is **not a predictor** in this task; it is only a realized P&L cash flow after settlement.
- Fee assumption: 8 bps per traded notional side. It is an assumption, not a verified historical fee schedule.
- Slippage sensitivities: 0, 2.5, 5 and 10 bps per traded notional side.
- Charge actual entry, exit, rebalance and terminal-close turnover. Do not charge only one-way turnover or omit final close.
- Report gross price return, realized funding, fees, slippage and net return separately. Do not imply that historical spreads, depth, fills, market impact, borrow or liquidation paths are observed.

## Baselines, diagnostics and inference

For development and validation, report:
- primary high-MAX-minus-low-MAX long/short net and gross returns;
- high-MAX long-only and low-MAX short-only leg results;
- 1x equal-weight weekly-rebalanced cohort benchmark and passive equal-weight cohort HODL;
- cumulative and annualized arithmetic return, annualized volatility, Sharpe, additive NAV maximum drawdown, weekly win rate and observation count;
- turnover, realized funding, fee/slippage drag, gross/net exposure, concentration and cohort-proxy beta;
- 0/2.5/5/10 bp slippage sensitivity;
- development versus validation consistency and descriptive regime breakdowns only if defined without outcome-driven subgroup selection.

Use one predeclared weekly-return uncertainty method (for example HAC/Newey–West with lag 2 and a deterministic circular block bootstrap with block length 2 and 5,000 replications). Report effect sizes and confidence intervals, not only p-values. The validation segment contains only about 20 weekly observations; acknowledge low power and return `INCONCLUSIVE` when uncertainty is material. No multiple-testing adjustment is needed for an unexpanded single primary hypothesis; if additional primary hypotheses are introduced, stop and preregister a new task instead of silently expanding this one.

## Required implementation and outputs

Use existing repository dependencies and patterns; no new package, workflow, dispatch bridge or framework.

Suggested paths:
- `research/mexc_daily_max_ls.py`
- `tests/test_mexc_daily_max_ls.py`
- `research/experiments/20261208-daily-max-ls/RESULTS.md`
- `research/experiments/20261208-daily-max-ls/RESULTS.json`
- `research/experiments/20261208-daily-max-ls/WEEKLY_RESULTS.csv`

Tests must cover:
1. exact input panel hashes and 256-symbol cohort digest;
2. MAX uses only the prior 30 completed returns and includes no future bar;
3. signal at close (t), entry at open (t+1), exit at open (t+8);
4. deterministic top/bottom 51 selection and tie handling;
5. fixed cohort fail-closed behavior on invalid observations;
6. signed long/short price P&L;
7. funding cash-flow sign and settlement-boundary inclusion/exclusion;
8. entry, rebalance, exit and terminal-close turnover/costs;
9. final 147 bars are never read by the strategy outcome engine;
10. byte-identical result regeneration.

## Decision standard

Report `ADVANCE`, `REJECT` or `INCONCLUSIVE`.

Advance only if:
- validation net return is positive at the 5 bp/side base case;
- the long/short spread is not merely a disguised long-only market beta or a single-leg artifact;
- the validation result is directionally consistent with development;
- it is not inferior to the 1x equal-weight rebalanced cohort benchmark without a clearly stated risk-adjusted justification;
- uncertainty is sufficiently bounded and cost sensitivity is not fragile.

A negative or inconclusive result is acceptable. Do not lower gates, tune the signal, change the sample, inspect the excluded final 147 bars, or reverse the portfolio direction to obtain a pass.

## Boundaries

No new MEXC requests, alternate-venue data, future-data capture, paper/mock trading, live orders, capital deployment, credentials, new Actions workflow, scheduler change, external automation change or strategy deployment. Do not change the separate ChatGPT/app wake-up automation.

## Handoff

Commit the reproducible implementation, tests, machine-readable outputs and concise report. Update the hypothesis registry if one exists and the active queue/README only as required by the repository's operating contract. Record the exact terminal disposition and one next evidence-led question. Do not automatically start another parameter variation.


## Independent prior-study audit addendum — 2026-12-08

The independent audit of the earlier 50-day trend/HODL screen found that its generic funding interval helper assigns settlement events exactly at the right-hand daily open to the preceding interval. That is not the strict-open interval required by this task. Do not copy that endpoint convention. For every funding event, include it only when `entry_open_timestamp < settleTime < exit_open_timestamp`. Events exactly at entry or exit are excluded. Add deterministic tests for both boundaries, an interior event, and events outside the interval. Keep the existing daily-open notional proxy and explicitly retain the limitation that settleTime is not publication/availability time. See [the independent audit](../experiments/20261207-data-eligible-crypto-usdt-perps/INDEPENDENT_AUDIT.md) for the quantified counterexample.


## Execution timebox record — 2026-12-09

- Exact UTC implementation start: 2026-12-09T00:36:00Z.
- Difficulty: MEDIUM, unchanged from admission.
- Maximum substantive cycles: 4.
- Implementation deadline: 2026-12-13T00:36:00Z.
- Final conclusion deadline: 2026-12-14T00:36:00Z (five calendar days after start).
- Frozen source cohort, input hashes, sample split, signal, portfolio, accounting, costs and decision standard remain exactly as specified above. No strategy outcome was calculated before this record was committed.


## Completion — 2026-12-09

**Disposition: INCONCLUSIVE; no promotion.** The offline replication and core deterministic checks are complete. Full findings are in [RESULTS.md](../experiments/20261208-daily-max-ls/RESULTS.md) and [RESULTS.json](../experiments/20261208-daily-max-ls/RESULTS.json).

- Pinned recovery ZIP, all 256 selected raw candle/funding member hashes, cohort digest, and rebuilt compact candle/funding panel hashes matched exactly.
- 58 development and 20 exploratory validation weekly intervals were evaluated. The final 147 bars were not read by the outcome engine.
- At 5 bp slippage per side, development net was -0.599790 initial-NAV units; validation net was +0.006407. Validation HAC lag-2 p=0.9618; bootstrap 95% CI for mean weekly net [-0.011823, +0.014642].
- Validation long leg net -0.169272; short leg net +0.175679. The small combined result is not a robust two-sided edge and does not pass the frozen advance criteria.
- Seven core invariant groups passed locally. Reusable core functions and tests are committed at `research/mexc_daily_max_ls.py` and `research/test_mexc_daily_max_ls.py`.
- Source and historical-universe acceptance remain NOT_ESTABLISHED. No paper simulation, live trading, capital deployment, new MEXC request or external schedule change occurred.

The next task is [MEXC-FRESH-CANDIDATE-DISCOVERY-2026-12-09](MEXC-FRESH-CANDIDATE-DISCOVERY-2026-12-09.md), tracked in [issue #61](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/61). Do not reopen MAX or use the excluded final segment.
