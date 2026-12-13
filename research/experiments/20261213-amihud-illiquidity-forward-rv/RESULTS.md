# Results — Amihud-style illiquidity → five-session forward realized variance

**Disposition: TEST_COMPLETED_INCONCLUSIVE.** This is a forecasting diagnostic, not trading alpha.

## Data and coverage

- Pinned MEXC run #48133793141, artifact #16212166674.
- Archive SHA-256 verified: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC PASS.
- Exact active cross-margin cohort: 1,167/1,167; every candle-member hash matched coverage.csv.
- Validated candle rows in the selected members: 619,271.
- 1,071 symbols had at least one complete model row. 506 had training support and were scored in the 2026 holdout.
- Training: 326,320 symbol-date rows, 506 symbols, 1,793 predictor dates (2021-01-29–2025-12-26).
- OOS: 169,643 rows, 506 symbols, 337 dates (2026-01-01–2026-12-03).

All catalogue members remain in universe accounting. Model readiness and the requirement for training support are separate. No category, quote-coin or settlement-coin filter was applied. Ragged and missing daily bars were not interpolated or bridged.

## Frozen model

The predictor is the trailing 20-observation mean of `abs(close-to-close return) / MEXC daily quote turnover amount`, transformed as `log(1e8 × ILLIQ)`. The baseline contains log RV1, RV7 and RV28; the augmented model adds only this predictor. Both use symbol fixed effects, fitted on 2021–2025 data. The five final 2025 predictor dates were purged so training targets end by 2025-12-31. The 2026 OOS forecasts use training-only coefficients, symbol means and Duan smearing.

## OOS results

| Metric | Baseline | Augmented |
|---|---:|---:|
| Mean date-level QLIKE | 0.95757120 | **0.95740954** |
| Log-RMSE | 1.17457347 | **1.17334012** |

- Relative QLIKE reduction: **0.01688%**.
- Mean date-level augmented-minus-baseline QLIKE: **−0.00016003**.
- 95% circular seven-date block-bootstrap interval (5,000 replicates): **[−0.00083179, +0.00061875]**.
- Augmented log-RMSE OOS improvement: approximately **0.105%**.
- Log-target OOS R² versus the baseline forecast: **0.00210**.
- Illiquidity coefficient: **−0.006418**, opposite the frozen positive prediction.
- Two-way symbol/date clustered SE: **0.010611**; 95% normal interval **[−0.027215, +0.014379]**, crossing zero.

The point estimate slightly improves forecast loss, but the improvement is tiny and its date-block interval crosses zero. The fitted coefficient is negative, contrary to the hypothesis, and its two-way clustered interval also crosses zero. The frozen ADVANCE rule is not met; the evidence is not decisive enough for REJECT.

## Decision and limitations

**TEST_COMPLETED_INCONCLUSIVE.** Do not tune, reverse or reopen this hypothesis. The test does not show that illiquidity improves forecasting, nor does it establish that it has no effect.

The formal minimum-detectable-effect calculation required by the task was not documented before outcome evaluation. This is recorded as a preregistration-process limitation rather than retroactively represented as completed. MEXC `amount` is a daily quote-turnover field, not direct order-book spread/depth or executable price impact. The cohort is conditioned on a current catalogue snapshot; source acceptance and historical-universe acceptance remain **NOT_ESTABLISHED**. No validated/promotable trading alpha is established.

## Reproduction

See [independent reproduction](INDEPENDENT_REPRODUCTION.md), [independent solver](independent_reproduce.py), and [machine-readable results](results.json).
