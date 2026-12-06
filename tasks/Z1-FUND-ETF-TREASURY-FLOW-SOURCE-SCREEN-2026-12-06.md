# Z.1 Fund-Flow Composition Source Screen — 2026-12-06

## Status

**ACTIVE — CYCLE 1/2 COMPLETE; UNADMITTED; SOURCE ACCEPTANCE NOT ESTABLISHED**

- Candidate: `CAND-2026-12-05-Z1-FUND-ETF-TREASURY-FLOW-COMPOSITION-CURVE-VOL`
- Start: 2026-12-06T21:24:00Z
- Difficulty: LOW
- Maximum substantive cycles: 2
- Implementation deadline: 2026-12-08T21:24:00Z
- Final conclusion deadline: 2026-12-08T21:24:00Z
- Cycle 1 completed: 2026-12-06T21:24:00Z
- Cycle 2 is reserved for a materially different historical-PDF/vintage route and target audit; no unchanged ZIP retry.

## Question under screen

Can the divergence between quarterly net Treasury acquisitions by mutual funds and exchange-traded funds be reconstructed from public, dated Federal Reserve Z.1 releases with enough comparable, point-in-time observations to support a future test of subsequent Treasury curve realized variance?

This is a source-only feasibility screen. It does not admit a hypothesis or authorize model implementation/backtesting.

## Candidate feature and target

- Feature candidates: quarterly transactions in Treasury securities by mutual funds and ETFs, currently identified as FA653061105 and FA563061103 in Z.1 table F3.2.t. Do not assume identifiers or table labels are stable across all historical eras.
- Proposed composition feature: a preregistered difference or normalized divergence between the two investor-class flow measures. Exact construction is not selected until units, signs, seasonal treatment and series continuity are verified.
- Candidate target: forward daily Treasury par-yield curve realized variance, computed strictly after each public release timestamp. Daily Treasury rates are not themselves a total-return series. Do not substitute equity or ETF returns for a Treasury-yield target.

## Frozen source-screen acceptance criteria

1. **Dated release coverage:** enumerate dated Z.1 releases and identify the earliest vintage containing both feature series or equivalent table rows. Distinguish PDF-only, HTML, CSV/ZIP and preview packages.
2. **Historical identity:** verify exact series labels, units, sign conventions, table numbers, sector definitions and mapping across every documented structural break. The 2026 Q1 release renumbered Z.1 tables; table numbers must not be treated as stable identifiers.
3. **Vintage integrity:** use only the dated release available at each forecast origin. Current-vintage series or FRED observations alone do not prove historical first-release values. Record corrections, reposts and revisions.
4. **Publication timing:** establish exact public release dates/times from official dated pages or release notices. Do not infer publication time from quarter-end, file metadata or a generic schedule.
5. **Sample adequacy:** count usable non-overlapping forecast origins after publication lag, missingness and target alignment. If the full archive cannot support a defensible sample, state that explicitly; do not lower the threshold after seeing coverage.
6. **Target acceptance:** verify a free, legally usable daily Treasury-yield target with adequate history, consistent tenor definitions, publication timing, revision treatment and a target window strictly after each feature release.
7. **Novelty:** compare with the registry and literature on Treasury auction demand, reserve supply, investor holdings, fund flows and Treasury-market volatility. A renamed aggregate-flow feature is not a distinct mechanism.
8. **Reproducibility:** record exact URLs, release dates, retrieval status, hashes for any bytes actually obtained, schema, exclusions and unknowns.

## Cycle 1 evidence — 2026-12-06

Official Federal Reserve release-date page:
https://www.federalreserve.gov/releases/z1/release-dates.htm

- The release archive lists dated quarterly releases back to 2000, but the older portion is largely PDF-only.
- The archive's first observed dated CSV/ZIP release is 2016:Q1, dated 2016-06-17. Earlier entries around 2015:Q4 and before expose HTML/PDF but no CSV link in the release-date index.
- The 2016-06-17 CSV ZIP and 2024-12-12 CSV ZIP links both returned an internal retrieval error through the available browser reader. No ZIP bytes or checksums were obtained in this cycle.
- Current Z.1 table F3.2.t (September 11, 2026 release) displays FA653061105 (mutual funds) and FA563061103 (exchange-traded funds) as distinct Treasury-security transaction rows. The Federal Reserve Series Analyzer also identifies those codes as components of a broader non-MMF investment-fund aggregate.
- The June 11, 2026 release renumbered Z.1 tables and published a mapping CSV. The series identifiers above are present in the September 2026 table, but continuity across older releases is not yet verified.
- The November 30, 2026 Q3 preview is not a released vintage and must not be used as if it were public data for a forecast origin. The next release is scheduled for December 10, 2026.
- The dated archive suggests only about 42 CSV-era quarterly releases from 2016:Q1 through 2026:Q2. This is a preliminary count from the archive index, not a final accepted sample. Older PDF vintages may extend the sample, but parsing and series comparability are unverified.
- Z.1 release timing is generally in the second week of March, June, September and December, but this generic schedule is not a substitute for each release's exact public date/time.
- The current release page says the data include transactions and levels across sectors and instruments. The 2026 Q1 release changed table numbering and the release package structure; official announcements describe these changes.
- No historical vintage values, complete series rows, missingness counts, target alignment, or licence/terms conclusions were established in Cycle 1.

Official references:
- Release dates: https://www.federalreserve.gov/releases/z1/release-dates.htm
- Current release: https://www.federalreserve.gov/releases/z1/
- DDP announcements: https://www.federalreserve.gov/feeds/datadownload.html
- Series Analyzer: https://www.federalreserve.gov/apps/fof/SeriesAnalyzer.aspx
- Daily Treasury rates: https://home.treasury.gov/resource-center/data-chart-center/interest-rates

## Cycle 2 — required work

Use a materially different route from the inaccessible CSV ZIPs:

1. Select representative dated PDFs from pre-2016 releases spanning early, middle and late archive eras. Verify that the relevant investor-class Treasury transaction rows can be extracted and compare labels, units and definitions.
2. Inspect the official table-mapping and release-change notes around 2026 Q1 and earlier material revisions.
3. Determine whether the PDF archive can extend both series far enough to produce at least 120 non-overlapping quarterly origins, or establish a different defensible minimum before examining any target performance.
4. Verify the exact publication timestamps and whether each PDF/HTML release page preserves the original public vintage.
5. Audit the daily Treasury-yield target's availability, tenor continuity, history and revision policy.
6. Complete novelty/multiplicity review against the existing Treasury and investor-flow hypothesis family.
7. If any hard criterion fails, close this candidate INCONCLUSIVE/INFEASIBLE and preserve the evidence. Do not retry the same inaccessible ZIPs, use current-vintage values as historical vintages, or substitute a different target under this identity.

## Explicit prohibitions

- No model, parameter fitting, forecast, backtest or holdout inspection.
- No paid data, new credentials, new workflow, new runner, bridge command or PR #15 modification.
- No weakening of sample, vintage, publication-time or target standards.
- No live trading or capital deployment.
- No ChatGPT/app automation schedule changes.

## Daily KPI

The 2026-12-06 daily real-data backtest target was **not met**. This source screen does not count as a backtest. Preserve the miss honestly; do not manufacture a run.

## Current cycle decision

Cycle 1 establishes that the current series are identifiable in the current release and that dated release pages extend substantially farther back than the CSV ZIP archive. It does **not** establish full-history comparable feature observations or point-in-time target alignment. Proceed to Cycle 2 only through historical PDF vintages and official release documentation.