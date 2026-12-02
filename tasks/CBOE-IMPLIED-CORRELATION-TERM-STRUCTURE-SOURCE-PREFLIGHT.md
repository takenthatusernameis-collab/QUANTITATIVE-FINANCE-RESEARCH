# Cboe implied-correlation term-structure source preflight

**Task ID:** QFR-SOURCE-2026-12-02-CBOE-IMPLIED-CORRELATION-TERM-STRUCTURE  
**Candidate hypothesis ID:** QFR-2026-12-02-CBOE-IMPLIED-CORRELATION-TERM-STRUCTURE-INDUSTRY-RC-01  
**Task frozen (UTC):** 2026-12-02T12:58:01Z  
**Difficulty:** LOW  
**Difficulty rationale:** Two public historical endpoints from one index provider, one established public industry-return archive, standard-library CSV/ZIP parsing, date alignment and metadata-only evidence. No credentials, paid SDK, numerical model or backtest are required for this bounded source screen.  
**Timebox start (UTC):** 2026-12-02T12:58:01Z  
**Maximum substantive cycles:** 2  
**Implementation deadline (UTC):** 2026-12-03T12:58:01Z  
**Final conclusion deadline (UTC):** 2026-12-04T12:58:01Z  
**Expiry rule:** At the earlier of two substantive cycles or the hard conclusion deadline, publish the strongest defensible source-feasibility conclusion. If first-publication timing, revision policy, licensing or target alignment remain unresolved, close INCONCLUSIVE/INFEASIBLE and keep the candidate unadmitted. Do not extend the clock or infer a performance NO-GO from source limitations.

## Candidate research question

Does the one-year-minus-one-month Cboe implied-correlation term-structure slope, (COR1Y-COR1M), contain incremental information about the next 20-session realized average correlation across the full 49-industry daily portfolio panel, beyond lagged realized-correlation dynamics and the average implied-correlation level?

The provisional directional mechanism is that a flatter or inverted term structure (a lower (COR1Y-COR1M) spread) reflects near-term correlation stress and may precede higher realized broad-industry correlation. The proposed coefficient on the slope is therefore negative. This is a forecasting hypothesis only, not a directional-return or trading-PnL hypothesis.

**Important universe mismatch:** Cboe's implied-correlation indices are calculated from SPX index options and a dynamically selected top-50 constituent basket. The proposed target is the 49-industry portfolio panel. This is a cross-universe proxy test, not a matched-basket realized-correlation premium study. The mismatch must be justified explicitly or the candidate must be abandoned before model admission.

## Novelty screen

The bounded initial screen found related but non-identical work:

- Driessen, Maenhout and Vilkov (2009), *The Price of Correlation Risk: Evidence from Equity Options*, studies the equity correlation risk premium: https://doi.org/10.1111/j.1540-6261.2009.01474.x
- Dhaene, Linders, Ling and Wang (2024), *Understanding the Correlation Risk Premium*, develops a theoretical framework for risk-neutral versus real-world dependence: https://doi.org/10.1017/asb.2024.25
- Ballotta, Eberlein and Rayée (2025), *The term structure of implied correlations between S&P and VIX markets*, studies correlation between the equity index and volatility market, not cross-sectional equity-industry correlation: https://doi.org/10.3934/fmf.2025005
- Cboe's methodology describes implied correlation as the market-implied average correlation of the top 50 SPX constituents and its term structure: https://cdn.cboe.com/resources/indices/documents/Implied_Correlation-WhitePaper.pdf

The proposed distinction is the short-versus-long tenor slope as an incremental predictor of a forward realized-correlation target, conditional on its level and own history. This is not proof of novelty. A broader literature review is required before any hypothesis preregistration.

## Frozen source candidates

1. **Cboe COR1M daily history:** https://cdn.cboe.com/api/global/us_indices/daily_prices/COR1M_History.csv
2. **Cboe COR1Y daily history:** https://cdn.cboe.com/api/global/us_indices/daily_prices/COR1Y_History.csv
3. **Kenneth R. French Data Library — 49 Industry Portfolios, daily value-weighted returns:** https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/49_Industry_Portfolios_daily_CSV.zip

Cboe's official 2022 notice says COR1M and COR1Y began dissemination on **2022-03-18**. Only observations on or after that date may be treated as live. Any earlier observations in the files must be excluded, even if the vendor history includes back-tested values. COR3M is not part of this frozen candidate.

The French archive is a current-vintage historical return panel; the screen does not claim immutable first-release returns. The Cboe file hashes and metadata establish the exact retrieved snapshots only, not a historical first-publication or revision ledger.

## Source-screen acceptance gates

- Retrieve both Cboe CSVs and the French ZIP over HTTPS from the exact URLs above.
- Validate Cboe headers, dates, numeric OHLC values, range, duplicate dates, live start, freshness and exact date alignment.
- Require the first accepted live observation for both COR1M and COR1Y to be 2022-03-18, at least 700 post-launch observations per series, at least 99% aligned live dates, and a latest observation no more than seven calendar days old.
- Validate exactly 49 French industry columns, unique daily dates, preserved missing-value sentinels, at least 95% of post-launch dates with 45 or more valid portfolios, and latest target data no more than 120 calendar days old.
- Require at least 700 common eligible dates after the live launch date.
- Persist SHA-256, byte count, response metadata, coverage and rejection reasons. Do not commit raw market-data bodies.
- A completed retrieval with an unmet scientific/source gate is `execution_status=COMPLETED`, `source_acceptance=NOT_ACCEPTED`. Network, HTTP, schema or parser failures are `execution_status=ERROR` and must fail the workflow.
- Even if all mechanical data gates pass, do not accept the sources until Cboe first-publication timing, revision policy and research-use licensing are reviewed, and the top-50-versus-49-industry target mismatch is justified. The French archive's current-vintage status must remain explicit.

