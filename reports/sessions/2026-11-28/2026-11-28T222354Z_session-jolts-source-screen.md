# Session report — JOLTS labor-turnover source screen

- Session start: `2026-11-28T22:23:54Z` (automation-provided local time converted to UTC)
- Starting `main`: `62c0271979f4e1cc019bde468b1b6de8c30e3253`
- Research/source-probe base before this journal commit: `44899f3e48bb49874e483b57847bd52b7b6614c8`
- Objective: execute the README wake-up contract, reconcile the active research state, screen a materially different information domain, and use the authorized GitHub Actions runner to test source access.

## Executive disposition

**JOLTS labor-turnover dispersion remains IDEA — NOT ADMITTED. No empirical backtest was run.**

The candidate is interesting enough to retain, but the only runner-accessible routes found return current-vintage data or metadata, not a complete first-release history. The production archived releases and primary flat-file host return HTTP 403 from the GitHub-hosted runner. The alternate BLS API and download host work, but they do not establish point-in-time values. Do not use them as a substitute for first-release data in a confirmatory forecast.

The daily research KPI for 2026-11-28 was already met by the completed term-spread experiment (run [46178456491](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46178456491)). That hypothesis was rejected under its frozen rule. The other admitted hypothesis remains closed as source-inconclusive. Neither was reopened or retuned.

## Repository state at wake-up

- The README was the scheduled entry point, but its first line had drifted back to the heading. The exact required directive is restored as the first line in the final commit.
- The registry contained two closed hypotheses and no active admitted experiment.
- Control PR #15 remained the authorized draft dispatch surface.
- No active research run was present at preflight. The only runs started during this session were bounded read-only network probes.
- The README's research-artifact tree was active, so this unique timestamped session report and registry record were required.

## Candidate screen

### QFR-2026-11-28-JOLTS-LABOR-DISPERSION-MARKET-VOL-01

**Candidate mechanism:** cross-industry dispersion in the 12-month change of the non-seasonally-adjusted difference between layoffs-and-discharges rates and quits rates may proxy uneven labor-market adjustment and reallocation pressure. Test whether that dispersion predicts the next 21 trading sessions of broad domestic equity-market realized variance, beyond a HAR-RV baseline.

A possible frozen feature, if source acceptance is later achieved:

1. Use only the ten non-overlapping top-level private-industry groups; exclude government, aggregate rows and nested subgroups.
2. For each industry, compute the 12-month change in `layoffs_and_discharges_rate - quits_rate`.
3. Compute cross-sectional median absolute deviation across the ten industries.
4. Timestamp each observation by the original release time, not the reference month. Start the return window on the next trading session.
5. Compare a baseline using trailing 5/21/63-session realized variance with the same model plus the labor-dispersion feature. Use chronological splits, non-overlapping 21-session targets and a paired block bootstrap.
6. Treat any current-vintage-only run as exploratory and non-promotable; it cannot establish a point-in-time result.

This is a candidate specification only. Industry-series coverage, historical classifications, sample power, data parsing and point-in-time alignment were not accepted or tested end to end.

### Novelty screen

Adjacent research already exists:

- Kilic and Wachter (2018) connect labor-market risk and stock-market valuation.
- Belo, Lin and Bazdresch (2014) study firm-level hiring and cross-sectional stock-return predictability.
- Pinchuk (2023) studies cross-industry return dispersion as a proxy for labor-reallocation risk.
- A 2026 workforce-shocks study examines event-based workforce shocks and financial-market outcomes.

The proposed signal differs by using first-release, industry-level JOLTS separation composition to forecast aggregate realized variance. Targeted searches did not identify this exact combination, but absence of an exact search hit is not proof of novelty. Keep the candidate unranked and unadmitted.

## BLS source evidence

