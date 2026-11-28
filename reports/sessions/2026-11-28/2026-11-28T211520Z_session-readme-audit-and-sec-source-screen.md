# README audit, SEC source discovery and hypothesis screen

**Session timestamp (UTC):** 2026-11-28T21:15:20Z  
**Starting mainline:** `7e691268dcca9c48ec8ed833a5f95a4a10e657b6`  
**Control surface:** [PR #15](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/pull/15), left open and in draft.

## Research output and daily KPI

The 2026-11-28 minimum research KPI was already met before this session. The exact-commit real-data test for `QFR-2026-11-28-TERM-SPREAD-VOL-INDUSTRY-DISPERSION-01` completed in [run 46178456491](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46178456491). No second backtest was launched merely to create activity.

The frozen term-spread specification is **REJECTED**:

- 49 value-weighted industry portfolios; 9,254 observations.
- 9,232 official Treasury 10Y-2Y spread observations; 9,179 overlapping dates.
- Chronological sample: 4,511 train / 1,574 validation / 1,575 untouched test.
- Validation RMSE improvement: -0.0088%; test improvement: +0.0516%, against a 1.0% requirement in both periods.
- Test paired moving-block bootstrap 95% interval: [-0.000182, +0.000582], crossing zero.
- Standardized term-spread-volatility coefficient: -0.005667, opposite the preregistered positive direction.

All four frozen support criteria failed. No parameter tuning, alternate split or retest is authorized under this hypothesis ID. This is a forecast-specification rejection, not a trading PnL conclusion.

The Treasury auction-demand source-design hypothesis remains **CLOSED — INCONCLUSIVE/INFEASIBLE**. Its legacy auction endpoint was stale and all seven FRED CSV series timed out. A later bounded probe confirmed that the Treasury 2026 XML route returned 227 entries and the updated auction API returned 20 recent rows, but those sample responses do not establish the required complete historical auction panel. Do not reopen the same study without a materially different source design and a new hypothesis ID.

The current mainline registry therefore has two closed hypotheses and no active admitted experiment.

## New source-discovery work

### SEC EDGAR cybersecurity disclosures — candidate only, not admitted

A distinct information domain was screened: material cybersecurity incident disclosures under Form 8-K Item 1.05.

The SEC's 2023 rule requires disclosure of a material cybersecurity incident on Form 8-K, generally within four business days after the registrant determines the incident is material ([SEC release 2023-139](https://www.sec.gov/newsroom/press-releases/2023-139)). The SEC's documented `data.sec.gov` submissions APIs are public and do not require API keys ([SEC developer resources](https://www.sec.gov/about/developer-resources), [EDGAR API documentation](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)). The SEC's fair-access policy nevertheless requires a declared User-Agent and sets a maximum request rate of 10 requests per second ([SEC EDGAR access policy](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data)).

The literature screen found close firm-level precedents:
- [Market Reactions to Material Cybersecurity Incident Disclosures](https://arxiv.org/abs/2512.06144), a 2025 study of short-term market reactions to Item 1.05 disclosures.
- [Impact of Cybersecurity Disclosure Frequency on Stock Price Crash Risk](https://doi.org/10.1002/jcaf.22775), first published in 2024 using Chinese A-share disclosures.

A potentially distinct question would be whether *cross-industry clustering* of material incident disclosures contains incremental information about subsequent industry-level risk, rather than repeating a firm-level event study. This is only an IDEA. No filing count, industry mapping, sample-power assessment or model fit has been verified, so it was not admitted or backtested.

### SEC source probe and safe failover

The first runner probe, [run 46190235437](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46190235437), received HTTP 403 from both the documented submissions endpoint and the EDGAR full-text search service when using a project-URL-only User-Agent.

The SEC policy requires a real declared contact identity. No contact address was available to this workflow, and none was invented or borrowed from commit metadata. The probe was therefore changed to require the repository secret `QFR_SEC_CONTACT_EMAIL`. When the secret is absent, it makes **no SEC request** and records `BLOCKED_NO_CONTACT_EMAIL`.

The corrected run, [run 46190476456](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46190476456), passed and confirmed that the SEC requests were skipped safely because the secret was empty. This is an owner-only source-access prerequisite, not a scientific result. The EDGAR full-text search endpoint is not documented as a production API and must remain discovery-only even if it becomes reachable.

### Other screened mechanisms not admitted

- **SEC fails-to-deliver balances:** rejected as a daily predictive input. The SEC describes these values as aggregate net outstanding balances, not daily new fails; the age of fails is unknown; fails can arise from long or short sales; the data is published twice monthly with no guaranteed posting date; and the SEC expressly says the data is not evidence of abusive or naked short selling. See the [official FTD data notes](https://www.sec.gov/data-research/sec-markets-data/fails-deliver-data) and [Regulation SHO FAQ](https://www.sec.gov/investor/pubs/regsho.htm). Related research already studies FTDs and market quality and ETF FTDs and market volatility ([Fotak, Raman & Yadav](https://wrap.warwick.ac.uk/id/eprint/55474/), [Stratmann & Welborn](https://ideas.repec.org/a/eee/empfin/v38y2016ipap81-102.html)). A new daily market-stress hypothesis based on these balances would risk both semantic and release-time errors.
- **Industry downside-connectedness networks:** not admitted because the mechanism is already directly covered by [Tail risk connectedness between US industries](https://doi.org/10.1002/ijfe.1979) and the 2026 [Industry Portfolio Volatility Connections and Industry Portfolio Returns](https://doi.org/10.1002/ijfe.70208). A minor change of statistic or forecast horizon would not establish sufficient novelty.
- **Cross-market CFTC positioning synchronization:** not admitted because it is too close to the repository's existing CFTC crowding studies and established cross-market positioning/crowding work. A different target or aggregation alone would not justify a new hypothesis.

No new hypothesis was admitted. The literature screen is intended to prevent duplicate work, not to manufacture a quota.

## Automation and operational findings

### ChatGPT-to-GitHub dispatch

The authenticated control-PR bridge was exercised twice during this session. Both comments were created by the connected GitHub identity on PR #15, and both bridge runs completed successfully:

- [Bridge run 46190228428](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46190228428) dispatched [runner probe 46190235437](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46190235437).
- [Bridge run 46190470756](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46190470756) dispatched [runner probe 46190476456](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46190476456).

No manual `workflow_dispatch` UI action was used. PR #15 remains open and in draft.

### Runner connectivity

- GitHub REST API: HTTP 200.
- GitHub raw content: HTTP 200.
- Federal Reserve public site: HTTP 200.
- ECB public site: HTTP 200.
- Treasury 2026 daily par-yield XML: HTTP 200; 227 entries with required maturity fields.
- Treasury updated auction API: HTTP 200; 20 recent rows.
- FRED DGS2 CSV: timed out after 60 seconds with zero bytes, including over HTTP/1.1.
- SEC EDGAR: deliberately not retried after the 403; corrected probe now blocks without a contact secret.
- The generic World Bank API root returned HTTP 404; this does not establish that its specific data endpoints are unavailable.

The runner workflow remains a connectivity probe, not a dataset-acceptance test.

### Actions inventory and churn

The Actions API reported 1,327 runs before the two bridge/probe pairs. All 14 pages were enumerated (13 pages of 100 and a final page of 27), with no active runs. The four newly created runs were individually verified complete, bringing the API total to 1,331. No newly launched run remained active at final inspection.

There were 261 executions dated 2026-11-28 before this session: 94 successful, 106 failed, one cancelled and 60 skipped. The four additional bridge/probe runs all succeeded. The high count includes repeated admission/regression attempts and legacy workflow executions; it must not be interpreted as 261 independent research experiments. Reuse valid evidence and do not equate workflow activity with research production.

## Changes committed

- `.github/workflows/runner-network-probe.yml`: added bounded SEC EDGAR source discovery and then gated it on a real `QFR_SEC_CONTACT_EMAIL` secret; no placeholder identity is sent.
- This session report: records the research disposition, source-screen results, exact runner evidence, operational failures and next handoff.
- `README.md`: documents the SEC contact requirement and links this session report.

## Verified / unverified

**VERIFIED**
- Daily real-data backtest KPI met by run 46178456491.
- Both current hypothesis-registry entries are closed.
- The control-PR bridge and both runner probes completed successfully.
- The corrected SEC probe made no request without a contact secret.
- FRED DGS2 timed out; Treasury XML and recent auction API sample responses were reachable.
- Four new Actions runs completed; PR #15 remains open/draft.

**UNVERIFIED**
- Number and distribution of Item 1.05 filings in the full 2023-12-18 to 2026-11-28 window.
- Point-in-time completeness and historical industry mapping for a cyber-disclosure panel.
- Any predictive value of cross-industry cyber-incident clustering.
- Whether a project contact will be configured for SEC access.
- Historical completeness of the updated Treasury auction API.

## Next action

1. Do not retune the rejected term-spread specification or repeat the closed Treasury/FRED route.
2. Continue discovery across materially different information domains and prefer sources with explicit event timestamps, documented access and broad enough history.
3. If the cybersecurity-disclosure idea remains worthwhile, first configure an authorized `QFR_SEC_CONTACT_EMAIL` secret and run a bounded *source-only* preflight. Count distinct filing accessions, verify filing acceptance timestamps and SIC/industry coverage, and estimate usable sample size before preregistration. Do not fit a model during that preflight.
4. Only then admit a new hypothesis with a frozen difficulty-adjusted timebox, broad evidence-based universe, chronological validation and untouched test data.

**Research versus operations:** no new backtest was run because the daily KPI had already been met. This session removed a verified SEC-access safety bottleneck and preserved the evidence needed to decide whether the candidate can be pursued. No live trading, paid data acquisition, credentials, capital deployment or strategy promotion occurred.


## Post-commit verification

The README update triggered the repository admission guard on the exact final README commit `ab5cd46461373906b563b6d2b0022f74d2ced6b2`.

- [Admission guard run 46190772047](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46190772047): **success**.
- `RESEARCH_ADMISSION_GUARD=PASS`.
- All **29 deterministic tests** passed, including preregistration/timebox validation, research-workflow admission-gate checks, term-spread sample/causality checks and Treasury-source preflight checks.
- The report and README link were retrieved again after commit; the session record is present on `main`.
