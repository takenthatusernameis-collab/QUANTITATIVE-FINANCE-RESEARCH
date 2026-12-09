# Next-agent task — MEXC same-weekday cross-sectional seasonality replication

**Task ID:** `MEXC-SAME-WEEKDAY-SEASONALITY-2026-12-09`  
**Status:** PREPARED — NOT STARTED  
**Priority:** HIGH — literature-grounded candidate distinct from the rejected daily trend/lottery/pair families  
**Difficulty:** MEDIUM  
**Budget:** maximum 4 substantive cycles or 5 calendar days, whichever expires first  
**Mode:** offline historical replication; research-only; no strategy outcome calculation during discovery

## Objective

Test whether an asset's past returns on the same UTC weekday predict its next daily return cross-sectionally within the pinned 256-contract MEXC USDT-perpetual current-catalogue survivor cohort.

Closest replication: Long, Zaremba, Demir, Szczygielski and Vasenin (2020), *Seasonality in the Cross-Section of Cryptocurrency Returns*, which reports that average past same-weekday returns predict future cross-sectional performance: https://nrl.northumbria.ac.uk/id/eprint/43547/1/1-s2.0-S154461232030235X-main.pdf . This is a replication, not a novelty claim.

Counter-evidence must be discussed: Mueller (2024), *Revisiting seasonality in cryptocurrencies*, reports weak/non-robust return-seasonality evidence and wide intervals for cross-sectional weekday effects: https://ideas.repec.org/a/eee/finlet/v64y2024ics1544612324004598.html .

## Mandatory first actions

1. Reconcile exact latest `main` HEAD; read README, this task, institutional long/short policy, the discovery decision report, prior daily reversal/momentum/MAX/salience results and current data manifest.
2. Before any outcome calculation, record exact UTC start, MEDIUM difficulty rationale, four-cycle maximum, hard implementation/conclusion deadlines (no later than five calendar days after start), code/config hash plan and frozen acceptance rules.
3. Verify the pinned recovery artifact and input files using the existing shared loader. Expected values:
   - Recovery ZIP SHA-256: `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`
   - Coverage SHA-256: `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f`
   - Candle panel SHA-256: `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24`
   - Funding panel SHA-256: `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed`
   - Sorted 256-symbol cohort digest: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`
4. Do not make MEXC or other-venue network requests. Use only checked-in pinned inputs.

## Evidence boundary

- Fixed cohort: all 256 pinned symbols, no top-N, volume, market-cap, familiarity or performance filter.
- Common daily calendar: 731 bars, 2024-12-07 through 2026-12-07 UTC.
- Development: first 438 bars.
- Exploratory chronological validation: next 146 bars.
- Final 147 bars are permanently excluded from strategy outcome code; do not read them, summarize them or use them for candidate selection.
- The panel has prior repository exposure. Validation is exploratory, not pristine independent OOS.
- The cohort is current-catalogue survivor-biased. Historical listing/delisting completeness, source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`.

## Frozen signal proposal — pin exact indexing before outcomes

For symbol i at completed daily close t, define its weekday as the UTC weekday of the daily bar. Calculate the arithmetic mean of its **eight most recent completed close-to-close simple returns whose ending bars have the same UTC weekday as t**, including day t if it is that weekday:

`S(i,t) = mean(r(i,d) for the latest 8 eligible d <= t with weekday(d)=weekday(t))`.

All eight observations must exist and be finite. No forward fill, return clipping, winsorization, volatility scaling, alternative lookback, or weekday-specific parameter choice. The signal is formed only after close t is complete.

The implementer must explicitly prove that every selected return ends at or before t and that the first eligible signal uses eight historical same-weekday observations. No use of future or partial bars.

## Frozen portfolio and execution proposal

- At each eligible daily close t, rank all 256 symbols by S(i,t), ascending with deterministic ascending-symbol tie-break.
- Long the highest 51 signals and short the lowest 51 signals; equal dollar within each leg.
- Target 1.0x NAV long and 1.0x NAV short: 2.0x gross, zero initial dollar net. Do not describe this as beta/factor neutral.
- Signal at close t; enter/rebalance at next daily open t+1; close/rebalance at open t+2 (one open-to-open daily interval). Rebalance every eligible day; no overlapping positions or discretionary holding extension.
- If any member of the fixed 256-symbol cohort lacks a valid signal or required next-open price, fail closed for that date; do not silently drop/replace it.
- This is a high-turnover daily strategy candidate. Explicitly report turnover and cost burden; do not assume it is investable merely because OHLC prices exist.