## Scope and prohibited actions

This is a source-only task. No hypothesis preregistration, model implementation, empirical backtest, holdout inspection, PnL calculation, strategy ranking or trading decision is authorized. Do not lower source-acceptance criteria after observing the files. If either source is not accepted, do not substitute a different vendor or target under this task ID; a materially different source or target requires a new task identity and timebox.

## Cycle log

### Cycle 1 — completed 2026-12-02

[Exact-SHA runner #46889516778](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46889516778) completed with zero network/parser errors and `source_acceptance=NOT_ACCEPTED`.

- COR1M: 1,177 live observations; 4 invalid rows across the full 2006–2026 file; no duplicate dates; latest live value 2026-12-01.
- COR1Y: 1,174 live observations; 7 invalid rows across the full 2006–2026 file; no duplicate dates; latest live value 2026-12-01.
- Common Cboe live dates: 1,171; date alignment 99.237%.
- French target: 49 industry columns; 1,138 post-launch dates; 100% had at least 45 valid industries; latest 2026-09-30.
- Common eligible dates: 1,128 (2022-03-18 through 2026-09-30).
- Feature source status was NOT_ACCEPTED because the first parser counted invalid rows across the entire historical file without distinguishing pre-launch from live dates. The manifest did not preserve the invalid-row dates, so no claim can yet be made that live observations are affected.
- Target source status: PROVISIONAL_ACCEPTED. Overall source acceptance: NOT_ACCEPTED.

### Cycle 2 — completed 2026-12-02

[Exact-SHA runner #46890353769](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46890353769) used the corrected parser from source SHA `a4082db6bc43016577be713844cefcfd650fa174`. Execution completed with zero network/parser errors; overall `source_acceptance=NOT_ACCEPTED`.

- COR1M: 1,177 live observations; 4 invalid live OHLC rows on 2022-10-24, 2023-09-21, 2025-03-14 and 2025-04-07; zero duplicate live dates.
- COR1Y: 1,174 live observations; 7 invalid live OHLC rows on 2022-06-02, 2022-10-24, 2022-11-11, 2022-12-09, 2022-12-14, 2023-06-05 and 2023-06-28; zero duplicate live dates.
- Common Cboe live dates: 1,171; date alignment 99.237%; latest common date 2026-12-01.
- French target: 49 industry columns; 1,138 post-launch dates; all 1,138 meet the minimum 45 valid portfolios; latest 2026-09-30.
- Common eligible dates: 1,128 (2022-03-18 through 2026-09-30).
- Feature source status: NOT_ACCEPTED because 11 live OHLC rows are invalid. Target source status: PROVISIONAL_ACCEPTED as a current-vintage panel. Overall source acceptance: NOT_ACCEPTED.

### Cycle 2 — source metadata and scientific-fit review

- **Launch/publication:** Cboe's official vendor notice confirms the live launch date 2022-03-18. The DataShop Main Channel EOD product describes next-trading-day distribution shortly after 09:30 ET, but that timing is not proven to be the first-publication time of the public CDN CSV used here. No per-observation publication timestamp or archive-wide first-publication ledger was found.
- **Revisions/vintages:** Cboe's public CSV provides current ETag/Last-Modified metadata only; no historical revision ledger or immutable vintages were established. The French Data Library says it reconstructs its full history monthly and historical returns can change when CRSP revises its database; the target is therefore current-vintage, not point-in-time.
- **Licensing:** Cboe DataShop states that its index-feed data are proprietary and external redistribution is prohibited. Its academic discount is restricted to qualifying accredited institutions and bona fide academic research; the academic agreement bars commercial use and requires a separate license for certain index/financial-product uses. No applicable standard research-use license or approved order was established. Public CDN accessibility is not accepted as a license.
- **Target alignment:** Cboe implied correlation is built from a dynamically selected top-50 SPX constituent basket; the French 49 industry portfolios cover a broader NYSE/AMEX/NASDAQ firm universe. This can only be a cross-universe forecasting proxy, not a matched-basket implied-versus-realized correlation premium. A materially reframed target would require a new hypothesis identity and timebox.

The parser correction was committed in [2e3c948](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/2e3c94867125840ca0529517c28ee50da09783fa); its admission-guard run [#46889927265](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46889927265) passed 461 tests with 10 existing optional-dependency skips. The corrected live-data diagnostics did not clear the feature gate.

## Current disposition

CLOSED — INCONCLUSIVE/INFEASIBLE after 2/2 substantive cycles, closed early at 2026-12-02T13:21:06Z when the cycle cap was reached. Candidate remains IDEA — NOT ADMITTED; overall source acceptance NOT_ACCEPTED. This is a source/vintage/licensing and data-quality conclusion, not a performance NO-GO. No model or backtest was run. The exact dispatch command and manually dispatchable workflow are retired; do not retry this route under the same task ID.
