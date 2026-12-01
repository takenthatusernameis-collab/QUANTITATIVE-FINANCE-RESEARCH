# Session report — DOL state-IUR archive recovery and equity–Treasury target screen

- **Session UTC:** 2026-12-01T17:25:47Z
- **Main at initial inspection:** `568453ea507ea95e6154ddfc5ab4ab767af8f74b`
- **Mainline disposition commit:** `52161405f75ea4d0b89081c910667c0f94ad0d4e` (task, registry and README closure).
- **Objective:** follow the README wake-up contract, reconcile the active DOL state-IUR source-preflight, materially diagnose the remaining 2019 archive gap, independently screen target-data feasibility, and preserve a safe handoff.
- **Research status:** source feasibility only. No hypothesis admitted, no model fitted, no empirical target inspected, no backtest run.

## Reconciliation

The DOL source task remains active and within its fixed LOW two-cycle budget/deadlines:

- Start: 2026-12-01T13:25:06Z
- Implementation deadline: 2026-12-02T13:25:06Z
- Final source-feasibility conclusion deadline: 2026-12-03T13:25:06Z

The previous full-history run [#46672156005](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46672156005) parsed 588 of 589 candidates. The only remaining error was the 2019-10-17 official DOL fallback returning HTTP 403. The attempted newsroom HTML route also returned HTTP 403. Earlier direct-PDF attempts with the generic QFR user-agent had the same non-transient 403, so the unchanged request was not repeated.

## Materially different fallback invocation implemented

The official DOL newsroom PDF URL was restored as the direct binary endpoint:

`https://www.dol.gov/sites/dolgov/files/OPA/newsreleases/ui-claims/20191832.pdf`

The parser now uses a browser-style user-agent and the official newsroom page as Referer for this one fallback only. All 588 archive-hosted PDFs retain the original QFR request identity, timeout, byte cap and PDF-signature validation. The generic request remains the default for all other PDFs.

The request construction was factored into a deterministic helper. Regression tests now assert:
- the normal archive request retains the QFR user-agent;
- the DOL fallback uses the distinct browser-style user-agent and newsroom Referer;
- the fallback candidate is the direct official PDF, not an HTML page.

The repository admission guard passed on the code/test commits, including [run #46701989137](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46701989137) and [run #46701996583](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46701996583). The final task/registry/README closure also passed [admission-guard run #46703822846](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46703822846). The subsequent active-queue and README status update passed [admission-guard run #46704119413](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46704119413); the queue now records zero active bounded tasks and zero active admitted hypotheses. The final clarification that the 2019 PDF is browser-accessible but runner-blocked was committed in README commit `286c1ead` and passed [admission-guard run #46704317189](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46704317189). The README's latest-session pointer was then updated in commit `1bbbb612` and passed [admission-guard run #46704432874](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46704432874).

The exact-SHA full-history execution [#46702110691](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46702110691) completed with failure. It passed provenance validation and deterministic tests but ended `execution_status=ERROR`, `archive_panel_status=NOT_ACCEPTED`, and `source_acceptance=NOT_ACCEPTED`. The 2019-10-17 direct PDF returned HTTP 403 under both generic and browser-style user-agent/Referer requests from the GitHub runner. Independent browser retrieval of the same official nine-page PDF succeeded: its first page confirms the 8:30 a.m. ET Thursday, 2019-10-17 release, and page 6 contains the ETA-539 STATE (%) table ([official PDF](https://www.dol.gov/sites/dolgov/files/OPA/newsreleases/ui-claims/20191832.pdf)). Therefore this is a runner-specific access limitation, not evidence that the official document is absent; the runner still cannot preserve its hash or include it reproducibly. The metadata artifact is [dol-state-iur-full-history-46702110691](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46702110691), artifact ID `15516093007`, SHA-256 `b6973576bf3ec8abee3ae11801c3234546cfe058e0760be66d35d9117fbf4640`.

## Independent market-target feasibility screen

The target remains **NOT ACCEPTED**. Public-source inspection identified these constraints:

1. FRED `SP500` daily data in the retrieved table covers 2016-12-01 to 2026-11-27. It is a price index, excludes dividends, is observed at the S&P 500 close (normally 4:00 p.m. ET), and FRED limits the daily history to ten years. Its notes identify copyright/pre-approval restrictions and possible revisions. Sources: [FRED series](https://fred.stlouisfed.org/series/SP500), [FRED table data](https://fred.stlouisfed.org/data/SP500).
2. Treasury's official 10-year constant-maturity yield (FRED `DGS10`) is a daily yield series, not a Treasury total-return index. The official curve uses indicative bid-side quotations obtained at or near 3:30 p.m. ET and is ordinarily published by 6:00 p.m. ET. The methodology changed on 2021-12-06 from the prior quasi-cubic Hermite spline method to the monotone-convex method. Sources: [FRED DGS10](https://fred.stlouisfed.org/series/DGS10), [Treasury yield-curve methodology](https://home.treasury.gov/policy-issues/financing-the-government/interest-rate-statistics/treasury-yield-curve-methodology).
3. FRED's Nasdaq Compoundr U.S. Treasury 10-Year Note Total Return Index begins on 2025-07-16 in the retrieved catalogue, far short of the required 200 non-overlapping weekly forecast origins. Source: [FRED 10-year daily series catalogue](https://fred.stlouisfed.org/tags/series?t=10-year%3Bdaily%3Bu.s.+treasury).

The ten-year S&P price history is numerically long enough for 200 weekly origins, but the available long-history Treasury series is a yield, not a total return; the official observation times also differ by 30 minutes. A negative-yield-change proxy may be considered only under an explicitly relabelled, separately specified target with its own acceptance tests, vintage/revision treatment and methodology-break handling. Do not silently call it a realized Treasury return or substitute it into the frozen target.

No target values were downloaded or backtested in this screen. The candidate remains IDEA — NOT ADMITTED.

## Final source-route disposition

The audit parsed 588/589 candidate PDFs. The 588 parsed releases contained 31,164 jurisdiction rows, zero missing jurisdiction rows, **54 missing IUR values**, nine estimated rows and nine distinct header signatures. One Virgin Islands value is missing in the 2018-01-11 release; the 2026-03-19 release yielded 53 jurisdiction labels but all 53 rates were unmapped under a different table-header signature. The release calendar has eight weekly gaps: seven documented 2025 shutdown non-publication weeks and the unexplained 2019-10-14 week tied to the inaccessible 2019-10-17 PDF.

The target gate also remains NOT ACCEPTED. The FRED S&P series is a ten-year price index without dividends and with copyright/revision caveats; DGS10 is a 3:30 p.m. yield, not a total-return series, versus the 4:00 p.m. equity close; the available Nasdaq 10-year Treasury total-return index begins 2025-07-16 and cannot provide 200 weekly origins. The 18–19 day IUR observation lag further weakens the five-session mechanism.

The exact DOL route is now **CLOSED — INCONCLUSIVE/INFEASIBLE** after its two-cycle cap. The task and registry were updated; no more URL/header variants are authorized. This is not a performance NO-GO. The candidate remains IDEA — NOT ADMITTED, with no model or backtest.

## Daily KPI and scope

The 2026-12-01 daily real-data backtest minimum was already met by the distinct H.4.1 experiment [#46545607461](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46545607461). Its backtest and evidence-persistence jobs both completed successfully. This DOL source task is not a backtest and does not count toward the KPI.

No live orders, capital deployment, model promotion, data commits or new recurring capture were performed.

## Changed files and commits

- `research/dol_state_iur_source_preflight.py` — testable request builder and bounded optional headers.
- `research/dol_state_iur_full_history.py` — direct 2019 PDF fallback and browser-style request only for that fallback.
- `research/test_dol_state_iur_source_preflight.py` — request-header regression tests.
- `research/test_dol_state_iur_full_history.py` — direct-PDF fallback assertion.
- `tasks/DOL-STATE-IUR-ARCHIVE-PREFLIGHT.md` — preliminary target-market data limitations and final INCONCLUSIVE/INFEASIBLE closure.
- `research/HYPOTHESIS-REGISTRY.md` — candidate marked IDEA — NOT ADMITTED / source route closed.
- `README.md` — final source-route status and evidence summary.
- `tasks/ACTIVE-QUEUE.md` — cleared the now-closed DOL task; no active bounded tasks or admitted hypotheses remain.

Code commits: `19b8ebfb`, `1162a8f3`, `249c7d1`, `e64935c`, `7eb5674`, `d4e5197`, `06f4f61`, `0ce51b2`.
Target-screen documentation commit: `20c7240`; initial session report: `b9f0dd3`; README pending-status update: `69a7705`; task closure: `192bbbb`; registry closure: `3e72f3f`; final session report: `cf7ff71`; final README closure update: `5216140`; final report-reference update: `1df2587`; active-queue closure: `f02a329`; final README queue-status update: `19b446a`; README runner-access clarification: `286c1ead`; README latest-session pointer: `1bbbb612`; session-report clarification: `b4ef35f`; final report validation update: `7bb470c`.

## Next action

**No further action is authorized under this task.** The exact-SHA run has been reconciled, the source route is closed after the two-cycle cap, and the final admission guard passed. Do not retry the DOL 2019 PDF, attempt more header/URL variants, repair the 2026-03-19 parser under this task, or admit the candidate.

The next wake-up should select a materially distinct, source-feasible research direction under the README's novelty, source-acceptance and difficulty-adjusted timebox rules. Any future use of a Treasury-yield proxy instead of true Treasury returns requires a new target definition, new hypothesis ID, independent preregistration and a fresh timebox.
