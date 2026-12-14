# Results — raw typeLabel 0 → typeLabel 2 next-session return spillover

**Disposition: TEST_COMPLETED_REJECT (forecast-only).**  
**Preregistration:** committed before outcome calculation at `9a99ec894cfefe6d3b3fe24d543adb77b7e8d568`.

## Source and cohort audit

- Pinned artifact: run `48133793141`, artifact `16212166674`.
- Exact ZIP SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC passed.
- Exact active cross-margin predicate reconstructed: 1,167 / 1,180 catalogue records.
- Every one of the 1,167 candle and funding member hashes matched the coverage manifest.
- Active cross-margin panel totals: 619,271 candle rows and 1,808,234 funding rows.
- Primary quote-matched subset: 1,093 USDT contracts (697 raw typeLabel 0; 396 raw typeLabel 2). The remaining active contracts remain in catalogue accounting but are outside this two-label USDT comparison.
- A label/date median required at least 20 valid adjacent-day returns. The minimum paired date counts were 452 for label 0 and 22 for label 2.
- 403 adjacent paired dates from 2025-10-31 through 2026-12-07; first 241 training, final 162 OOS (2026-06-29 through 2026-12-07).

## Primary forecast result

The frozen primary question was whether label-0 return at t improves the next-adjacent-day label-2 aggregate return forecast beyond label-2 own lag.

| Metric | Baseline | Augmented |
|---|---:|---:|
| OOS date-first MSE | 0.0001152542021 | 0.0001177064042 |

Augmented-minus-baseline MSE: **+0.000002452202075**, a **2.12765% worsening**.

The 5,000-draw circular seven-date block-bootstrap 95% interval for the paired OOS loss difference was **[+0.000000226575, +0.000004962566]**, wholly above zero.

Full-sample HAC(7) regression of next-day label-2 aggregate return on intercept, label-2 own lag and label-0 lag:
- Cross-label coefficient: +0.0227506
- HAC standard error: 0.0413112
- z = 0.551
- p = 0.581831
- 95% interval: [−0.0582179, +0.1037191]

The coefficient is positive but statistically uninformative; the augmented OOS forecast is materially worse under the frozen rule. The hypothesis is rejected.

## Secondary reverse-direction diagnostic

Label-2 lag → next-day label-0:
- Baseline OOS MSE: 0.000743077758
- Augmented OOS MSE: 0.000748247848
- Worsening: 0.69577%
- HAC(7) cross-lag coefficient: +0.0102803; p = 0.95757.

This secondary result does not alter the primary disposition.

## Interpretation and limitations

This test found no useful incremental one-day directional spillover at the aggregate level between these two raw MEXC labels. It does not establish that all cross-market lead-lag effects are absent. Raw labels are metadata, not homogeneous asset classes. The current-catalogue survivor cohort is not a point-in-time historical universe; label-2 availability is much shorter than label-0 availability; the effective independent sample is 403 dates, not 1,093 contracts. The aggregate median intentionally reduces cross-sectional outlier influence but can conceal heterogeneous symbol-level transmission.

This is a forecast diagnostic only. It is not a causal claim, portfolio result or trading alpha. Source acceptance and historical-universe acceptance remain **NOT_ESTABLISHED**; no validated/promotable trading alpha is established.

## Reproduction

A materially separate standard-library CSV/gzip parser rebuilt all 1,093 symbol histories, the two daily median series and all 403 paired observations. It matched the primary pipeline's aggregate data to maximum absolute difference (3.47\times10^{-18}), both OOS MSEs, the loss difference and the bootstrap interval to displayed precision. See `INDEPENDENT_REPRODUCTION.md`.

## Validator / checkout status

A genuine Git checkout could not be obtained in this execution environment: `git ls-remote https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH.git HEAD` failed with `Could not resolve host: github.com`. Repository files were fetched through the GitHub connector, but that is not a checkout. The exact current-main `python research/validate_research_state.py` was therefore **not run** and no validator pass is claimed. Issue #126 remains open. Issues #127 and #128 remain open with the same genuine-checkout/validator blocker; #129 is closed. Issue #130 remains open pending canonical state integration and validator completion.
