# Cboe Market-Volume Source Preflight — 2026-11-29

## Objective

Evaluate whether Cboe's public historical U.S. equities market-volume archive is a feasible input for a distinct, aggregate market-structure forecasting hypothesis. This was a source-feasibility and novelty screen only; no hypothesis was admitted and no model or backtest was run.

## Research and novelty screen

The proposed mechanism is narrower than a generic dark-trading or volume/volatility study: use lagged, market-wide market-center notional shares and concentration measures to test whether the routing/venue structure contains incremental information about subsequent broad-market realized variance beyond an autoregressive volatility and total-turnover baseline.

Related literature materially limits any novelty claim:

- Buti, Rindi and Werner, **Diving into Dark Pools** (2022), study U.S. dark trading in 2009 and 2020 and report that the relationship with market quality varies across periods and trading categories. Their evidence also shows dark trading responds to market conditions, so a contemporaneous association is endogenous rather than a causal effect. https://doi.org/10.1111/fima.12395
- Farley, Kelley and Puckett, **Dark Trading Volume and Market Quality: A Natural Experiment** (2025), exploit a 34% reduction in dark trading and find no economically or statistically meaningful change in several trading-cost measures. This is a warning against assuming a stable causal relationship. https://doi.org/10.1016/j.jcorpfin.2025.102742
- Haslag and Ringgenberg, **The Demise of the NYSE and Nasdaq: Market Quality in the Age of Market Fragmentation** (2023), examine fragmentation and market quality, with heterogeneous benefits across stock sizes. https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/demise-of-the-nyse-and-nasdaq-market-quality-in-the-age-of-market-fragmentation/ACAA6DEC62544FDD92FC4BBC040E1095

The aggregate daily predictive framing appears distinguishable from the security-level market-quality questions in these studies, but this is not a completed systematic literature review. The candidate remains an unadmitted IDEA until data timing, vintage and target alignment are accepted. Any eventual test must use strictly lagged features, a frozen specification, a chronological untouched test period and a strong autoregressive volatility/turnover baseline. No causal claim is implied.

## Official source description

Cboe states that its annual historical files cover U.S. equity exchanges and trade-reporting facilities from January 2009 and contain daily shares, notional value and trade counts by market participant and tape (A/B/C). The publisher says the data are based on UTDF and CTS consolidated feeds and are believed reliable but not guaranteed.

- Official landing page: https://www.cboe.com/markets/us/equities/market-statistics/historical-market-volume
- Annual archive template: https://cdn.cboe.com/resources/us/equities/market-statistics/historical-market-volume/market_history_{year}.csv

Cboe explains that notional value is execution price multiplied by shares traded and describes it as a better representation of the amount of risk changing hands than share count alone.

## First bounded preflight — verified

- Workflow run: [46298366298](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46298366298)
- Source commit executed: `e805fd8598dc36283dad09eb9ac9413ad1ac2b66`
- Both `preflight` and `persist-evidence` jobs completed successfully.
- Deterministic source-preflight tests: 10 passed.
- Metadata-only artifact: [15324911683](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46298366298/artifacts/15324911683) (SHA-256: `e41b44e0f41f3c31dbe4c2ce45c7eff4576c9b13bc9eba67f237255f3b430a5e`)
- Durable manifest: [preflight.json](../../generated/cboe-market-volume-source-preflight/46298366298/preflight.json)
- Evidence commit: [82423b0](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/82423b0f57f01b7052452c6f1e01c7902d5a2d08)

Structural findings:

| Check | Result |
|---|---:|
| Annual files retrieved | 18/18 (2009–2026) |
| Participant-date rows parsed | 72,439 |
| Distinct trading dates | 4,504 |
| Expected columns | 14/14 in every file |
| Invalid rows | 0 |
| Duplicate day/participant keys | 0 |
| Cross-year rows | 0 |
| Tape-to-total arithmetic failures | 0 |
| Raw CSVs persisted to Git | No |

The 2026 file covers 2026-01-02 through 2026-11-27 (228 dates); earlier annual files contain approximately 250–253 dates each. Participant labels and counts change materially over time, including a 2017–2018 transition from short legacy labels to explicit FINRA/TRF names.

### Historical-vintage warning

