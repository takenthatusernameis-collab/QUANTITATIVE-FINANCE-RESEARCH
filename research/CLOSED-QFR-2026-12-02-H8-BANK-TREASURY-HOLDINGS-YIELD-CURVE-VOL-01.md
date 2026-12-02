# Closed Candidate — H.8 Bank Treasury/Agency Holdings → Treasury Curve Volatility

**ID:** QFR-2026-12-02-H8-BANK-TREASURY-HOLDINGS-YIELD-CURVE-VOL-01  
**Closed:** 2026-12-02T20:41:00Z  
**Disposition:** INCONCLUSIVE — FEATURE AND TARGET SOURCES NOT ACCEPTED  
**Hypothesis:** IDEA — NOT ADMITTED  
**Source-screen cycles:** 1/1 bounded Cycle 2 execution within the parent two-cycle discovery task  
**Model/backtest:** NOT RUN

## Candidate question

Weekly changes in aggregate commercial-bank Treasury/agency or successor government-securities holdings might contain incremental information about the next five complete Treasury business sessions' cross-maturity par-yield realized variance beyond recent target volatility. The mechanism is commercial-bank asset allocation and duration absorption, not central-bank reserve supply. It remains related to the rejected H.4.1 reserve-supply → Treasury curve-volatility experiment and would require multiplicity treatment in any later, separately admitted study.

## Exact-SHA source evidence

The exact-SHA runner [#46963503118](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46963503118) completed successfully against source commit 1d0379b38d0ff233611c54af881c45f204497260. Both workflow jobs succeeded; dedicated deterministic tests passed; the metadata-only manifest was persisted at [preflight.json](../reports/generated/h8-bank-treasury-holdings-source-preflight/46963503118/preflight.json).

### Federal Reserve H.8 feature screen

Seven dated pages from 2000–2026 returned HTTP 200 and all seven embedded release dates matched the requested paths. The newer “Treasury and agency securities” row was parsed in six samples (2010-01-08, 2015-07-10, 2019-01-04, 2022-01-07, 2026-11-20 and 2026-11-27).

The 2000-12-08 release is a fixed-width ASCII page rather than the later HTML table structure. Its official text shows row 3 as “U.S. government securities”; the parser's HTML-table row count is zero for this page. The naming, format and possible classification transition must be reconciled before the earlier series can be joined to the later Treasury/agency series. The sample did not validate all weekly releases, original snapshots across all dates, or the H.8 panel's historical revisions and composition adjustments.

Feature source: NOT_ACCEPTED.

### U.S. Treasury target screen

Four year-specific XML requests were sent for 2010, 2019, 2025 and 2026 using the URL structure currently described by Treasury. All four returned HTTP 404 with empty response bodies. No 2Y, 5Y or 10Y observations were parsed; target coverage and quality gates failed.

Treasury's current [XML feed documentation](https://home.treasury.gov/treasury-daily-interest-rate-xml-feed) still describes the year-specific endpoint and par-yield history from 1990. Its [archive page](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rate-archives) lists decade CSV files for 1990–2023 and a current-year rates page. This alternate route was identified after the runner execution and has **not** been tested from the runner. It is a possible distinct future source architecture, not evidence that the target source passed. The Treasury curve methodology changed on 2021-12-06; historical target correction/version policy also remains unresolved.

Target source: NOT_ACCEPTED.

## Final disposition

Overall source acceptance remains NOT_ACCEPTED; the candidate remains IDEA — NOT ADMITTED. The correct disposition is **INCONCLUSIVE source feasibility**, not a forecast-performance NO-GO. No preregistration, feature/target construction, model, backtest, holdout inspection, PnL, strategy ranking or trading decision was made.

Do not retry the same XML URL set, extend the two-cycle parent timebox, or reopen the old Treasury auction-demand or H.4.1 hypothesis under a new label. An alternative Treasury decade-CSV target screen would require a **new candidate identity and timebox**, a reproducible exact-SHA runner, full H.8 date/definition reconciliation, Treasury target revision/vintage review and applicable use-term review. The one-off PR #15 command and workflow were retired; source parser, deterministic tests and metadata-only evidence remain for audit.

The 2026-12-02 daily real-data backtest minimum was already met by [CFTC TFF breadth/VIX run #46780148747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148747), whose frozen result was rejected. This source screen was not a backtest.
