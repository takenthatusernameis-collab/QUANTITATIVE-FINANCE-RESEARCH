# Next-agent task — MEXC cross-sectional funding-carry persistence

**Task ID:** `MEXC-FUNDING-CARRY-PERSISTENCE-2026-12-08`  
**Status:** READY FOR NEXT AGENT  
**Priority:** NORMAL — distinct perpetual-funding mechanism  
**Difficulty:** MEDIUM  
**Timebox:** 4 substantive cycles; 5 calendar days maximum  
**Mode:** offline historical replication; research-only  
**Live trading, paper/mock trading and capital deployment:** prohibited

## Objective

Test whether cross-sectional differences in recently settled MEXC perpetual funding persist into the next holding interval, and whether a frozen long-low-trailing-funding / short-high-trailing-funding portfolio earns positive total return after explicit funding, fee and slippage attribution.

This is a replication of an established funding-carry mechanism on a single MEXC cohort, not a novelty claim. Separate the primary funding-persistence result from the secondary price-return and portfolio-P&L diagnostics. Do not claim that funding is a price-alpha signal merely because a portfolio collects funding.

## First actions and reconciliation

1. Read the current README, institutional long/short policy, MEXC data-workflow skill, this task and the completed funding-related/long-short results.
2. Fetch the exact latest `main` HEAD. The discovery report's SHA is a reference, not permission to overwrite later work.
3. Reconcile all current tasks and experiments. Do not duplicate or reopen momentum, reversal, BAB, salience, Amihud, pairs, breadth, dispersion, downside-shock or volatility-compression studies.
4. Use only the already committed input directory:
   `data/mexc/strategy_inputs/20261207-data-eligible-crypto-usdt-perps/`
5. Verify before analysis:
   - source manifest SHA-256: `f481853abf61364959b835c7ea42c8d69760b1f1b5d137e2ee532b7088ce7c5f`;
   - candle panel SHA-256: `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24`;
   - funding panel SHA-256: `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed`;
   - 256-symbol cohort digest and all 256 funding/candle membership records using the shared hash-verifying loader;
   - exact UTC timestamps, monotonicity, uniqueness, finite rates, funding row counts and event coverage.
