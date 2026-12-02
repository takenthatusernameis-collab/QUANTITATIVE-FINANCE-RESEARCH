# Fresh Hypothesis and Data-Source Discovery

**Task type:** Research-factory discovery (not an admitted hypothesis)  
**Status:** CLOSED — INCONCLUSIVE AFTER 2/2 CYCLES  
**Difficulty:** LOW  
**Start:** 2026-12-02T20:10:40Z  
**Maximum substantive cycles:** 2  
**Implementation deadline:** 2026-12-04T20:10:40Z  
**Final conclusion deadline:** 2026-12-04T20:10:40Z

## Objective

Prevent the research factory from stalling when all current candidate tasks have closed, without inventing a hypothesis or forcing a model to fit whatever data happens to be easiest. Discover a small, evidence-backed shortlist of materially different quantitative-finance research directions using the actual public data access, runner environment, storage, compute and licence constraints available to this repository.

The daily empirical backtest minimum for 2026-12-02 was already satisfied by the CFTC TFF top-four breadth / VIX experiment [run #46780148747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148747). Do not rerun it or count source preflights as empirical backtests. For the next day, pursue a real-data backtest only if a distinct candidate clears source acceptance, target acceptance, novelty and preregistration gates.

## Cycle 1 — discovery and comparative screening

Produce at least three materially different candidate mechanisms, unless the available evidence only supports fewer. For each, record:

- the economic mechanism and a falsifiable outcome;
- a candidate feature and target with a genuinely matched universe and timing;
- the simple baseline the feature must beat;
- official source endpoints, downloadable history and update cadence;
- first-publication availability, revision/correction history and vintage controls;
- sample size, daily/weekly coverage, missing-data and survivorship risks;
- access restrictions, API quotas, storage/redistribution terms and runner compatibility;
- prior related hypotheses in this repository and an initial literature/novelty screen;
- the smallest decisive source test and likely failure modes.

Start by inspecting the available environment and data sources, not by selecting a familiar model. Distinguish a source being downloadable now from it having been available at the time the feature would have been used. Do not reopen closed routes merely by changing URL spelling or adding retries.

## Cycle 1 disposition — 2026-12-02

Cycle 1 produced three materially different candidates. One is selected for the single allowed Cycle 2 source preflight; none is admitted as a hypothesis.

### Ranked shortlist

**1. Weekly commercial-bank Treasury and agency securities holdings → next-five-session Treasury par-curve realized variance. Selected for Cycle 2 source preflight only.**

- **Mechanism:** bank-side portfolio demand, deposit/funding constraints and balance-sheet capacity can affect the amount of duration the banking sector is willing to absorb. This is distinct from the rejected H.4.1 reserve-supply experiment: the proposed feature is commercial-bank asset holdings (a portfolio choice) rather than central-bank reserve liabilities (a monetary implementation quantity). They remain related members of a Treasury-liquidity hypothesis family, so any future test must disclose the relation and address multiplicity.
- **Feature:** H.8 line item "Treasury and agency securities" for all commercial banks, using the dated archived H.8 release page—not a current-vintage FRED series. Candidate transformations remain unfrozen until source acceptance and novelty review.
- **Target:** daily Treasury par-yield curve changes at common 2Y/5Y/10Y maturities; a candidate target is cross-maturity realized variance over the first five complete Treasury business sessions strictly after the H.8 release date. A simple baseline would use target HAR-RV lags and recent mean yield changes. No formula or model is admitted by this discovery.
- **Timing:** H.8 is generally released at 4:15 p.m. Eastern on Friday (or Thursday when Friday is a federal holiday); Treasury curve quotes are indicative observations at approximately 3:30 p.m. Eastern. Thus the same-day Treasury close predates the H.8 release; target observations must start on the next Treasury business day.
- **Coverage and limits:** official release pages are date-addressable and provide a historical release date and H.8 table. The weekly estimate uses a fluctuating voluntary panel supplemented by Call Reports, with coverage described by the Fed as around 90% of commercial-bank assets. The target curve archive begins in 1990; Treasury changed its curve-fitting methodology on 2021-12-06. Treasury quotes are indicative bid-side observations, not transactions. Historical target-vintage/correction guarantees and full H.8 page coverage remain unverified.
- **Related evidence:** the repository's H.4.1 reserve-supply → Treasury curve-volatility hypothesis was rejected under its frozen five-part support rule ([run #46545607461](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46545607461)); the H.8 candidate changes the input mechanism and data vintage, not the target family. A Kansas City Fed bulletin documents that a shift toward yield-sensitive domestic private investors (including banks) has coincided with higher Treasury yields and volatility, so the high-level mechanism is not novel by itself; any future contribution must be narrowly framed as incremental, weekly public-data forecasting evidence, not a new structural explanation. [Kansas City Fed, 2025-07-09](https://www.kansascityfed.org/research/economic-bulletin/the-changing-investor-composition-of-us-treasuries-part-2-whos-buying-us-treasuries/).
- **Smallest decisive test:** exact-SHA runner fetches seven archived H.8 release pages across 2000–2026 plus annual Treasury XML for 2010, 2019, 2025 and 2026; validates release dates, target series row/schema, 2Y/5Y/10Y values, date uniqueness and minimum sample counts. It persists only response hashes and structural counts.

**2. Survey of Professional Forecasters cross-sectional forecast dispersion → later Treasury curve volatility. Lower priority; not selected.**

- The Philadelphia Fed publishes dispersion measures (D1/D2/D3) since 1968Q4, across current and four future quarterly horizons. The survey is quarterly, limiting sample size to roughly 230 observations through 2026.
- Survey responses are due about ten days after the survey begins and public results are released roughly three days after the deadline; the individual submission timestamps are not available. Exact deadline/release dates are documented from 1990Q2, but the earlier chronology is incomplete. The data also have an errata record updated 2025-05-16.
- This is a distinct expectations/disagreement mechanism, but low frequency, actual forecaster timing and correction history make a clean daily volatility target alignment less decisive. A separate design would need to use public release dates, not survey-quarter labels.

**3. Treasury investor-class auction allotment composition → subsequent yield/curve volatility. Not selected due to overlap.**

- Treasury says investor-class allotment tables are released at 3:00 p.m. and include security type, CUSIP, maturity, total issue and investor-class categories; coupon history begins in 2000 and bill history in 2001.
- The mechanism is cross-investor auction allocation, but this is too close to the already-screened Treasury auction-demand candidate and established 2026 research on dealer/investor allocation and Treasury price pressure. It is event-level rather than a weekly broad-market feature. Do not relabel or reopen the old auction-demand hypothesis.

**Cycle 1 decision:** test only Candidate 1's source architecture. The official H.8 archive pages expose a point-in-time release path with the reported security holdings row; Treasury's published quote time provides an economically coherent next-session target boundary. These facts justify a bounded source preflight, not source acceptance or hypothesis admission.

## Cycle 2 — choose one bounded validation or close

Candidate 1 (H.8 bank Treasury/agency securities holdings → Treasury curve volatility) is selected for one LOW-difficulty, source-only validation. The exact plan is in [H.8 bank Treasury holdings source preflight](H8-BANK-TREASURY-HOLDINGS-SOURCE-PREFLIGHT.md). Seven dated H.8 pages and four Treasury XML sample years will be checked on the exact-SHA GitHub runner. This selection is not hypothesis admission: source acceptance stays NOT_ACCEPTED unless the source manifests establish coverage, vintage/timing and use constraints.

The source preflight must use an exact-SHA runner, deterministic tests, a metadata-only evidence manifest and explicit PASS/FAIL/INCONCLUSIVE gates. If H.8 and Treasury sources are reachable in the tested samples, do not infer complete weekly coverage or first-release integrity from point samples. Keep the candidate unadmitted until the full release-date index, all eligible H.8 snapshots, target revision/correction policy and data-use terms have been established. If any hard gate fails, close discovery INCONCLUSIVE/INFEASIBLE with the ranked shortlist and exact missing evidence. No model/backtest in this two-cycle task.

## Hard rules

- No model/backtest until both feature and target sources are accepted and the hypothesis has a preregistration.
- Do not use the test set for candidate selection, tuning or repeated retries.
- No cosmetic parameter sweeps, relabelled repeats or multiple hypotheses on the same frozen outcome without multiplicity control.
- Preserve closed findings and negative results; do not lower acceptance thresholds after observing source results.
- Prefer public/free and GitHub-native routes, but never confuse zero cost with point-in-time integrity or redistribution rights.
- Keep this task within two substantive cycles; if no candidate is defensible, close INCONCLUSIVE and state why.


## Final disposition — 2026-12-02T20:41:00Z

**CLOSED — INCONCLUSIVE.** Both substantive cycles are complete. Cycle 1 shortlisted three distinct mechanisms and selected H.8 bank Treasury/agency holdings → Treasury curve volatility for one source-only test. Cycle 2 exact-SHA runner [#46963503118](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46963503118) completed and persisted a metadata-only [manifest](../reports/generated/h8-bank-treasury-holdings-source-preflight/46963503118/preflight.json).

The H.8 archive page requests returned 7/7 HTTP 200 with all seven embedded release dates matching. The 2000-12-08 release is a fixed-width ASCII page with a “U.S. government securities” row, unlike the “Treasury and agency securities” row in the 2010 and newer samples; the HTML-table parser returned zero rows for the 2000 page. This is an unresolved historical item/format transition, not an accepted continuous feature series. Full weekly release-date and vintage coverage are also unverified.

The Treasury year-specific XML requests returned 0/4 HTTP 200 (all four returned 404 with empty bodies). Treasury's current XML documentation continues to describe the year-specific route and history from 1990, but this runner could not reproduce it. A separate official Treasury archives page lists decade CSV files through 2023 and current-year rate pages; that alternative was found after the bounded run and was not tested. It is not evidence that the route is runner-accessible or point-in-time.

**Disposition:** H.8 feature source NOT_ACCEPTED; Treasury target source NOT_ACCEPTED; overall source NOT_ACCEPTED; candidate IDEA — NOT ADMITTED. The result is a source-feasibility INCONCLUSIVE, not a forecast-performance NO-GO. No preregistration, model, backtest, holdout inspection, PnL, strategy rank or trading claim. The daily 2026-12-02 backtest KPI was already met by CFTC TFF run #46780148747; no repeat was performed.

The one-off PR #15 command/workflow was retired. Parser and deterministic tests, task/closure records and metadata-only manifest remain for audit. No app-level ChatGPT scheduled automation was changed. Do not retry the same XML route or reopen this exact candidate/timebox. An alternate Treasury CSV archive investigation requires a new task identity/timebox and a fresh review of H.8 cross-era comparability, full release coverage, Treasury revisions and data-use terms.
