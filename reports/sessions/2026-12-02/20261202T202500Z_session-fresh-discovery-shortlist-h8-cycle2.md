# Fresh hypothesis discovery — shortlist and H.8 Cycle 2 selection

**Session timestamp (UTC):** 2026-12-02T20:25:00Z  
**Mainline before this change:** `c99a81415c6f9ea37695b94605c5239da9e2e84c`  
**Parent discovery task:** [FRESH-HYPOTHESIS-DISCOVERY](../../tasks/FRESH-HYPOTHESIS-DISCOVERY.md)  
**Daily backtest KPI:** already satisfied by [CFTC TFF run #46780148747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148747); no duplicate backtest was started.

## Cycle 1 outcome

Three candidates were screened and compared:

1. H.8 weekly commercial-bank Treasury/agency securities holdings → next-five-session Treasury par-yield realized variance. Selected for the only Cycle 2 source screen. Official dated H.8 release pages preserve a release date and the Treasury/agency holdings line; the release schedule is typically 4:15 p.m. ET. Treasury curve inputs are indicative bid-side quotations at approximately 3:30 p.m. ET, so the target must start next business day. This is a bank asset-demand/portfolio-capacity mechanism, distinct from central-bank reserve supply; it is related to the rejected H.4.1 → Treasury curve-volatility family and must be treated as such. Kansas City Fed's 2025 bulletin discusses greater yield-sensitivity of domestic private investors and higher volatility, making the broad mechanism plausible but not novel by itself.
2. SPF cross-sectional forecast dispersion → Treasury curve volatility. Not selected: long history since 1968Q4 but only quarterly observations; survey publication follows deadline by about three days; individual submission timestamps unavailable; exact true dates pre-1990Q2 not known; errata exists.
3. Treasury investor-class auction allotment mix → yield/curve volatility. Not selected because it is too close to the closed Treasury auction-demand candidate and contemporaneous work on auction allocation/dealer price pressure.

## Cycle 2 selection

H.8 was chosen because it has a genuinely archived dated release route and a time-alignment rule with the market target. The detailed exact-SHA source task is [H8-BANK-TREASURY-HOLDINGS-SOURCE-PREFLIGHT.md](../../tasks/H8-BANK-TREASURY-HOLDINGS-SOURCE-PREFLIGHT.md).

The new preflight checks seven H.8 release dates from 2000–2026 and Treasury daily par-yield XML for 2010, 2019, 2025 and 2026. It stores metadata only; no raw response bodies, bank values or yield observations. Technical sample success does not equal source acceptance: full release calendar coverage, historical revisions, Treasury target version history and data-use terms remain gates.

## Research and operational safeguards

- No hypothesis is admitted; no preregistration, model, target construction, backtest, holdout inspection, PnL, ranking or trading action is authorized.
- The related rejected H.4.1 reserve-supply study remains closed. No parameter or outcome reuse.
- The daily empirical minimum for 2026-12-02 was already satisfied by the CFTC TFF top-four breadth/VIX run, whose result was rejected; no rerun.
- PR #15 remains the open/draft control surface. Its command bridge requires exact owner comments and exact-SHA dispatch.
- The ChatGPT app-level scheduled automation was not changed.

## External references reviewed

- [Federal Reserve H.8 methodology and publication schedule](https://www.federalreserve.gov/releases/h8/about.htm)
- [H.8 archived release page, January 8, 2010](https://www.federalreserve.gov/releases/h8/20100108/)
- [H.8 archived release page, January 4, 2019](https://www.federalreserve.gov/releases/h8/20190104/)
- [H.8 archived release page, November 20, 2026](https://www.federalreserve.gov/releases/h8/20261120/)
- [Treasury XML feed documentation and historical availability](https://home.treasury.gov/treasury-daily-interest-rate-xml-feed)
- [Treasury quote timing and yield-curve definition](https://home.treasury.gov/policy-issues/financing-the-government/interest-rate-statistics/)
- [Treasury spline methodology change (2021-12-06)](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_t)
- [Philadelphia Fed SPF dispersion history](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/dispersion-forecasts)
- [Kansas City Fed, The Changing Investor Composition of U.S. Treasuries, Part 2 (2025-07-09)](https://www.kansascityfed.org/research/economic-bulletin/the-changing-investor-composition-of-us-treasuries-part-2-whos-buying-us-treasuries/)

