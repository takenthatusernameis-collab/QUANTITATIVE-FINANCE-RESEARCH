# FINRA Reg SHO Daily Short-Volume Source Preflight

**Candidate ID:** `QFR-2026-12-02-FINRA-OFFEX-SHORT-VOLUME-DISPERSION-INDUSTRY-RV-01`  
**Status:** CLOSED — INCONCLUSIVE / SOURCE NOT ACCEPTED  
**Difficulty:** LOW  
**Start:** 2026-12-02T19:55:29Z  
**Close:** 2026-12-02T20:10:40Z  
**Maximum substantive cycles:** 2 / 2 completed  
**Timebox expiry:** 2026-12-04T19:55:29Z (closed early)  
**Hypothesis stage:** IDEA — NOT ADMITTED  
**Model / backtest:** NOT RUN

## Candidate question (not admitted)

A candidate mechanism was whether cross-sectional dispersion in per-security FINRA off-exchange short-sale execution-volume shares contains incremental information about future cross-industry realized return dispersion beyond the target's own volatility history and the aggregate market-wide short-volume ratio.

This was an idea for novelty review, not a directional claim. FINRA short-sale volume measures executions reported to FINRA trade reporting facilities. It is not short interest, an outstanding net short position, all-exchange consolidated volume, or proof of bearish pressure.

## Cycle 1 — representative historical-file reachability

[Run #46957848310](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46957848310) completed successfully and persisted a [metadata-only manifest](../reports/generated/finra-short-volume-source-preflight/46957848310/preflight.json). Exact-SHA checkout, parser tests and dispatch-contract tests passed.

Sampled 2009-08-03, 2013-01-02, 2018-01-02, 2020-03-16, 2023-08-01, 2025-01-02 and 2026-11-30. Four dates returned HTTP 200; the three earliest returned HTTP 403 with empty bodies. The evidence cannot distinguish an absent object from a policy/access response. The initial parser also incorrectly counted a documented end-of-file record-count trailer as a malformed row; this was corrected in the second cycle.

## Cycle 2 — historical boundary and trailer validation

[Initial cycle-2 run #46959068325](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46959068325) sampled 2019-01-02, 2019-12-31, 2020-01-02, 2021-01-04, 2022-01-03, 2024-01-02 and 2026-11-30. All seven returned HTTP 200. It exposed a parser defect: the FINRA file's final row is a record-count trailer, not a security-level data row. The official file-layout guide specifies this trailer format. See the [FINRA file layout](https://www.finra.org/filing-reporting/trade-reporting/regulation-sho/short-sale-volume-data) and the [documented record-count trailer specification](https://www.finra.org/sites/default/files/2021-03/RegSHO_DailyFileLayout.pdf).

The parser was corrected to normalize empty CSV fields, count data records separately and require exactly one trailer whose count equals the number of security rows. Regression tests cover both matching and mismatched trailers. The admission guard then passed **499 tests** (10 environment-dependent skips; zero failures) on [run #46960159107](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46960159107).

The corrective same-date revalidation [run #46960288042](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46960288042) passed both jobs and persisted the [final metadata-only manifest](../reports/generated/finra-short-volume-source-preflight/46960288042/preflight.json). All seven dates returned HTTP 200, with 7,862–12,376 distinct symbols per file. Every sample had the expected schema, at least 1,000 data records, exactly one valid record-count trailer matching the data-record count, zero invalid rows, zero duplicate date/symbol keys, zero volume-hierarchy violations and no unknown market codes. No raw file or security-level value was persisted.

## Final source disposition

**Technical point-sample feasibility: PASS.** The daily-file URL returned valid, parseable files on seven regular-session dates spanning January 2019 to November 2026. This is point-sampled reachability only.

**Historical completeness: NOT ESTABLISHED.** The seven dates are not a full daily archive inventory. The three older 2009/2013/2018 samples returned HTTP 403 with no body; the cause remains unresolved. No complete index/inventory proving all historical business dates and missing-file handling was established.

**First-publication / revision chronology: NOT ESTABLISHED.** HTTP Last-Modified, ETag and content hashes describe the observed objects, not the original public-availability time or correction history. Some older sampled files carry later Last-Modified dates, so the current objects cannot be treated as point-in-time first releases.

**Data-use terms: NOT ESTABLISHED for this CDN route.** FINRA's Query API equity data terms do not by themselves establish that the same licence applies to these directly downloaded CDN files. No legal inference or redistribution permission is made. Do not retain or redistribute raw security-level FINRA data.

**Novelty: NOT REVIEWED TO ADMISSION STANDARD.** A complete short-sale flow / off-exchange literature review, target-universe match and incremental-feature justification were not completed.

### Decision

Close this exact candidate/source route as **INCONCLUSIVE — SOURCE NOT ACCEPTED**. This is not a performance NO-GO and not evidence against the economic hypothesis. Keep the candidate at IDEA — NOT ADMITTED. No preregistration, target construction, model fit, backtest, holdout inspection, PnL, ranking or trading decision was performed. Do not extend or retry this exact source screen under the same ID. Any materially new source route requires a new candidate ID and timebox.

## Safety and reproducibility

- Only metadata manifests and hashes/counts were persisted; raw source bodies and security-level records were not.
- All actions used exact-SHA checkout and the existing PR #15 fixed-command bridge.
- PR #15 remains open and in draft; it was not merged.
- The app-level ChatGPT scheduled automation was not changed.
