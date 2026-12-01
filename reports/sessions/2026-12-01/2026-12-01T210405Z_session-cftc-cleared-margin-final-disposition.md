# CFTC Cleared Margin Reports — final source-feasibility disposition

- **Disposition:** CLOSED — INCONCLUSIVE/INFEASIBLE for this exact route
- **Source acceptance:** NOT_ACCEPTED
- **Candidate:** IDEA — NOT ADMITTED
- **Cycles:** 2/2 completed
- **Closed (UTC):** 2026-12-01T21:04:05Z

## Execution and provenance

The fixed read-only source runner was initiated through the authenticated PR #15 comment bridge, not through manual Actions dispatch.

| Stage | Run | Result |
|---|---|---|
| Cycle 1 bridge | [#46744025718](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46744025718) | Success |
| Cycle 1 source preflight | [#46744044327](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46744044327) | Completed; source NOT_ACCEPTED |
| Cycle 2 bridge | [#46744646475](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46744646475) | Success |
| Cycle 2 source preflight | [#46744664725](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46744664725) | Completed; source NOT_ACCEPTED |
| Pre-retirement admission CI | [#46744567747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46744567747) | 361 tests passed |
| Final post-closure admission CI | [#46745438119](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46745438119) | 359 tests passed; 7 optional-dependency skips |

The cycle-2 runner executed 11 deterministic source-preflight tests successfully. Both target runs checked out the exact source SHA and persisted metadata-only manifests. The [cycle-2 manifest](../reports/generated/cftc-cleared-margin-source-preflight/46744664725/preflight.json) is the canonical evidence record; the [cycle-1 manifest](../reports/generated/cftc-cleared-margin-source-preflight/46744044327/preflight.json) is retained separately.

## CFTC source findings

The [official CFTC index](https://www.cftc.gov/MarketReports/ClearedMarginReports/index.htm) exposed one complete PDF/Excel pair only, for October 2026. No multi-month historical snapshot archive was discovered on the current official index.

The October 2026 Excel workbook was 32,106 bytes, SHA-256 8914ddd88b4f9544aa08d3cf95b9dfbfe7eb154b189722aaed345b2a1c4626a0. It contained one sheet, 156 rows including the header, 14 columns and 155 monthly observations from 2013-12-31 through 2026-10-30. All 155 expected month slots were present; duplicate date rows were zero.

The workbook columns are Business Date, Total, Futures, CDS, IRS, Customer Futures, House Futures, Customer CDS, House CDS, Customer IRS, House IRS, Top5 % Futures, Top5 % Swaps and Top5 % Total. The workbook itself has no explicit unit label. The six-page October 2026 PDF labels its chart axis in billions and says totals include non-FCM data but exclude excess collateral; it warns not to compare these values with the separate CFTC Financial Data for FCMs series.

The workbook HTTP Last-Modified header was 2026-11-10 17:49:36 GMT; the PDF header was 2026-11-10 17:48:49 GMT. Workbook created/modified properties were 2026-11-09 15:41:47. These are server/file metadata, not verified first-publication timestamps.

The CFTC page says the aggregate summary is generally updated within ten business days of month-end, that once posted the CFTC does not revise the report to reflect later amendments, and that each posted report includes cumulative data from December 2013 through the month of issue. The no-revision statement is useful, but the current index exposes no historical monthly snapshots with which to independently compare the cumulative values. “Generally within ten business days” is not a hard upper bound for every historical month.

## DCO composition and structural changes

The official PDF documents:
- CME exited CDS clearing on 2018-03-16.
- Eurex IRS is included beginning January 2020.
- ICEU exited CDS clearing on 2023-10-27.

The current workbook has aggregate asset-class series but no DCO-level decomposition. The following adjacent-month changes are descriptive only; they cannot be attributed to the DCO event or treated as an isolated composition effect.

| Documented event | Before → after report date | Total | Futures | CDS | IRS |
|---|---|---:|---:|---:|---:|
| CME CDS exit | 2018-02-28 → 2018-03-31 | +2.97% | -0.68% | +6.19% | +5.64% |
| Eurex IRS inclusion | 2019-12-31 → 2020-01-31 | +7.07% | +0.56% | +3.57% | +13.58% |
| ICEU CDS exit | 2023-09-29 → 2023-10-31 | -1.27% | -0.30% | -1.12% | -2.32% |

These changes combine market variation, other clearing members/DCOs and any composition effects. No causal or isolated panel effect is inferred.

## Cboe VIX target findings

The official [Cboe VIX historical-data page](https://www.cboe.com/tradable-products/vix/vix-historical-data) links the daily VIX history CSV. The runner parsed 9,327 unique daily closes from 1990-01-02 through 2026-11-30, with zero duplicate dates and zero missing/invalid close values. The landing page describes the file as daily closing values.

The exact timestamp mapping for each CSV close is not stated on that landing page. Cboe's [VIX product specifications](https://www.cboe.com/tradable-products/vix/vix-options/specifications/) describe index calculation through 3:15 p.m. Central (4:15 p.m. Eastern). Cboe's [2021 dissemination notice](https://datashop.cboe.com/new-product-launch-high-level-option-sentiment-10222021) states that the VIX spot-value dissemination end time changed from 16:15:00 ET to 16:15:15 ET effective 2021-09-27. This creates a target timestamp regime that still needs to be reconciled to the historical CSV's daily CLOSE field.

## Final acceptance decision

The raw monthly count of 155 exceeds the task's 120-origin minimum, but it is not an accepted point-in-time origin count. The following gates remain unresolved:

1. No multi-month official historical snapshot archive was discovered; the current cumulative workbook does not independently prove what was available at each historical origin.
2. Exact historical publication timestamps or a hard conservative availability bound were not established.
3. Aggregate asset-class totals cannot isolate the 2018, 2020 and 2023 DCO composition effects.
4. The workbook has no explicit unit label; the PDF chart uses billions, but the raw workbook unit mapping was not independently reconciled.
5. The VIX daily CSV's exact timestamp/time-zone mapping remains unverified.

Therefore the exact source route is closed INCONCLUSIVE/INFEASIBLE. This is not a predictive-performance NO-GO. No hypothesis was admitted, no model was fitted, no backtest or ranking was run, and no holdout was inspected.

The CFTC source parser, deterministic tests and manifests remain for audit. The PR #15 command and manually dispatchable workflow were retired to prevent repeated execution of the unchanged route. A materially different source/vintage/target route requires a new candidate identity, source review and separate admission decision.

The final mainline commit after route retirement is 56dec10054c463ed34ae9981d33acc46681577bb. The post-closure admission guard passed 359 tests with seven optional-dependency skips. No paid data, new credentials, live trading or capital deployment was used.
