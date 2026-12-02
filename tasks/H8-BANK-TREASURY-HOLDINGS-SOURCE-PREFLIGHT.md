# H.8 Bank Treasury/Agency Securities → Treasury Curve Source Preflight

**Candidate ID:** `QFR-2026-12-02-H8-BANK-TREASURY-HOLDINGS-YIELD-CURVE-VOL-01`  
**Status:** CLOSED — INCONCLUSIVE; hypothesis remains IDEA / NOT ADMITTED  
**Parent discovery task:** [Fresh Hypothesis and Data-Source Discovery](FRESH-HYPOTHESIS-DISCOVERY.md)  
**Difficulty:** LOW  
**Parent task start (UTC):** 2026-12-02T20:10:40Z  
**Maximum parent substantive cycles:** 2 (Cycle 1 discovery complete; this is the single Cycle 2 source screen)  
**Implementation deadline (UTC):** 2026-12-04T20:10:40Z  
**Final conclusion deadline (UTC):** 2026-12-04T20:10:40Z

## Candidate mechanism (not admitted)

A candidate question is whether weekly changes in the aggregate Treasury and agency securities holdings of U.S. commercial banks contain incremental information about the next five complete Treasury business sessions' cross-maturity par-yield realized variance, beyond recent realized variance in the same curve.

This is a bank-portfolio-demand / balance-sheet absorption mechanism. It is materially distinct from the repository's rejected H.4.1 reserve-supply → Treasury-curve-volatility study: H.4.1 measures central-bank reserve liabilities, while this candidate measures commercial-bank asset holdings. They remain related tests of Treasury liquidity/duration absorption; the relationship must be disclosed and multiplicity addressed in any future preregistration. The candidate is not a causal or trading claim.

No feature transform, target formula, model, sample split or empirical hypothesis is frozen in this source-only stage.

## Official sources and timing

### Feature candidate — Federal Reserve H.8 archived release pages

- Release page pattern: `https://www.federalreserve.gov/releases/h8/YYYYMMDD/`
- Candidate series: "Treasury and agency securities" within the "Selected Assets and Liabilities of Commercial Banks" table for all commercial banks.
- H.8 is weekly; the Federal Reserve says it is generally published at 4:15 p.m. Eastern on Friday, or Thursday when Friday is a federal holiday.
- The page is addressable by release date and carries the release date and original table. The H.8 estimate is based primarily on a voluntary, fluctuating FR 2644 panel supplemented by quarterly Call Reports; the Fed says reporting banks represent around 90% of U.S. commercial-bank assets.
- Historical panel changes, adjustments, definitions and revisions remain a material risk. Point samples do not prove every weekly release page is present or unchanged.
- Sample dates for this cycle: 2000-12-08, 2010-01-08, 2015-07-10, 2019-01-04, 2022-01-07, 2026-11-20 and 2026-11-27.

### Target candidate — U.S. Treasury daily par-yield curve

- Official XML endpoint: `https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml?data=daily_treasury_yield_curve&field_tdr_date_value=YYYY`
- The source documents daily availability from 1990 and publishes fixed-maturity par-yield rates.
- Source timing: rates are derived from indicative bid-side market quotations observed by the Federal Reserve Bank of New York at approximately 3:30 p.m. Eastern on business days. H.8 generally arrives after that day's curve observation, so every target window must begin on the next Treasury business day strictly after the H.8 release date.
- This preflight samples years 2010, 2019, 2025 and 2026 and checks 2Y/5Y/10Y rows, date uniqueness and daily sample counts.
- On 2021-12-06, Treasury changed its par-curve estimation method from quasi-cubic Hermite spline to monotone convex spline. Preserve this break in any future specification and do not silently pool methods.
- These are indicative curve estimates, not transaction prices or executable returns. The XML endpoint is a current historical feed; a historical first-publication/revision archive was not established in this screen.

## Cycle 1 shortlist disposition

1. **Selected:** H.8 bank Treasury/agency holdings → Treasury curve volatility. Weekly source is dated by release and provides a time-bound feature, and the target's 3:30 p.m. quote precedes the 4:15 p.m. H.8 release, creating a clean next-session alignment. A separate Kansas City Fed bulletin documents investor-composition shifts toward yield-sensitive domestic private investors and increased Treasury volatility; this supports plausibility, not novelty or a prediction result.
2. **Not selected:** Philadelphia Fed Survey of Professional Forecasters cross-sectional dispersion → Treasury curve volatility. D1/D2/D3 histories start 1968Q4, but the quarterly sample is much smaller; survey publication follows the deadline by roughly three days, individual forecast submission times are not available, exact true deadline/release dates before 1990Q2 are not known, and an errata record exists. It remains a possible later idea but is inferior for this bounded screen.
3. **Not selected:** Treasury investor-class auction allotment composition → subsequent yield/curve volatility. Treasury publishes these tables at 3:00 p.m.; coupon history begins in 2000 and bill history in 2001. This is too close to the closed Treasury auction-demand candidate and existing work on investor allocation/dealer price pressure; do not reopen or relabel that route.

## Cycle 2 — bounded runner preflight