6. Expected pinned data: 256 symbols, 731 daily candle bars from 2024-12-07 through 2026-12-07, 347,594 candle rows and 679,301 funding rows. Common funding settlements begin 2025-06-16T16:00:00Z and end 2026-12-07T16:00:00Z. Verify rather than trust these expected values.
7. This is a fixed current-catalogue survivor cohort, not a historically representative MEXC universe. Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`.

## Frozen hypothesis and information timing

**Hypothesis:** Contracts with lower cumulative settled funding over the preceding seven days will continue to have lower funding payments over the next seven-day holding interval than contracts with higher prior funding. A long-low / short-high funding portfolio should therefore earn a positive funding component, before considering relative-price changes and execution costs.

No other signal, horizon, lookback, portfolio width, weighting scheme or parameter grid may be added after outcome inspection.

### Signal and schedule

- Use the common daily candle calendar and weekly rebalance schedule.
- Signal is formed from completed daily bar close (t); enter at the next daily open (t+1); exit/rebalance at daily open (t+8), giving seven open-to-open intervals.
- At each entry timestamp (T), for each symbol calculate:
  `trailing_funding_7d[i,T] = sum(fundingRate[i,e] for T-7 days < settleTime[i,e] < T)`.
- Use only funding settlements strictly before (T). A settlement event is a realized cashflow only after its settlement timestamp; do not assume the rate was available before settlement. The endpoint does not provide a separate funding publication/availability timestamp.
- Require a complete seven-day lookback window for every one of the 256 symbols. If any symbol lacks the required observations or has a source-quality failure, retain an explicit invalid event and fail closed for that event; do not shrink the cohort, impute funding, forward-fill, or silently drop a symbol.
- Begin only when the full seven-day lookback is covered by the pinned common funding-history start. The first eligible signal is daily-calendar index 198 (2025-06-23 completed close), with entry at index 199 (2025-06-24T00:00:00Z); anchor subsequent signals every seven daily bars from that point and do not restart the cadence at the split. Preserve the first-438-bar development / next-146-bar exploratory-validation boundaries and do not read the final 147 daily bars reserved from earlier outcome analyses. Include a development event only when its exit is no later than open index 438; include a validation event only when its entry is at or after open index 438 and its exit is no later than open index 584. Discard boundary-crossing intervals without shifting the schedule.
- Keep a complete scheduled-event ledger including invalid reasons, entry/exit timestamps, lookback event counts and per-symbol source coverage.

### Portfolio construction — fixed

- Rank all 256 symbols by trailing seven-day cumulative settled funding, ascending, with deterministic symbol-ascending tie-breaking.
- Long the 64 lowest-trailing-funding contracts and short the 64 highest-trailing-funding contracts.
- Equal-dollar weights within each leg; 1.0x long notional and 1.0x short notional; 2.0x gross and zero dollar net at entry. Do not call this beta-neutral.
- The intended economic direction is long low funding / short high funding. For a signed position, realized funding cashflow is `-signed_position_notional * fundingRate`: positive rates debit longs and credit shorts; negative rates credit longs and debit shorts.
- Do not use any signal from a settlement occurring at or after entry.

## Primary outcome and secondary portfolio accounting

### Primary funding-persistence diagnostic

For each valid weekly event, calculate:
1. the cross-sectional Spearman rank correlation between trailing seven-day cumulative funding at entry and next seven-day cumulative funding during the holding interval;
2. the mean next-interval funding sum for the prior-funding bottom 64 and top 64;
3. the short-high minus long-low funding spread, with the expected portfolio funding cashflow sign made explicit;
4. the event-level funding-only return of the fixed portfolio.

Report development, validation and combined descriptive summaries separately. Do not treat the number of symbols as independent time observations; the independent time-series unit is the weekly event. Use a chronological event-level uncertainty estimate (Newey–West/HAC lag 2 and a deterministic circular block bootstrap, block length 2 events, 5,000 replications, fixed seed `20261212`) where estimable. Intervals are descriptive; no tuning or promotion based on them.

### Secondary total-return diagnostic

- Price return: use the exact open-to-open holding interval from MEXC daily candles.
- Funding P&L: include only settlement events strictly inside the open-position interval; use daily-open notional as a disclosed proxy when intraday position marks are unavailable.
- Fees: 8 bps per traded notional side; slippage scenarios: 0, 2.5, 5 and 10 bps per side. These are assumptions, not verified historical fills or a current MEXC fee schedule.
- Charge entry, rebalance and terminal-close turnover consistently. Do not omit terminal-close costs.
- Report long-only low-funding and short-only high-funding legs, combined portfolio, price contribution, funding contribution, fees, slippage, gross/net exposure, turnover, additive initial-NAV return, volatility, Sharpe, drawdown and weekly win rate.
- Compare with the 1x equal-weight weekly-rebalanced cohort and passive equal-weight price-only HODL over identical intervals.
- Funding-only carry and total portfolio P&L must remain separate. A positive funding component can coexist with negative total returns because of adverse price movement.

## Validation and interpretation

- Development: first 438 daily bars, subject to complete funding lookback and no boundary-crossing holding interval.
- Exploratory validation: next 146 daily bars, subject to complete lookback and no boundary-crossing holding interval.
- Do not read the final 147 bars. They are outside this task's outcome window.
- The underlying panel and adjacent hypotheses have prior repository exposure. Validation is hypothesis-specific exploratory evidence, not pristine untouched OOS or independent confirmation.
- Use the same frozen specification in both periods. Do not fit thresholds or portfolio construction on development and tune on validation.
- Report the effective number of weekly events in each segment and the impact of missing/invalid events. If validation is too small to support meaningful inference, say so.
- Distinguish funding persistence, funding-only carry, price prediction and executable strategy performance. No causal claim.
- MEXC funding timestamps establish settlement events, not publication time. This design uses only already settled events before entry and therefore does not need to infer publication timing.

## Tests and implementation

Add focused deterministic tests for:
1. trailing seven-day funding window boundaries and strict exclusion of settlement at/after entry;
2. cumulative funding comparability across different event frequencies;
3. exact long-low / short-high rank ordering and deterministic tie handling;
4. complete 256-symbol cohort enforcement and invalid-event retention;
5. funding cashflow sign for positive and negative rates on long and short legs;
6. exact open-to-open entry/exit timing and no boundary-crossing intervals;
7. funding P&L event inclusion strictly inside holding intervals;
8. entry, rebalance and terminal-close turnover/cost accounting;
9. HAC/bootstrap determinism and chronological event handling;
10. byte-for-byte result regeneration.

Create a concise preregistration before computing any forward funding or price outcomes. Produce `PREREGISTRATION.json`, `RESULTS.json`, `RESULTS.md`, `EVENT_RESULTS.csv` and `WEEKLY_PORTFOLIO_RESULTS.csv` only if the latter adds clear leg/cost attribution. Include code/data hashes, dates, event counts, invalid reasons, development/validation summaries, uncertainty, costs and limitations.

Use the lightest deterministic test path; do not add a new recurring workflow. Run the frozen study once after tests pass. Repair genuine implementation defects without weakening tests. Commit inspectable source, tests and results to `main` using fast-forward/rebase-safe persistence. Independently regenerate outputs byte-for-byte and verify the exact final `main` HEAD.

## Boundaries

- No new MEXC requests, Actions workflows, dispatch bridges, future-data capture or other-venue substitutions.
- No paper/mock trading, forward simulation, live orders, capital deployment, credentials or account endpoints.
- No additional signal horizons, lookbacks, portfolio widths, subgroups or parameter searches.
- No use of the final 147-bar segment.
- No arbitrary asset exclusions or performance-based cohort selection. This task's 256-symbol scope is solely the already pinned input panel; it does not authorize or imply crypto-only scope for future MEXC research. Future tasks must consider other MEXC asset/product categories when the relevant native data is available and separately authorized.
- Do not modify previous experiment definitions/results or the separate ChatGPT/app wake-up schedule, prompts, connected services, permissions or secrets.
- Keep source acceptance and historical-universe acceptance `NOT_ESTABLISHED` unless new, independently adequate evidence justifies changing them.

## Handoff

Report exact audited commit, CI/test results, input hashes, scheduled/valid/invalid event counts, event-level funding rank IC, bottom/top next-period funding sums, funding-only carry, long/short price and funding attribution, total net returns by cost scenario, benchmark comparisons, uncertainty intervals and all limitations. Then prepare one distinct next MEXC research question only after checking novelty, source feasibility and the current full MEXC product universe; do not automatically start it.
