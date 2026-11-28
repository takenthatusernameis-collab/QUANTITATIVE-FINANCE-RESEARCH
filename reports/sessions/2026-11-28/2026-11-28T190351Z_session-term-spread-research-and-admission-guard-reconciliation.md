# Term-spread research and admission-guard reconciliation

**Session timestamp (UTC):** 2026-11-28T19:03:51Z  
**Starting observed mainline:** `243a3b984c7eaf2cde0206762bd21aed3ee8b14e`  
**Final mainline after this session:** `9b9f887d2e0971c080920db0bcfb11c502879110`

## Research output — daily KPI met

The repository's newly admitted hypothesis `QFR-2026-11-28-TERM-SPREAD-VOL-INDUSTRY-DISPERSION-01` completed its first exact-commit real-data forecast test in [Actions run 46178456491](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46178456491), using source commit `e83a5a30e6df68c868d9f8e95768c37b9c05a189`.

### Accepted source coverage

- Kenneth French value-weighted daily industry panel: 9,254 observations, all 49 portfolios, 1990-01-02 through 2026-09-30.
- Official Treasury year-partitioned XML: 37 annual responses and 9,232 valid 10Y-2Y spread observations, 1990-01-02 through 2026-11-27.
- 9,179 overlapping dates, or 99.1895% of industry dates.
- At least 45 valid portfolios on 100% of industry dates.
- All preregistered source-acceptance gates passed.

### Frozen out-of-sample result

| Metric | Validation | Test |
|---|---:|---:|
| Baseline RMSE | 0.384630 | 0.419904 |
| Augmented RMSE | 0.384664 | 0.419687 |
| RMSE improvement | -0.0088% | +0.0516% |
| Required improvement | 1.0% | 1.0% |

Chronological samples were 4,511 train, 1,574 validation and 1,575 untouched test observations. The test moving-block bootstrap 95% interval for baseline-minus-augmented squared error was [-0.000182, +0.000582], crossing zero. The standardized term-spread-volatility coefficient was -0.005667, opposite the preregistered direction.

**Disposition: REJECTED — frozen forecasting specification.** All four support criteria failed. The preregistration and registry now record the result. No retuning, alternate split or retest is authorized under this hypothesis ID. This was a forecast test, not a trading strategy or PnL result.

Durable result: [result.json](../../generated/term-spread-industry-dispersion/46178456491/result.json).

## Operational bottlenecks corrected

### 1. Closed-source preflight was being repeated

Run [46157786263](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46157786263) was triggered by the push that closed the Treasury auction source design. Its commit subject was `QFR: close Treasury auction source design as infeasible`, yet the source-preflight workflow still ran because it lacked the exact push-admission gate. It repeated the already-rejected legacy auction/FRED route: the auction endpoint remained stale and all seven FRED requests timed out again.

- Added the exact `startsWith(github.event.head_commit.message, '[QFR-ADMIT] research:')` job gate to the Treasury source-preflight workflow.
- Extended the admission guard to require that exact gate on push workflows whose path filters include research files.
- Regression tests cover both rejection of an unmarked research push workflow and acceptance of the exact prefix.
- The maintenance commit's preflight job was skipped, so no additional provider calls were made.

### 2. Bold Markdown preregistration labels were not parsed

The term-spread preregistration used bold labels such as `**Hypothesis ID:**`, but the admission guard's field parser only recognized unformatted labels. This caused the guard to report a missing preregistration even though the matching file existed.

- Updated the parser to accept both plain and bold Markdown field labels.
- Added a regression test that bolds every required timebox field and verifies that the complete preregistration still validates.
- Corrected the registry's evidence URL.

## Verification

- Final maintenance commit: [9b9f887d](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/9b9f887d2e0971c080920db0bcfb11c502879110).
- Final admission-guard workflow: [run 46179128158](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46179128158).
- `RESEARCH_ADMISSION_GUARD=PASS`.
- All 29 deterministic tests passed, including the new Markdown-label and workflow-admission regression tests.
- The term-spread backtest and Treasury preflight jobs were skipped on unmarked maintenance commits; no duplicate empirical execution occurred.
- An initial guard run exposed the bold-label parser issue; an intermediate regex correction was still over-escaped. The final correction passed the complete guard and test suite.
- Open issues: 0. The control surface [PR #15](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/pull/15) remains open and in draft as required.

## Daily KPI and boundaries

- **Daily real-data backtest KPI for 2026-11-28: MET.** One materially new, preregistered real-data hypothesis backtest completed. Its negative result is retained; no profitability claim is made.
- Research result review and scientific disposition were completed; operations were limited to demonstrated admission-gate/parser defects and durable evidence updates.
- No live orders, capital deployment or strategy promotion.

## Next

Discover a materially different hypothesis and establish its source feasibility before admission. Do not cosmetically retune the closed term-spread specification. The Treasury auction-demand source design remains INCONCLUSIVE/INFEASIBLE; any source redesign requires a new experiment identity and timebox.


## Follow-on candidate screen after the daily KPI was met

A bounded literature screen rejected two tempting follow-ons rather than admitting a near-duplicate:

- **Cross-sectional return dispersion as a market-volatility predictor:** Niu et al. (2023), *Cross-sectional return dispersion and stock market volatility: Evidence from high-frequency data*, already tests cross-sectional variance and asymmetric components as incremental predictors of future market volatility using high-frequency data ([DOI: 10.1002/for.2959](https://doi.org/10.1002/for.2959)). Ellington et al. (2026), *Industry Portfolio Volatility Connections and Industry Portfolio Returns*, also studies dynamic networks among daily industry-portfolio volatilities and future industry returns ([DOI: 10.1002/ijfe.70208](https://doi.org/10.1002/ijfe.70208)). A simple daily industry-dispersion-to-market-volatility regression or a rolling-correlation/network variant would therefore be a close replication/aggregation variant, not a materially distinct mechanism. It was not admitted.
- **Cross-sectional realized-skewness dispersion as a market-return predictor:** Babiak, Baruník and Kurka (2026), *Skewness Dispersion and Stock Market Returns*, uses intraday realized skewness across 6,770 firms and reports a negative relation with future market returns, concentrated around monetary-policy announcement months ([arXiv:2604.07870](https://arxiv.org/abs/2604.07870)). The current public 49-industry daily panel cannot reproduce the paper's firm-level intraday measure; substituting daily industry skewness would change both measurement and aggregation. That is a possible future extension, but it was not admitted as a new hypothesis in this wake-up.

No additional backtest was started merely to increase activity. The daily real-data backtest minimum had already been met by run 46178456491. The next admission must introduce a materially different mechanism and pass its own data/universe feasibility screen.