The official [JOLTS archived-news-release index](https://www.bls.gov/bls/news-release/jolts.htm) lists releases from 2004 through 2026. It explicitly cautions that archived release data may have been revised in later releases. The archive identifies September 2025 as not published because of the federal-appropriations lapse. The latest available release at this wake-up covers September 2026; the official [release calendar](https://www.bls.gov/schedule/news_release/jolts.htm) schedules October 2026 for December 1, 2026 at 10:00 a.m. ET.

The [BLS JOLTS methods page](https://www.bls.gov/opub/hom/jlt/presentation.htm) explains that monthly releases publish the current month and a revised previous month, and that final estimates revise preliminary estimates. Therefore, a valid historical reconstruction would need the current-month values from each original archived release, not today's revised series downloaded for old dates.

The source format is plausible: the February 2004 archived release contains non-seasonally-adjusted quits and layoffs/discharges tables, while later releases use tables 11 and 12 for those non-seasonally-adjusted industry series. The 2023 industry-classification transition and the missing September 2025 release require explicit mapping and missing-observation handling. No observation may be filled from a later revised release and presented as if it were originally available.

### GitHub-hosted runner results

| Run | Result | Material findings |
|---|---|---|
| [46196963758](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46196963758) | Success | Production BLS archive index, HTML and PDF endpoints returned 403. Treasury XML and updated auction API returned 200. FRED CSV timed out. |
| [46197208795](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46197208795) | Failure | BLS archive and primary flat-file host returned 403; alternate BLS download host and public API worked. The unauthenticated GitHub REST API also returned 403, causing a false platform failure. |
| [46197413448](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46197413448) | Success | Making the unauthenticated GitHub API check optional removed the transient false failure. BLS archive and primary download remained 403; alternate metadata host and API returned 200. |
| [46197601658](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46197601658) | Success | Production archive and primary download still 403. Alternate `downloadt.bls.gov` metadata returned 200 (29 lines). BLS API returned 200 for total-private quits-rate and layoffs-rate series, 33 observations each through 2026-M09. The `blsmon1` archive index returned 200 and listed 2004–2019, but tested release objects returned 404/500. |

The BLS API checks used `JTU100000000000000QUR` and `JTU100000000000000LDR` (total-private series only). They do not prove that the ten industry series are complete, and the API response is current-vintage. The alternate flat-file check retrieved industry metadata only, not the full time series. The monitoring-host index is not a usable archive because the dated objects failed.

Other runner observations from run 46197601658:

- GitHub REST API and raw content: 200.
- FRED portal and historical CSV: unavailable; the CSV request timed out after 60 seconds with zero bytes.
- Treasury daily par-yield XML: 200, 227 XML entries.
- Treasury updated auction API: 200, 20 records, latest sampled auction dated 2026-11-25.
- World Bank API root: 404.
- SEC checks were not attempted because `QFR_SEC_CONTACT_EMAIL` was unset; no placeholder or fabricated contact was used.

The runner's success means the required GitHub endpoints passed. It does **not** mean the JOLTS archive passed source acceptance.

## Changes committed

- `.github/workflows/runner-network-probe.yml`: added bounded checks for the BLS archive, alternate flat-file metadata host, public API and monitoring-host archive; made the unauthenticated GitHub REST API check optional to avoid transient rate-limit failures. The workflow remains read-only and does not run research.
- `research/HYPOTHESIS-REGISTRY.md`: recorded the candidate as unadmitted IDEA, with the point-in-time source blocker and no timebox.
- `README.md`: restored `COMMIT TO REPOSITORY THE PENDING TASK` as the first line and linked this report as the latest session.
- This report: preserved source findings, failed alternatives, run IDs and the next decision.

The PR #15 dispatch bridge succeeded for each probe. No research workflow was dispatched. No paid data, credentials, live orders or capital deployment were used.

## VERIFIED / UNVERIFIED

**VERIFIED**
- The README directive and latest-session link are committed and fetched from `main`.
- The registry marks the JOLTS candidate as IDEA, not admitted.
- Runner probe [46197601658](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46197601658) completed successfully.
- The BLS alternate metadata host and public API are reachable from the runner; the production archive and primary flat-file host are not.

**UNVERIFIED**
- Full industry-level JOLTS coverage and a stable ten-industry mapping across the classification transition.
- A complete first-release dataset, original publication timestamps and revision-safe 12-month features.
- A reproducible parser for all archived HTML/PDF formats.
- Any predictive result, out-of-sample improvement, strategy ranking or tradable edge.

## DAILY KPI

**MET before this wake-up** by run 46178456491. No new backtest was forced because the admitted hypotheses were closed and the new candidate did not pass source acceptance.

## NEXT

Do not admit or backtest the JOLTS idea using current-vintage API data as if it were point-in-time. Reconsider only if a reproducible runner-accessible first-release archive route is established. Otherwise, stop spending cycles on this blocked source and screen a materially different data domain. Do not reopen either closed hypothesis or change its frozen specification.

Research output this session was a source-feasibility result and an explicit infeasibility boundary, not a completed empirical test. Operations removed a verified runner-probe false-failure condition and preserved the evidence.


## Post-commit verification

- Session artifact commit: [`ebcdaba24f0ef9905b62b3354512126f44e1636b`](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/ebcdaba24f0ef9905b62b3354512126f44e1636b). The README first line was fetched and verified as the exact directive; the registry IDEA row and this report were fetched from `main`.
- Research admission guard [46197866843](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46197866843): **success**; structural admission checks and deterministic tests passed.
- Push-triggered term-spread workflow [46197866854](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46197866854): **skipped** because this documentation commit did not have the required `[QFR-ADMIT] research:` prefix. Its backtest and evidence-persistence jobs were skipped; no unadmitted backtest ran.
- Final repository inspection: zero active Actions runs, zero open standalone issues, and PR #15 remains the only open item (draft control PR).