The HTTP `Last-Modified` headers show that all 17 files for 2009–2025 were last modified on 2026-02-28 (with seconds varying by file); the 2026 file was last modified on 2026-11-28 04:10:42 GMT. These are current archive-object timestamps, not historical first-publication timestamps. They provide no evidence of what a researcher could have observed on each historical date and do not establish revision history or point-in-time vintage availability.

## Feature-classification correction

The first run's descriptive TRF-share preview is **superseded and must not be used**. Its initial classifier recognized only participant labels containing the literal text `TRF`, while the older files use legacy labels such as `ADF (D)`, `NASDAQ (DQ)` and `NYSE (DN)`. This caused the preliminary preview to undercount TRF notional in earlier years.

Cboe's current market-volume summaries explicitly group codes DQ, DN and DB as TRFs; a historical market-center reference also groups DQ, DN and D as TRFs. The parser was corrected to recognize explicit TRF labels and terminal codes D, DQ, DN and DB. The exchange-only concentration calculation now uses the same classifier. Two additional regression tests were added (12 tests total).

References:
- Cboe market-volume summary, showing `TRFs (DQ,DN,DB)`: https://www.cboe.com/us/equities/market_share/market/2025-06-25/
- Historical market-center grouping reference: https://www.princeton.edu/~wxiong/STS/Glosten.pdf
- FINRA market-center code reference: https://www.finra.org/sites/default/files/AppSupportDoc/p018856.pdf

The full market-participant taxonomy is still not a stable entity map. Exchange mergers, renames, additions and retirements require explicit continuity review before a long-run HHI series can be interpreted as a consistent economic measure.

## Corrected rerun status

- Corrected parser, tests and README note were committed to `main` through [61c06e7](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/61c06e7652ea34aa3c307a6e4a0043e4b573f452).
- The exact owner command was posted to control PR #15 as [comment 7260969378](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/pull/15#issuecomment-7260969378).
- The dispatch bridge added its `rocket` reaction at 2026-11-29 19:03:24 UTC, confirming that the bridge accepted and dispatched the command.
- No second durable evidence commit had appeared at final reconciliation. The connected GitHub actions interface available in this session does not expose a workflow-run inventory, so the corrected target run's job conclusion and manifest could not be verified. Do not treat the corrected TRF preview as accepted until a successful second manifest is available.

## Scientific disposition and source acceptance

- `execution_status`: first structural preflight COMPLETED.
- `source_acceptance`: **NOT_ACCEPTED**.
- `hypothesis_status`: **NOT_ADMITTED**.
- `backtest_status`: **NOT_RUN**.

Remaining gates:

1. Verify the corrected rerun and inspect its persisted manifest, especially the corrected TRF share series.
2. Establish Cboe's historical first-publication timing and whether annual files are revised or overwritten; the observed `Last-Modified` headers are not sufficient.
3. Build and independently accept a broad-market return/realized-variance target with aligned coverage and a defensible publication convention.
4. Review the full participant-code/venue taxonomy and determine whether any HHI feature can be made continuous across structural changes.
5. Only then decide whether the predictive hypothesis is sufficiently novel and feasible to preregister.

## Daily KPI and scope

The November 29 real-data backtest minimum was already met by the earlier BGCR repo-rate dispersion run [46208319167](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46208319167), which was closed REJECTED under its frozen criteria. This source screen and its CI are not counted as another backtest. No additional empirical experiment, parameter variation, paid data purchase or live trading action was performed.

## Repository/control changes

- Added `research/cboe_market_volume_source_preflight.py`.
- Added 12 deterministic tests in `research/test_cboe_market_volume_source_preflight.py`.
- Added `.github/workflows/cboe-market-volume-source-preflight.yml` with exact source-SHA provenance, read-only preflight permissions and a separate metadata-persistence job.
- Added exact owner command `/qfr-preflight-cboe-market-volume-source` to the mainline control-PR bridge.
- Updated README and kept PR #15 open and draft.
- Raw annual CSV files were not committed; only the metadata manifest was persisted.

## Next action

Verify the corrected dispatch and durable manifest before using any TRF-share statistic. Keep the candidate unadmitted until historical timing/vintage and target-series gates are resolved.


## Appendix — corrected legacy-TRF rerun, verified