## Accounting and cost rules

- Use signed notional for long and short price P&L. Add deterministic sign tests.
- Charge a full close plus full open for each daily rebalance. For a 2.0x gross long/short book, expected combined turnover is approximately 4.0x NAV per interval before membership changes; derive from actual weights and assert the accounting identity.
- Fee assumption: 8 bps per traded notional side.
- Slippage sensitivities: 0, 2.5, 5 and 10 bps per traded notional side.
- Charge entry, rebalance, exit and terminal-close turnover. Never apply only one-way turnover.
- Funding is realized P&L only for settlement events strictly inside the open interval: `entry_open < settleTime < exit_open`. Exclude events exactly at entry or exit. Positive rates debit longs and credit shorts. Use the existing daily-open notional proxy.
- `settleTime` is an event timestamp, not proof of publication availability. Funding must not be a predictor.
- Common funding coverage begins 2025-06-16 16:00 UTC. Report early development intervals as funding-incomplete/price-and-cost-only, not zero funding; separately report the fully funded development subset and validation.
- Report gross price P&L, realized funding, fees, slippage and net separately. Costs are assumptions, not verified historical fills or a current fee schedule.

## Baselines, diagnostics and inference

Report development and validation separately:
- primary high-same-weekday-minus-low-same-weekday long/short net and gross;
- high-signal long-only and low-signal short-only legs;
- 1x equal-weight daily-rebalanced cohort and passive equal-weight price-only HODL;
- additive NAV return, annualized arithmetic mean, annualized volatility, Sharpe, additive max drawdown, daily win rate and observation count;
- turnover, realized funding, fee/slippage drag, gross/net exposure, concentration and cohort-proxy beta;
- 0/2.5/5/10 bp slippage sensitivities;
- day-of-week descriptive counts only; **no weekday subgroup strategy selection or significance fishing**.

Use one predeclared uncertainty method appropriate for daily overlapping cross-sectional portfolios (e.g. HAC/Newey–West with a frozen lag and deterministic circular block bootstrap with a frozen block length/seed). Report confidence intervals and effect sizes. The validation has only 146 daily observations and about 20 observations per weekday; explicitly assess low power and return INCONCLUSIVE when uncertainty is material.

No parameter sweep, alternative lookback, top/bottom width, weighting, holding period, weekday subgroup, sign reversal or post-validation tuning.

## Required implementation and outputs

Use existing repository dependencies/patterns. No new package, workflow, dispatch bridge or framework.

Suggested paths:
- `research/mexc_same_weekday_seasonality.py`
- `tests/test_mexc_same_weekday_seasonality.py`
- `research/experiments/20261209-same-weekday-seasonality/RESULTS.md`
- `research/experiments/20261209-same-weekday-seasonality/RESULTS.json`
- `research/experiments/20261209-same-weekday-seasonality/DAILY_RESULTS.csv`

Deterministic tests must cover:
1. exact input hashes and 256-symbol digest;
2. eight prior same-weekday returns, correct UTC weekday and no look-ahead;
3. signal at close t, entry at open t+1, exit at open t+2;
4. deterministic top/bottom 51 and tie handling;
5. fixed-cohort fail-closed behavior;
6. signed long/short price P&L;
7. strict funding settlement entry/exit boundaries and sign;
8. entry/exit/terminal turnover and cost accounting;
9. final 147 bars are never read by outcome code;
10. byte-identical result regeneration.

## Decision standard

Return `ADVANCE`, `REJECT` or `INCONCLUSIVE`.

Advance only if validation net is positive at 5 bp slippage per side, directionally consistent with the fully funded development subset, not a single-leg or cohort-beta artifact, not inferior to the 1x equal-weight daily-rebalanced cohort without a clear risk-adjusted justification, and uncertainty is sufficiently bounded. Given high daily turnover and the short validation sample, INCONCLUSIVE is acceptable and likely if evidence is imprecise.

If the strategy fails the frozen criteria, close the task with its honest disposition. Do not lower gates or reopen any previously rejected/inconclusive signal.

## Boundaries

No new MEXC requests, alternate-venue data, future-data capture, paper/mock trading, live orders, capital deployment, credentials, new Actions workflow, schedule change or external automation modification. Do not alter source files, cohort membership or prior results.

## Handoff

Commit the reproducible implementation, tests, machine-readable outputs and concise report. Independently regenerate results byte-for-byte, run existing deterministic CI only if an authorized path already exists, and verify final `main` HEAD. Update the active queue and README operating-state section only if required. Record one next evidence-led question; do not automatically start a parameter variation.
