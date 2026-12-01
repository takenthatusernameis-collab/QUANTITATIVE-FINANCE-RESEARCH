# CFTC Cleared Margin Reports — bounded source preflight

- **Status:** CLOSED — INCONCLUSIVE/INFEASIBLE; source acceptance NOT_ACCEPTED; candidate remains IDEA — NOT ADMITTED
- **Candidate ID:** QFR-2026-12-01-CCP-MARGIN-VIX-01
- **Difficulty:** LOW
- **Start (UTC):** 2026-12-01T18:59:04Z
- **Maximum substantive cycles:** 2
- **Hard implementation deadline (UTC):** 2026-12-02T18:59:04Z
- **Hard final conclusion deadline (UTC):** 2026-12-03T18:59:04Z
- **Closed (UTC):** 2026-12-01T21:04:05Z
- **Cycles used:** 2/2
- **Final disposition:** INCONCLUSIVE/INFEASIBLE for this exact source route; no performance conclusion.

## Candidate question — not admitted

Do month-end changes in aggregate initial-margin requirements across the CFTC-reported derivatives-clearing panel add information about the next-21-session average Cboe VIX beyond lagged VIX and recent VIX dynamics?

This is a candidate forecasting question only. It is not a causal claim, trading strategy or research admission. No model fitting, backtest, ranking or holdout inspection is authorized by this task.

## Why this source is worth screening

