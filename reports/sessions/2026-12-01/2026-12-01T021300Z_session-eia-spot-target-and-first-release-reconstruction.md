# EIA regional storage source preflight — first-release reconstruction and spot-target replacement

**Date:** 2026-12-01 (UTC)
**Source commit:** [c7ae8635](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/9b21b74c4fbc41ae2c7a616cd84bef3120b4a84c)
**Final preflight:** [run 46561563765](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46561563765) — success; manifest persisted at `reports/generated/eia-ngs-regional-storage-source-preflight/46561563765/preflight.json`
**Final admission guard:** [run 46561490195](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46561490195) — success, 255 deterministic tests
**Candidate:** `QFR-2026-12-01-EIA-REGIONAL-STORAGE-SHOCK-GAS-SPOT-VOL-01`
**Disposition:** IDEA / NOT ADMITTED. Source-only work; no preregistration, timebox, model or backtest.

## Executive result

The prior NYMEX constant-maturity target was not suitable as the primary target: it was synthetic, non-executable, ended on 2024-04-05 and supplied only 259 complete forecast windows. The code now evaluates the longer EIA daily Henry Hub spot series as an outcome-only target while retaining the NYMEX construction only as a shorter diagnostic cross-check.

The first-release feature panel is now explicitly reconstructed from EIA's revision workbook rather than current-history values. The final source preflight completed successfully, but `source_acceptance=NOT_ACCEPTED` and `backtest_status=NOT_RUN` remain intentional because the Refinitiv assessment clock/revision policy and exact historical WNGSR release calendar are not fully established.

## First-release feature panel

The revision workbook contains 565 unique, contiguous weekly EIA-912 rows from 2015-06-19 through 2026-04-10. The five-region panel begins at the first regular five-region report, week ending 2015-11-13; 21 earlier historical-backfill/special-transition rows are excluded.

- Eligible original-estimate rows: **544** (2015-11-13–2026-04-10)
- Duplicate dates / weekly gaps: **0 / 0**
- Missing or invalid five-region values: **0**
- Non-EIA-912 rows: **0**
- Canonical first-release panel SHA-256: `1fa5280aa9806cf2831f108c9a88b38243ac8f6da251698e94877c8ca81e4aeb`

The previous current-vs-original audit compared 4,520 numeric cells; **233 differed (5.1549%)**. This confirms that current-history values must not be substituted for the original-estimate panel. The 32 later current-history weeks after 2026-04-10 have no matching original-estimate vintage and are excluded rather than backfilled.

First-release sample regimes are explicit:

| First-release regime | Rows |
|---|---:|
| 2015 sample | 139 |
| 2018 transition, still first-published on 2015 sample (week endings 2018-07-13–2018-08-31) | 8 |
| 2018 sample | 315 |
| 2024 transition, still first-published on 2018 sample (week endings 2024-09-20–2024-11-08) | 8 |
| 2024 sample | 74 |

The official EIA transition notes explain that the 2018 and 2024 eight-week periods were subsequently revised to blended estimates. The first-release feature panel preserves the values published at the time. A frozen sensitivity excluding both transition periods is still required before admission.