The status above that the corrected rerun was not yet verifiable was accurate at the first reconciliation, but has since been superseded.

- Corrected workflow run: [46299406669](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46299406669).
- The `preflight` and `persist-evidence` jobs both completed successfully.
- All 12 deterministic source-preflight tests passed.
- The corrected run executed source commit `9756797534a2e01a978af4cdcaf0a1d76aefd76d`.
- Metadata-only artifact: [15325326398](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46299406669/artifacts/15325326398) (SHA-256: `80a2c6f37d11d39ffa9ff3eade6f1ece573445cdce1bc776605fddc44018795b`).
- Durable manifest: [preflight.json](../../generated/cboe-market-volume-source-preflight/46299406669/preflight.json).
- Evidence commit: [8616f00](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/8616f00ea8475a5c681ba63bf614299b25a9eb6e).
- Dispatch comment: [7261068937](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/pull/15#issuecomment-7261068937); the bridge added its `rocket` reaction at 2026-11-29 19:10:41 UTC.

The second dispatch (comment 7260969378) produced no durable evidence. Review then found that the newly added legacy-code regression fixture used escaped backslash-n text instead of actual CSV line separators. That fixture was corrected in commit [9756797](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/9756797534a2e01a978af4cdcaf0a1d76aefd76d), and the third dispatch completed successfully.

Corrected descriptive diagnostics across all 4,504 dates:

| Feature | Mean | Median | P95 | Range |
|---|---:|---:|---:|---:|
| TRF notional share | 35.97% | 35.01% | 46.17% | 20.40%–50.55% |
| All-center notional HHI | 0.1840 | 0.1709 | 0.2494 | 0.1336–0.2777 |
| Exchange-only notional HHI | 0.1802 | 0.1728 | 0.2335 | 0.1460–0.2954 |

These are descriptive source diagnostics only. The first run's TRF-share statistics (mean 19.97%, median 0%) are superseded and must not be quoted. The corrected classifier recognizes explicit TRF labels and terminal codes D, DQ, DN and DB. The 2009–2017 archive uses the legacy labels, while the 2018 onward archive uses explicit FINRA/TRF names. This mapping improves the TRF/non-TRF grouping, but it does not create a complete stable identity map for every exchange/participant across mergers, renames and additions.

**Final scientific disposition remains unchanged:** `execution_status=COMPLETED`, `source_acceptance=NOT_ACCEPTED`, `hypothesis_status=NOT_ADMITTED`, `backtest_status=NOT_RUN`. No target series was evaluated. Do not promote the candidate or use the HHI series in a model until publication timing, revision/vintage, participant continuity and target alignment are independently accepted.


## Publication-timing follow-up

A further search of Cboe's public daily market-volume summaries found that the page labels the figures `Data as of 23:59` for the specified trading date and says the display automatically refreshes every minute during trading hours. That is a page-refresh description, not a timestamp for when the annual historical CSV is first published after a session, and it does not establish whether annual archive files are corrected or overwritten later.

- Example official Cboe daily summary: https://www.cboe.com/us/equities/market_share/market/all/2025-06-23/
- The page also describes notional value as execution price multiplied by executed shares, supporting use of notional rather than share count as the size measure.
- No public historical first-publication timestamp or revision/vintage policy was located in this search.

This does not clear the source-acceptance gate. A one-session lag would be a conservative modeling choice only after the actual availability convention is confirmed; it cannot be used to manufacture point-in-time provenance from current archive files.


## Measurement boundary: TRF is not synonymous with dark pools

The Cboe participant rows identify trade-reporting facilities, not each underlying alternative trading system or execution venue. A TRF-notional-share feature is therefore an aggregate trade-reporting/off-exchange execution-channel measure; it is **not** a dark-pool market-share measure. FINRA TRF reporting can include activity from OTC market makers/internalizers as well as ATS-reported trades. The dark-pool literature explicitly distinguishes dark pools from OTC market-maker internalization, so the two must not be collapsed into one label.

Likewise, HHI computed over the Cboe participant rows is concentration across the reported market-center buckets, not a complete measure of ATS-level concentration or routing fragmentation. Keep all features descriptively named and do not claim a dark-pool effect or causal fragmentation effect from this dataset alone.
