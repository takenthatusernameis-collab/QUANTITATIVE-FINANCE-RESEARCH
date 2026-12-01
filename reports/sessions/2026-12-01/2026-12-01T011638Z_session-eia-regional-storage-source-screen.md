# Session report — EIA regional storage source screen and H.4.1 result reconciliation

- **Session ID:** session-eia-regional-storage-source-screen
- **Wake-up start (UTC):** 2026-12-01T01:16:38Z
- **Main at first inspection:** `84a37fdd3ffa7c8ffa74f4922952815ca16ad044`
- **Objective:** reconcile the completed 2026-12-01 empirical result, screen a materially different physical-market mechanism, and build a bounded read-only source preflight only if the public source design is sufficiently promising.

## RESEARCH OUTPUT

The daily empirical-production minimum for 2026-12-01 UTC was already satisfied by the single admitted H.4.1 reserve-supply / Treasury curve-volatility backtest, [run #46545607461](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46545607461). The result is CLOSED — REJECTED under its frozen specification; the final backtest and evidence-persistence jobs passed, and the admission guard passed on the closure commit. The persisted 74 test forecasts independently reproduce the reported baseline/augmented RMSE (0.615502 / 0.619605), MAE (0.485931 / 0.498406), and RMSE improvement (-0.6666%). The paired test-loss 95% moving-block interval [-0.023102, +0.011491] crosses zero. No retuning or test reuse was performed. See [the preceding completion report](2026-12-01T003431Z_session-wakeup-automation-6.md) and [result manifest](../../generated/h41-reserve-treasury-curve-volatility/46545607461/result.json).

A separate candidate was screened: **cross-region dispersion in weekly natural-gas storage shocks → next-five-trading-day Henry Hub spot-price realized variance**. The intended feature is the cross-sectional dispersion of seasonally standardized regional weekly inventory changes across the five EIA storage regions, tested incrementally beyond national storage surprise and recent realized variance. The mechanism is regional physical-supply imbalance / deliverability heterogeneity, not another financial funding, reserve-balance or trader-positioning proxy.

## NOVELTY SCREEN

The literature search found substantial adjacent work:
- Linn and Zhu (2004), *Natural gas prices and the gas storage report: Public news and volatility in energy futures markets*, documents volatility around storage announcements: https://doi.org/10.1002/FUT.10115
- Ergen and Rizvanoghlu (2016), *Asymmetric impacts of fundamentals on the natural gas futures volatility*, studies storage and seasonal/weather effects in natural-gas futures volatility: https://ideas.repec.org/a/eee/eneeco/v56y2016icp64-74.html
- Suenaga (2008), *Volatility dynamics of NYMEX natural gas futures prices*, documents seasonal and cross-sectional variation in volatility dynamics: https://doi.org/10.1002/fut.20317
- A 2025 study, *Expectations and Speculation in the US Natural Gas Market*, models inventories, futures spreads and expectations-driven speculative demand: https://doi.org/10.1002/ijfe.70067

The precise incremental test of cross-region dispersion in first-release weekly storage shocks was not identified in this bounded search. That is not proof of novelty. The candidate remains IDEA / NOT ADMITTED and must not be treated as an established edge.

## SOURCE SEMANTICS AND FEASIBILITY

Official EIA material establishes:
- WNGSR is a weekly Principal Federal Economic Indicator; the standard release is Thursday at 10:30 a.m. Eastern, with a published holiday schedule. The current report CSV includes the actual release timestamp and week-ending date.
- EIA publishes five regional working-gas estimates: East, Midwest, Mountain, Pacific and South Central; South Central is further divided into salt and nonsalt.
- The public historical database is updated weekly and prior observations may be revised.
- EIA's revision policy says published revisions occur at a net change of at least 4 Bcf in a region or the Lower 48; unscheduled releases require at least 10 Bcf under the documented policy.
- Since November 2015, a separate revisions/reclassifications file is updated with the original estimate prior to each published revision and the accompanying note. This offers a plausible route to reconstruct first-published values from the current history plus the revision log, but the actual workbook schema, completeness and reconstruction order must be verified before acceptance.
- The five-region history before 2015-11-19 was derived/backcast from the former three-region data. The 2018 sample added explicit South Central salt/nonsalt reporting and a Pacific census; a 2024 sample reselection introduces another comparability boundary.
- The candidate target is EIA's daily Henry Hub spot-price series. EIA's definitions page identifies Refinitiv as the spot-price source. EIA states that NYMEX futures history is unavailable after 2024-04-05, so a long-history test must not silently use the stale futures series.

Official references:
- [WNGSR release schedule](https://ir.eia.gov/ngs/schedule.html)
- [Revision policy and historical revision file](https://ir.eia.gov/ngs/revisions.html)
- [WNGSR methodology](https://ir.eia.gov/ngs/methodology.html)
- [2024 sample reselection comparison](https://ir.eia.gov/ngs/samplechanges2024.html)
- [2020–2022 performance evaluation](https://ir.eia.gov/ngs/wngsrevaluation_2024.pdf)
- [Daily Henry Hub spot prices](https://www.eia.gov/dnav/ng/hist/rngwhhdD.htm)
- [Spot/futures series definitions and source](https://www.eia.gov/dnav/ng/TblDefs/ng_pri_fut_tbldef2.asp)

## IMPLEMENTATION

A bounded metadata-only source-preflight capability was added:
- Exact owner-authenticated PR #15 command: `/qfr-preflight-eia-ngs-regional-storage-source`.
- Fixed target: `.github/workflows/eia-ngs-regional-storage-source-preflight.yml`.
- Script: `research/eia_ngs_source_preflight.py`.
- Deterministic tests: `research/test_eia_ngs_source_preflight.py`.
- The workflow checks out the exact authorized source SHA, validates the control-PR provenance, installs pinned `xlrd==2.0.2`, runs deterministic tests before network retrieval, fetches bounded official EIA workbooks/HTML, and emits hashes plus coverage/schema metadata only.
- A separate least-privilege persistence job commits the manifest only if `main` still equals the dispatched source SHA. If main advances, the artifact remains available and no stale branch update is attempted.
- The source screen deliberately returns `source_acceptance=NOT_ACCEPTED`. A successful download is not source acceptance and cannot authorize a model or backtest.

## HYPOTHESIS / RANKING

The registry records the candidate as IDEA — NOT ADMITTED / SOURCE PREFLIGHT PENDING, with no timebox. No preregistration, model implementation, empirical-result inspection, backtest or strategy ranking was performed. Admission requires successful first-release reconstruction, a defensible 2015/2018/2024 regime policy, target-series vintage/release alignment, and a focused novelty review.

## DAILY KPI

**2026-12-01: SATISFIED** by H.4.1 run #46545607461. The source-only EIA preflight is not counted as another backtest. No duplicate or cosmetic experiment was launched.

## VERIFIED / UNVERIFIED

**VERIFIED:** current main SHA and tree; H.4.1 run and persisted metrics; final admission-guard success; official EIA documentation for schedule, regions, revisions, historical methodology and target-source definitions; literature screen; source-preflight code, tests and fixed bridge command committed together.

**UNVERIFIED / PENDING:** actual runner retrieval and schema of the EIA XLS workbooks; whether the revision file is complete enough to reconstruct every published first-release value; treatment of all historical sample breaks; target-series revision/vintage policy; exact target release alignment; novelty of the regional-dispersion increment.

## RESEARCH VS. OPERATIONS

The research output was a new source-feasibility direction and a bounded test harness, not an empirical finding. Most implementation effort established reproducible provenance and fail-closed source acceptance. No paid data, secrets, live orders or capital deployment were used.

## NEXT

1. Inspect PR #15 and Actions for equivalent runs; post the exact EIA source-preflight command once.
2. Verify bridge actor/PR/command checks, idempotency reaction, target `workflow_dispatch` event, exact source SHA, both jobs and persisted manifest.
3. If the source preflight completes, independently inspect workbook schemas, revision dates/original values, 2024 sample transition and Henry Hub spot coverage. Keep source NOT_ACCEPTED until first-release reconstruction and target alignment are demonstrated.
4. If the source is infeasible, record the exact blocker and close the candidate INCONCLUSIVE/INFEASIBLE; do not fit a model to current-vintage storage data.
5. If all gates pass, freeze a new difficulty-adjusted timebox and preregister the exact feature, target, timing, sample, baseline, purges and falsification criteria before implementation.
6. Keep the 2026-12-01 daily KPI satisfied; do not manufacture another run.


## INITIAL CI FAILURE AND SAME-SESSION CORRECTION

The first admission-guard run for the new source-preflight commit, [#46553560129](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46553560129), exposed three deterministic-test/compatibility issues before any external source retrieval:

1. The seven-row synthetic spot-price fixture was below the production parser's 100-observation minimum. The parser now exposes a test-only configurable minimum while retaining the 100-observation production default; the fixture explicitly requests one observation and asserts that the default still rejects the small sample.
2. The bridge's CFTC duplicate-suppression branch had been combined with the new EIA branch, breaking two existing CFTC contract tests. The CFTC branch and its exact message were restored unchanged; EIA now has a separate fixed-target duplicate-suppression and provenance-payload branch.
3. The EIA bridge regression tests now assert both dedicated branches and both duplicate-suppression messages.

The corrections are committed in ordinary, unmarked commits. No source-preflight dispatch occurred before deterministic CI was repaired. Final admission-guard revalidation is pending.


## FIRST RUNNER SOURCE PREFLIGHT — 2026-12-01

The fixed PR #15 command was posted as comment [7297576720](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/pull/15#issuecomment-7297576720). The bridge run [#46553858260](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46553858260) succeeded and added the rocket idempotency reaction. The target run [#46553870666](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46553870666) was a workflow_dispatch on main, with run-name/source SHA 60e319b79cace08cca9427d82b0db5ea5740984d; exact checkout and provenance checks passed. Both the preflight and persistence jobs passed, and the metadata-only manifest was committed at [preflight.json](../../generated/eia-ngs-regional-storage-source-preflight/46553870666/preflight.json).

Observed source coverage:
- Current WNGSR CSV: report week ending 2026-11-20, released 2026-11-25 at 12:00 p.m. America/New_York; eight rows (five regions, South Central salt/nonsalt, Lower 48 total).
- Current history workbook: two sheets, 889 rows each, 2010-01-01 through 2026-11-20; EIA explicitly warns the workbook contains both data and derived estimates and says official five-region estimates began with week ending 2015-11-06.
- Revisions/reclassifications workbook: one original_data sheet, 567 rows, 11 columns; 565 unique week-ending dates from 2015-06-19 through 2026-04-10; columns include Source, five regional stock fields, South Central salt/nonsalt, Lower 48 total and Explanation. Two duplicate week-ending dates require explicit row-order interpretation.
- Sampling-variability workbook: two sheets, 614 rows each, 2015-04-10 through 2026-11-20.
- Henry Hub daily spot-price history: 7,505 observations from 1997-01-07 through 2026-11-24, zero duplicate dates and zero nonpositive values. EIA's definitions page identifies Refinitiv as the spot-price source.

All ten structural/documentation checks passed. This establishes that the official files and a long target history are retrievable and parseable; it does not establish first-release reconstruction. Source acceptance remains NOT_ACCEPTED. The revision workbook's 565 unique dates may form a continuous weekly panel, but actual gaps, duplicate-date rows, explanations and original-vs-current values are being inspected in a follow-up metadata-only audit. The target is a current-vintage spot-price archive, not an immutable target-vintage panel.
