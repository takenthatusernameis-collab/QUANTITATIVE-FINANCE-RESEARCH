# Cboe implied-correlation term-structure source screen — final closeout

**Date:** 2026-12-02  
**Closed:** 2026-12-02T13:21:06Z  
**Candidate:** `QFR-2026-12-02-CBOE-IMPLIED-CORRELATION-TERM-STRUCTURE-INDUSTRY-RC-01`  
**Task:** `QFR-SOURCE-2026-12-02-CBOE-IMPLIED-CORRELATION-TERM-STRUCTURE`  
**Disposition:** CLOSED — INCONCLUSIVE/INFEASIBLE after 2/2 substantive cycles; candidate remains IDEA — NOT ADMITTED.

## Cycle 1 — baseline source retrieval

[Run #46889516778](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46889516778) completed with no execution errors. It retrieved COR1M/COR1Y and the French 49-industry archive, but the first parser counted invalid rows over the entire 2006–2026 Cboe history without preserving their dates. It therefore left the feature source NOT_ACCEPTED.

## Cycle 2 — date-scoped diagnostics and independent source review

The parser correction [commit 2e3c948](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/2e3c94867125840ca0529517c28ee50da09783fa) separated pre-live, live and unclassified invalid rows and live duplicates. The correction passed [admission-guard run #46889927265](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46889927265): 461 tests passed, with 10 existing optional-dependency skips.

The corrected exact-SHA preflight [run #46890353769](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46890353769) used source SHA `a4082db6bc43016577be713844cefcfd650fa174`, completed without execution errors and persisted [preflight.json](../../../reports/generated/cboe-implied-correlation-term-structure-source-preflight/46890353769/preflight.json). Results:

| Check | Result |
|---|---:|
| COR1M live observations | 1,177 |
| COR1M invalid live OHLC rows | 4 |
| COR1Y live observations | 1,174 |
| COR1Y invalid live OHLC rows | 7 |
| Duplicate live dates | 0 in both series |
| Common Cboe live dates | 1,171 |
| Date alignment | 99.237% |
| French industries | 49 |
| French post-launch dates meeting the 45-industry minimum | 1,138 / 1,138 |
| Common eligible dates | 1,128 |
| Latest common Cboe date | 2026-12-01 |
| Latest French target date | 2026-09-30 |

The live-data quality gate failed because 11 invalid OHLC rows remain inside the eligible Cboe period. The target parser is mechanically PROVISIONAL_ACCEPTED, but the target is not a point-in-time vintage. Overall source acceptance is NOT_ACCEPTED. The manifest records the invalid-row dates and both source hashes; raw market-data bodies were not committed.

## First-publication, revision and licensing review

- Cboe's [official launch notice](https://cdn.cboe.com/resources/index_values/2022/03042022_CSMI_Index_Vendor_Notice_ImpliedCorr.pdf) confirms COR1M and COR1Y began live dissemination on 2022-03-18. The [Cboe methodology white paper](https://cdn.cboe.com/resources/indices/documents/Implied_Correlation-WhitePaper.pdf) describes implied correlation of SPX components using a top-50 constituent basket; the Cboe factsheet explains the basket is identified on the preceding trading date and adjusted for corporate actions.
- The [DataShop Main Channel EOD product](https://datashop.cboe.com/main-channel-end-of-day-summary) says licensed EOD files are distributed shortly after the next trading day opens at 09:30 ET, and that the data are proprietary with external redistribution prohibited. This timing is not proof of the first-publication time for the unauthenticated public CDN CSV used by the source screen. The CSV's ETag and Last-Modified headers are only current-snapshot metadata; no archive-wide publication or revision ledger was found.
- The [Cboe academic discount policy](https://datashop.cboe.com/academic-discount) limits eligibility to qualifying accredited educational institutions/faculty/staff and lists a $500 minimum for the Global Indices Feed EOD product. The [academic subscriber agreement](https://datashop.cboe.com/documents/Historical_Market_Data_Subscriber_Agreement_for_ACADEMIC_PURPOSES.pdf) restricts use to bona fide academic purposes, prohibits commercial use and requires a separate license for certain index/financial-product uses. No applicable standard license or approved order was established for this project. Public endpoint accessibility is not a license determination.
- The [French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/Ken.french/data_library.html) states that it reconstructs the full history monthly and historical returns can change when CRSP revises its database. Its 49 industry portfolios cover NYSE, AMEX and NASDAQ firms with the necessary data; they are not the Cboe top-50 SPX constituent basket. The current-vintage target therefore cannot support an immutable point-in-time claim.

The top-50-versus-49-industry difference is potentially defensible only as a **cross-universe forecasting proxy** for broad industry co-movement. It is not a matched-basket implied-versus-realized correlation premium. That reframing alone does not cure the invalid live Cboe rows, missing public-archive vintages or unresolved license. A future study would need a new identity and timebox, a licensed or otherwise authorized source with auditable availability/vintages, and an explicitly reframed target.

## Final decision

The LOW task closed early at `2026-12-02T13:21:06Z` when its two-cycle cap was reached. Both cycles were completed; no extension was made. The candidate remains IDEA — NOT ADMITTED. This is INCONCLUSIVE/INFEASIBLE source evidence, **not** a performance NO-GO. No model, backtest, holdout inspection, PnL, strategy ranking or trading action was performed.

The exact PR #15 command and manually dispatchable workflow were retired. The parser, deterministic tests and metadata manifests remain for audit. The 2026-12-02 daily empirical-backtest minimum was already met by [CFTC TFF run #46780148747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148747); no duplicate backtest was launched.

See the [closed task](../../../tasks/CBOE-IMPLIED-CORRELATION-TERM-STRUCTURE-SOURCE-PREFLIGHT.md), [closure record](../../../research/CLOSED-QFR-2026-12-02-CBOE-IMPLIED-CORRELATION-TERM-STRUCTURE-INDUSTRY-RC-01.md), [registry](../../../research/HYPOTHESIS-REGISTRY.md), and [active queue](../../../tasks/ACTIVE-QUEUE.md).
