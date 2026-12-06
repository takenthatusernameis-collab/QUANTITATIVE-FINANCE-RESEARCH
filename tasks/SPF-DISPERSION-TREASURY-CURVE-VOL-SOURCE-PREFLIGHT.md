# SPF Forecast Dispersion → Treasury Curve Volatility: Source Preflight

**Task type:** pre-admission candidate source/target feasibility  
**Candidate ID:** `CAND-2026-12-05-SPF-DISPERSION-TREASURY-CURVE-VOL`  
**Status:** CLOSED — INCONCLUSIVE / INFEASIBLE; WORKBOOK ACCESS NOT ESTABLISHED; NEVER ADMITTED  
**Difficulty:** LOW  
**Start:** 2026-12-05T19:24:04Z  
**Maximum substantive cycles:** 2
**Completed:** 2 substantive source-feasibility cycles  
**Closed:** 2026-12-06T05:40:00Z  
**Final conclusion deadline:** 2026-12-07T19:24:04Z (closed early)

## Objective

Determine whether official Philadelphia Fed Survey of Professional Forecasters (SPF) cross-sectional dispersion data can support a strictly point-in-time forecast of subsequent Treasury par-curve realized variance, using an independently defensible target archive and a credible simple baseline.

This is source and design feasibility only. It is not hypothesis admission. No model, backtest, holdout inspection, PnL or trading claim is authorized by this task.

## Candidate sketch (not frozen)

- **Mechanism:** disagreement across professional forecasts may proxy for uncertainty and contain incremental information about subsequent Treasury curve volatility.
- **Candidate feature:** one documented SPF cross-sectional dispersion measure, selected only after inspection of the official D1/D2/D3 definitions, variable coverage and missingness. No post hoc selection based on target performance.
- **Candidate target:** realized variance of a fixed Treasury par-curve maturity panel over a strictly forward window. A candidate five-session window may be evaluated for adequate independent origins and overlap; it is not yet fixed.
- **Baseline:** a simple lagged-target-volatility baseline, with the exact model and features frozen only after source acceptance.
- **Universe:** the fixed maturity set justified by comparable, continuous official target history; quantify all exclusions.

## Official starting points