Sources: [EIA 2018 sample transition](https://ir.eia.gov/ngs/samplechanges2018.html), [EIA 2024 sample transition](https://ir.eia.gov/ngs/samplechanges2024.html), [EIA revision policy](https://ir.eia.gov/ngs/revisions.html).

## Henry Hub spot target audit

The live EIA daily Henry Hub spot page parsed **7,505 observations** from 1997-01-07 through 2026-11-24, with zero duplicate dates and zero nonpositive values. EIA defines spot as a one-time open-market transaction for immediate delivery and identifies Refinitiv (LSEG) as the source; it does not specify the daily assessment cutoff in the definitions page.

The provisional target uses the release-date price as a baseline, followed by the next five weekday observations (Friday through the following Thursday), producing five squared log changes. This avoids treating an uncertain same-day spot observation as a predictor and keeps the target strictly outcome-only. It is a target-alignment hypothesis, not a verified Refinitiv timestamp convention.

- Complete five-session windows: **325**
- First window: week ending 2015-11-27; release 2015-12-03; target 2015-12-04–2015-12-10
- Last window: week ending 2026-04-10; release 2026-04-16; target 2026-04-17–2026-04-23
- Holiday/special-schedule exclusions: **210**
- Missing/incomplete spot target windows: **9**
- Duplicate weeks / missing regional values / outside target history: **0 / 0 / 0**
- Transition windows retained and explicitly labeled: **10**
- Canonical target-window SHA-256: `311abf36f64af5e72083fa54fc900865deaa23291a2f504d0c76b8d1a4c5da8f`

The target is current-vintage, non-executable and outcome-only. The exact Refinitiv assessment clock, daily observation's transaction/assessment cutoff and historical revision policy are not pinned. A third-party series note reports that EIA's daily spot series is published with a lag of a few days and may revise recent observations, but this is not an authoritative Refinitiv methodology statement. Platts documents a next-day gas trading deadline, but Platts is not the EIA/Refinitiv source and its assessment timing must not be transferred to this series.

Sources: [EIA Henry Hub daily series](https://www.eia.gov/dnav/ng/hist/rngwhhdD.htm), [EIA definitions/source note](https://www.eia.gov/dnav/ng/TblDefs/ng_pri_fut_tbldef2.asp), [CK Economics series note](https://www.ckeconomics.com/series/ds/henry-hub-natural-gas-price), [Platts Henry Hub methodology](https://www.spglobal.com/energy/en/pricing-benchmarks/assessments/natural-gas/henry-hub-natural-gas-price-explained).

## NYMEX cross-check

The official EIA Contract 1/2/3 pages support a synthetic 45-calendar-day constant-maturity interpolation with 2,115 observations from 2015-11-18 through 2024-04-05 and 259 complete forecast windows. EIA documents the official NYMEX close at 2:30 p.m. ET, after the regular 10:30 a.m. Thursday WNGSR release. This is a useful timing cross-check but is not a directly executable contract or the chosen physical spot target.

## Source acceptance and research decision

All 20 structural/source acceptance checks in the completed preflight are true, including explicit checks for EIA's spot-price definition and Refinitiv source attribution. This means the bounded parser, workbook reconstruction, target-window construction and documentation checks completed; it does **not** mean the candidate passed the remaining research gates.

The candidate remains **NOT ACCEPTED / NOT ADMITTED** for four reasons:

1. The Refinitiv spot assessment clock and historical revision policy are not independently pinned. The current-vintage spot series is an outcome only, but the event-time definition needs a source-specific confirmation or a materially different target source.
2. Historical WNGSR release dates are approximated from the regular Thursday schedule. The conservative holiday filter excludes 210 windows, but does not reconstruct every weather/special release exception from the actual historical release record.
3. The 2018 and 2024 transition periods need a frozen exclusion sensitivity and regime-aware evaluation.
4. Novelty must be established beyond national storage surprise, seasonality and recent Henry Hub spot volatility; prior work already studies aggregate inventory and storage-announcement volatility.

No hypothesis was admitted and no empirical forecast was run. The 2026-12-01 daily backtest minimum was already met by the separate H.4.1 Treasury-curve volatility run [46545607461](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46545607461).

## Engineering and CI history

The new code adds:

- First-release panel extraction from the revision workbook, with contiguous-weekly, unique-date, source and regional-value gates plus a canonical hash.
- Explicit 2015, 2018-transition, 2018, 2024-transition and 2024 first-release regime labels.
- A five-session Henry Hub spot outcome-window audit.
- Regression coverage for original-value selection, duplicate/gap rejection, transition labels, next-session alignment and incomplete-window rejection.
- The synthetic NYMEX target retained only as a diagnostic cross-check.

The first guard attempt [46560529184](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46560529184) exposed test-fixture defects (sparse rows where a contiguous archive was required, missing explanation fields in duplicate fixtures, and an outdated 2018-transition expectation). These were corrected immediately. The subsequent [46561490195](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46561490195) passed the full 255-test deterministic suite. The authorized exact-SHA source preflight [46561563765](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46561563765) then passed both execution and evidence-persistence jobs.

## Next bounded work

1. Search for an authoritative Refinitiv/LSEG description of the Henry Hub daily spot series' trade-date/delivery-date convention and historical revisions. If unavailable, replace the target source in-session with a materially different source whose event timing can be verified; do not silently assume Platts timing applies.
2. Reconstruct actual historical WNGSR publication dates from official release records or a reproducible release-calendar source; keep ambiguous dates excluded.
3. Freeze and test transition-exclusion sensitivities for 2018 and 2024.
4. Re-run the bounded source preflight only after a material source/calendar change. Do not admit or backtest until these gates and the novelty review pass.

No live trading, capital deployment, strategy ranking or PnL claim is involved.