The official [CFTC Cleared Margin Reports page](https://www.cftc.gov/MarketReports/ClearedMarginReports/index.htm) states:

- DCOs are required to file daily initial-margin reports with the CFTC.
- Public aggregate initial-margin summaries cover CME, Eurex, ICC, ICUS, ICEU, LCH Ltd. and LCH SA.
- The public summary is generally updated within ten business days after month-end.
- Once posted, the CFTC does not revise that report to reflect subsequently received amendments.
- The cumulative report begins in December 2013 and extends through the month of issue.

The current page links an October 2026 PDF and Excel workbook. This provides a potential maximum of 155 month-end observations through October 2026, before gaps and timing filters. This count is arithmetic from the stated coverage, not a verified observation count.

Important composition changes already disclosed by the source:
- Eurex IRS is included in monthly totals beginning January 2020.
- CME exited CDS clearing on March 16, 2018.
- ICEU exited CDS clearing on October 27, 2023.

The proposed target is the official [Cboe VIX daily close history](https://www.cboe.com/tradable-products/vix/vix-historical-data). VIX is implied volatility, not realized variance.

## Cycle 1 — retrieve and structurally audit the official source

Use a fixed, read-only GitHub-hosted Actions workflow on the exact triggering commit. Do not guess historical file URLs or treat the current cumulative workbook as a first-release archive.

1. Retrieve the currently linked official Excel workbook and PDF. Record exact URLs, retrieval timestamps, HTTP status, content type, byte size and SHA-256.
2. Discover whether official historical monthly report snapshots exist for representative dates across the source's structural eras. Use only links discovered from official CFTC pages or an independently verified official index; do not synthesize URL patterns.
3. Inspect workbook sheets, row/column definitions, date semantics, units, asset-class categories, DCO coverage, nulls, duplicate dates and arithmetic consistency. Keep raw workbooks outside Git; persist only manifests and bounded diagnostics.
4. If multiple monthly snapshots exist, compare overlapping historical observations to determine whether the cumulative history is immutable, revised, reclassified or reconstituted in later reports.
5. Quantify the effect of the 2018, 2020 and 2023 DCO composition changes. Do not compare raw totals across incompatible panel definitions without an explicit, source-supported reconciliation.
6. Establish the actual publication date/time for each month or a documented conservative upper bound. The phrase "generally within ten business days" is not, by itself, a verified hard availability bound.

## Cycle 2 — target, timing and acceptance decision

1. Retrieve the official Cboe VIX daily history through an authorized runner. Verify schema, coverage, missingness, duplicate dates, timezone/close convention and source terms. Do not substitute an unofficial mirror.
2. Reconstruct the earliest defensible forecast origin after each margin report became public. The target's first observation must be strictly after the publication time. Apply the relevant U.S. market holiday calendar.
3. Count complete monthly origins after source, timing, target and boundary filters. A minimum of 120 usable monthly origins is required for this low-complexity candidate screen; report the exact count and exclusions.
4. Review the literature specifically for whether aggregate multi-DCO margin changes have already been tested as incremental predictors of subsequent implied volatility after controlling for current and recent volatility. The quick screen found adjacent procyclicality and market-effects literature, not proof of novelty.
5. Persist a machine-readable manifest with separate execution status and source acceptance. A completed download with unresolved vintages or timing is NOT_ACCEPTED, not a green source acceptance.

## Source acceptance gates

All are required before any hypothesis admission:

- Exact official source provenance, reproducible workbook hashes and verified schema.
- Historical snapshot coverage sufficient to reconstruct what was publicly known at each origin; later cumulative files must not silently replace earlier vintages.
- Exact publication dates/times or a defensible conservative availability bound for the full historical sample.
- No unexplained gaps, duplicates, category changes or DCO composition breaks; all exclusions quantified.
- Verified Cboe target history, terms, close convention and strictly post-publication target windows.
- At least 120 complete monthly origins after all filters.
- A written novelty review and an explicit distinction from prior margin-procyclicality studies.

## Stop rules and boundaries

- No model, backtest, preregistration, strategy ranking or holdout inspection during this source task.
- Do not purchase paid data or use a non-official mirror as a substitute.
- Do not infer first-release availability from file modification time alone.
- Do not infer that a later cumulative workbook preserves historical values merely because the CFTC says each posted report is not revised; verify snapshot behavior.
- Do not combine incompatible DCO panels or silently fill missing values.
- If historical snapshots or publication timing cannot be established within the timebox, close this exact route INCONCLUSIVE/INFEASIBLE. Do not extend or weaken the gates.
- If source acceptance passes, a separate novelty decision and new preregistration with its own difficulty-adjusted hypothesis timebox are required before any model or empirical result inspection.

## Existing adjacent literature for the novelty review

- [Glasserman and Wu, Persistence and Procyclicality in Margin Requirements](https://www.financialresearch.gov/working-papers/2017/02/21/persistence-and-procyclicality-in-margin-requirements/)
- [Abruzzo and Park, An Empirical Analysis of Futures Margin Changes](https://www.federalreserve.gov/econres/feds/an-empirical-analysis-of-futures-margin-changes-determinants-and-policy-implications.htm)
- [Daskalaki and Skiadopoulos, The Effects of Margin Changes on Commodity Futures Markets](https://econpapers.repec.org/paper/qmwqmwecw/736.htm)

These establish adjacent mechanisms, not the novelty or validity of this candidate.

## Cycle 1 result — completed

The exact-SHA runner [#46744044327](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46744044327) completed successfully through the PR #15 bridge. The official index exposed one complete monthly pair only: October 2026. The current workbook contained 155 monthly observations from 2013-12-31 through 2026-10-30, with no missing month slots or duplicate dates. It had one sheet and 14 columns. The PDF contained six pages and confirmed month-end data and documented DCO composition changes. The official Cboe VIX CSV contained 9,327 unique daily closes from 1990-01-02 through 2026-11-30, with no missing/invalid close values or duplicate dates.

## Cycle 2 result — completed

The exact-SHA runner [#46744664725](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46744664725) completed successfully and persisted the final [machine-readable manifest](../reports/generated/cftc-cleared-margin-source-preflight/46744664725/preflight.json). Eleven deterministic source-preflight tests passed.

The workbook's 155 monthly dates reconcile to all 155 expected month slots. Descriptive component changes around the documented panel transitions were:

- CME CDS exit: 2018-02-28 to 2018-03-31 — total +2.97%, futures -0.68%, CDS +6.19%, IRS +5.64%.
- Eurex IRS inclusion: 2019-12-31 to 2020-01-31 — total +7.07%, IRS +13.58%.
- ICEU CDS exit: 2023-09-29 to 2023-10-31 — total -1.27%, CDS -1.12%, IRS -2.32%.

These are descriptive adjacent-month changes, not isolated DCO effects. The workbook has no DCO-level decomposition and no explicit unit label. The PDF chart uses billions, but the workbook's raw unit mapping was not independently reconciled. The current index exposes no multi-month historical snapshot archive. CFTC's “generally within ten business days” statement is not a hard publication bound. The Cboe daily CSV does not identify the exact close timestamp/time zone per row; the separate Cboe product specification and 2021 dissemination notice document a 16:15 ET/16:15:15 ET end-time regime, but the CSV-to-timestamp mapping remains unverified.

## Final disposition

**CLOSED — INCONCLUSIVE/INFEASIBLE for this exact route.** The source is not accepted and the candidate is not admitted. The missing historical vintages, hard publication-time bound, DCO-level decomposition and explicit unit mapping prevent a defensible point-in-time feature series. The target is structurally complete but its exact daily timestamp mapping remains unresolved. The raw 155-month count is not an accepted usable-origin count.

The final post-closure admission guard [#46745438119](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46745438119) passed 359 tests with seven optional-dependency skips, including the closed-route regression. No model, backtest, ranking, paid data acquisition or trading activity occurred. Retain the source parser, deterministic tests and metadata manifests for audit. Retire the PR #15 command and the manually dispatchable workflow; do not retry this unchanged route. Any materially different information set or target requires a new candidate identity and admission decision.