- [SPF cross-sectional dispersion files](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/dispersion-forecasts)
- [SPF historical release dates](https://www.philadelphiafed.org/-/media/FRBP/Assets/Surveys-And-Data/survey-of-professional-forecasters/spf-release-dates.txt)
- [SPF FAQ and timing caveats](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/spf-faqs)
- [SPF documentation](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/survey-of-professional-forecasters)
- [SPF errata](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/survey-of-professional-forecasters)

The Philadelphia Fed's current public pages describe D1/D2/D3 dispersion measures for surveys since 1968Q4, current files updated 2026-11-16, a historical release-date file, and an errata record. The release-date page says true deadline/release dates before 1990Q2 are unknown and identifies 1990Q2 as not real-time. Therefore, exclude observations before the first genuine real-time survey unless primary evidence establishes their availability. The existence of a current historical spreadsheet is not proof of what was known at each historical release.

## Cycle 1 — bounded source and target screen

1. Retrieve and preserve exact official response URLs, retrieval date, sizes and SHA-256 hashes for the dispersion workbook(s), release-date file, documentation and errata.
2. Inspect workbook sheets, headers, survey-quarter keys, measures, maturity/horizon coverage, row counts, missingness, duplicates, discontinuities and units. Identify any scale/definition breaks.
3. Reconcile every candidate feature date to the official release-date file. Investigate special footnotes, shutdown delays, the 1990Q2 non-real-time exception and the 2025Q4 missing historical jump-off values.
4. Determine whether current historical files are corrected/revised after initial release. Inspect errata and establish whether an original-vintage reconstruction is possible. If not, quantify the risk and do not claim first-release integrity.
5. Establish the exact time-of-day availability for each historical observation. If only dates are supportable, conservatively begin the target on the next Treasury business day after the release date; do not infer same-day availability.
6. Test the official Treasury target archive separately: full daily coverage, stable maturity definitions, quote times, historical corrections/revisions, missingness, units and continuity across methodology changes. Do not repeat the failed Treasury XML route; investigate a materially different official archive route only if documented and legally usable.
7. Estimate the number of eligible non-overlapping forecast origins after all availability, target-window, missingness and purge rules. Quarterly frequency may make statistical power insufficient; do not hide this limitation by using overlapping targets as independent observations.
8. Search the repository and literature for prior SPF-disagreement/market-volatility work. The idea is not novel merely because this repository has not run it.

Persist a metadata-only evidence manifest and exact failure reasons. Do not commit raw data unless source terms expressly permit it.

## Cycle 1 disposition — 2026-12-05

The official SPF HTML documentation and historical release-date text were readable. They describe three dispersion measures (D1/D2/D3), a first real-time Philadelphia Fed survey in 1990Q3, the non-real-time 1990Q2 survey, and unknown true release timing before 1990Q2. The release-date text includes delayed survey dates and shutdown-related caveats; the 2025Q4 survey lacked most historical jump-off values, with interest rates excepted. The current public dispersion workbooks are revised files (page last updated 2026-11-16); the official page also lists an errata record last updated 2025-05-16 and documentation last updated 2026-11-20.

The actual XLSX files could not be retrieved in this runtime: the web reader returned internal errors, container download failed, and direct curl failed with DNS resolution error before HTTP. No response status, bytes, checksum, workbook sheets, row coverage, missingness, current-to-errata reconciliation or data-use terms were verified. **Feature source NOT ACCEPTED; target source NOT TESTED / NOT ACCEPTED.** The candidate remains unadmitted; no preregistration, model or backtest exists. This is an execution-environment failure, not evidence that the official source itself is invalid. One substantive cycle is consumed.

The main-branch PR-dispatch listener has no SPF-specific allowlisted command. Do not modify PR #15 or create a self-authorizing command. Cycle 2 is allowed only if a materially different, already-authorized acquisition path exists; otherwise close this candidate INCONCLUSIVE/INFEASIBLE at the deadline, park it with the exact re-entry condition, and advance/replenish the pipeline.

## Cycle 2 — completed 2026-12-06

The official per-variable TBOND dispersion workbook link was tested as a materially different representation. The web retrieval service returned an internal access error for the XLSX URL. No HTTP status, bytes, hash, workbook structure, rows, missingness, errata reconciliation or terms were obtained. The main-branch allowlist has no SPF command; no runner was authorized or dispatched. The exact candidate is closed INCONCLUSIVE/INFEASIBLE. This is not a performance rejection and does not establish that the source itself is invalid. Re-entry requires a materially different, already-authorized official acquisition route or independently published point-in-time representation under a new task identity. Do not repeat the combined or per-variable XLSX retrieval unchanged.

## Cycle 2 — resolve one material uncertainty or close

Only one material unresolved issue may receive Cycle 2. Choose the highest-value issue from Cycle 1. Do not spend the second cycle on unchanged retries, cosmetic parser work or a route already closed elsewhere.

At conclusion, assign each source independently:

- `ACCEPTED` only if completeness, vintage/timing, schema, coverage, identifiers, revisions, legal terms and target alignment pass the frozen requirements.
- `NOT_ACCEPTED` when a required criterion demonstrably fails.
- `INCONCLUSIVE` when evidence remains insufficient or execution failed before an authoritative conclusion.

The candidate may advance to preregistration only if both feature and target sources pass, the novelty/multiplicity review supports a distinct contribution, and the actual usable sample is adequate. Otherwise update [the candidate pipeline](../research/CANDIDATE-PIPELINE.md) with the specific blocker and re-entry condition, move this candidate to PARKED or CLOSED, and advance the next eligible candidate. Do not reset the candidate pipeline or restart from a blank shortlist.

## Authorization and operational boundaries

- Use local/public access first when it is available. If local transport fails before HTTP, use only a matching, already-authorized exact-SHA workflow/command. No matching SPF runner command is currently established; do not create or amend PR #15, its allowlist, or a new dispatch command to self-authorize.
- Stop on access-control, regional, legal or data-terms restrictions. No proxies, VPNs, IP rotation, alternate identities, private endpoints or new credentials.
- Do not change scheduled ChatGPT/app automation or external systems.
- Research only. No live orders, capital deployment or trading.
- Keep the candidate unadmitted until the full source, novelty and preregistration gates pass.
