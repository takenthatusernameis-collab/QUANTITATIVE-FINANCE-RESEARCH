# Sign-pattern entropy → five-session forward realized variance

**Disposition: TEST_COMPLETED_INCONCLUSIVE**  
**Claim class:** exploratory forecast diagnostic only; not trading alpha.  
**Input:** MEXC run 48133793141 / artifact 16212166674 / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.

## Frozen hypothesis

A more entropic ordering of the last 40 daily return signs, measured as normalized Shannon entropy of the 38 overlapping three-return sign words, predicts higher next-five-session realized variance beyond log RV1/RV7/RV28. The design and thresholds are in [PLAN.md](PLAN.md).

## Coverage and sample

- Raw catalogue: 1,180 MEXC perpetual contracts.
- Exact Trend Quality active cross-margin predicate: 1,167 symbols.
- 1,165 eligible symbols had candle members in the pinned archive; two catalogue members had no candle file.
- The archive's raw MEXC contract detail and exact predicate were used; no category or quote restriction was applied.
- 160 instruments met the experiment-specific minimum of 60 complete training observations.
- Training: 102,623 instrument-date observations, 1,050 distinct dates; first/last decision dates 2021-02-10 / 2023-12-26.
- Five-date purge; OOS: 170,880 observations, 1,068 dates, 160 instruments; 2024-01-01 through 2026-12-03.
- OOS observations: 131 crypto symbols / 139,908 rows; 28 unclassified / 29,904 rows; one commodity / 1,068 rows. Equity and FX did not meet this model's training-readiness threshold. No category was excluded by policy.
- Returns and all rolling features require consecutive daily bars. Gaps were not filled or bridged.

## Results

| Measure | Baseline | Augmented |
|---|---:|---:|
| Mean date-level OOS QLIKE | 1.583030 | 1.577784 |

- Augmented-minus-baseline QLIKE: **−0.005246**.
- Relative QLIKE reduction: **0.331%**.
- Training standardized entropy coefficient: **−0.043115**, opposite the frozen positive prediction.
- Seven-date circular moving-block bootstrap, 5,000 draws: 95% interval for augmented-minus-baseline loss **[−0.013227, +0.003675]**.

The augmented model's point estimate is slightly better, but the uncertainty interval crosses zero and the fitted training coefficient has the opposite sign. The frozen advance criterion is not met; the evidence is not decisive enough to reject the feature either. **Disposition: TEST_COMPLETED_INCONCLUSIVE.**

## Independent reproduction

A separate within-instrument (Frisch–Waugh–Lovell) demeaning calculation, without the primary implementation's instrument-dummy design matrix, reproduced both OOS date-level QLIKE means and their difference to less than 2e-13 absolute error. It independently reproduced the entropy coefficient (-0.043115). Source ZIP SHA-256 was verified before parsing. See [INDEPENDENT_AUDIT.md](INDEPENDENT_AUDIT.md).

## Limitations

This is a current-catalogue survivor cohort, not a point-in-time historical universe. Source acceptance and historical-universe acceptance remain **NOT_ESTABLISHED**. The all-category universe retained every eligible contract, but only 160 instruments had the frozen minimum history; only one commodity and no equity/FX observations entered the fitted panel. Results are not category-general. No numeraire conversion or portfolio return is involved. No fees/funding/slippage are modeled because this is a forecast diagnostic. No validated/promotable trading alpha is established.

No new market-data requests, workflows/dispatches, future capture, paper/mock trading, live trading, capital deployment, credentials or schedule changes occurred.