Exact PR #15 command: `/qfr-preflight-h8-bank-treasury-holdings-source`  
Workflow: `.github/workflows/h8-bank-treasury-holdings-source-preflight.yml`

- Check seven date-addressed H.8 archive pages. Record status, byte count, SHA-256, ETag/Last-Modified/content type, exact release-date match, presence of the Treasury/agency security row, numeric-cell count and week-ending table header.
- Check four Treasury annual XML responses (2010, 2019, 2025 and 2026). Record status, byte count, hash, entry/date counts, first/last date, duplicate dates, and non-missing 2Y/5Y/10Y row counts.
- Keep response bodies in memory only. Persist a metadata-only manifest. Do not store raw page/XML content, bank-level values or daily yield values.
- Execution errors (network/parser/runtime errors) must set `execution_status=ERROR` and fail the workflow. A complete source screen with HTTP gaps or failed source gates is `execution_status=COMPLETED`, `source_acceptance=NOT_ACCEPTED`, and remains a successful workflow execution.

## Frozen disposition gates

Technical sampling passes only if:
- all seven H.8 pages return HTTP 200, match their requested release dates, include the Treasury/agency security row, expose the week-ending table schema and contain numeric series cells;
- all four Treasury annual feeds return HTTP 200, include the required 2Y/5Y/10Y fields, provide at least 200 complete curve days for each sampled year, have valid date ranges and zero duplicate dates;
- exact source SHA and checkout provenance match the dispatch inputs.

**Even if every sample passes, overall source acceptance remains NOT_ACCEPTED** until a full H.8 release-date index is enumerated and reconciled, historical release-page coverage is established across the full sample, H.8 revision/panel-change treatment is justified, Treasury historical target corrections/vintage policy is resolved, and intended use/retention terms are documented. The seven-page/four-year preflight is a point-sampled technical feasibility check, not full source acceptance.

## Stop conditions

- No more than this one Cycle 2 source screen. Do not retry unchanged URLs after two non-transient failures.
- Do not use current-vintage FRED as a substitute for H.8 dated releases.
- Do not infer the original publication time from file metadata alone.
- No model, preregistration, target construction, test-set access, empirical backtest, PnL, strategy ranking or trading decision.
- If any source gate fails, close the parent discovery task INCONCLUSIVE/INFEASIBLE with the exact missing evidence. Do not extend the deadline or admit the candidate to manufacture activity.


## Final disposition — 2026-12-02T20:41:00Z

**CLOSED — INCONCLUSIVE / SOURCE NOT ACCEPTED.** Exact-SHA runner [#46963503118](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46963503118) completed successfully, including deterministic tests, all bounded requests, summary publication, artifact creation and evidence persistence. Metadata-only manifest: [preflight.json](../reports/generated/h8-bank-treasury-holdings-source-preflight/46963503118/preflight.json).

### H.8 feature result

- 7/7 sampled release pages returned HTTP 200; all seven embedded release dates matched the requested dates.
- The parser found the newer “Treasury and agency securities” row in six samples (2010-01-08, 2015-07-10, 2019-01-04, 2022-01-07, 2026-11-20 and 2026-11-27).
- The 2000-12-08 page is a fixed-width ASCII release, not the later HTML table shape. The official page labels row 3 “U.S. government securities”; the parser captured zero HTML table rows. The difference in presentation and classification must be reconciled before treating the series as a single continuous feature.
- All selected H.8 release times and historical page coverage have not been comprehensively reconciled. The current H.8 estimates also use a fluctuating reporting panel and can be revised.

Feature source: NOT_ACCEPTED.

### Treasury target result

- The documented year-specific XML request was attempted for 2010, 2019, 2025 and 2026.
- All four returned HTTP 404 with zero response-body bytes. No 2Y/5Y/10Y curve rows could be parsed.
- Treasury's current [XML feed documentation](https://home.treasury.gov/treasury-daily-interest-rate-xml-feed) continues to describe the endpoint, its year parameter and data availability from 1990. The official [archive page](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rate-archives) lists downloadable decade CSVs for 1990–2023 and directs current-year data to the Daily Treasury Rates page. Those alternative CSV/TextView routes were identified after this run but were not runner-tested; do not represent them as verified.
- Historical Treasury target revision/version policy remains unknown, and the 2021-12-06 curve-methodology change remains a required structural break.

Target source: NOT_ACCEPTED.

### Hard close

Overall source acceptance remains NOT_ACCEPTED; candidate remains IDEA — NOT ADMITTED. This is source-feasibility INCONCLUSIVE, not a performance NO-GO. No hypothesis preregistration, model, backtest, holdout inspection, PnL, strategy ranking or trading decision is authorized under this candidate.

The discovery parent task has exhausted its two substantive cycles. Do not rerun this same URL set, extend the timebox, or relabel the old auction-demand/H.4.1 work. Any new attempt using official Treasury decade CSV archives must have a new task identity/timebox and must first resolve H.8 cross-era feature comparability, full H.8 release coverage, Treasury data-vintage/correction integrity and applicable terms. The one-off PR #15 command and workflow are retired; metadata-only evidence, source parser and deterministic tests remain for audit.
