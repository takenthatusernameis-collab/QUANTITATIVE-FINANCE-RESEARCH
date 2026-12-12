# Duration of elevated-volatility spells → five-session forward RV — 2026-12-12

**Disposition: TEST_COMPLETED_REJECT.** Adding duration of the current high-RV spell to the HAR-RV benchmark worsened exploratory OOS forecast loss. This is a forecast diagnostic only, not trading alpha or causal evidence.

## Source and universe integrity

Source: MEXC Futures Actions run 48133793141 / artifact 16212166674. ZIP SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC passed. The catalogue held 1,180 perpetual contracts; the exact active cross-margin predicate retained **1,167**. Categories: crypto 776, equity 162, commodity 22, FX 6, unclassified 201. Quotes: USDT 1,095, USDC 41, USD1 21, USD 10. All eligible categories, quote and settlement denominations remain in membership.

1,165 eligible symbols had nonempty candle files; 2 had zero rows. Coverage reports 24 internal-gap symbols / 1,177 missing days, 305 leading-gap symbols / 253,544 missing days before first retained bars, 6 quarantined rows across 2 symbols and no trailing unobserved days after the captured final bar. Leading gaps are not treated as proven source failures; historical listing eligibility remains unresolved. Every consumed candle-member hash was reconciled with `coverage.csv`; quarantined rows were not repaired or interpolated. The single-list catalogue endpoint has no documented pagination. Source and historical-universe acceptance remain **NOT_ESTABLISHED**.

## Frozen design

The pre-outcome feature/model/split/decision freeze is in [PLAN.md](PLAN.md). A high-RV state is current five-day realized variance above the 75th percentile of the previous 126 consecutive valid RV5 observations, strictly excluding the current date. The added feature is `log1p(spell_age)`, where spell age counts consecutive high-state UTC daily bars ending on the decision date. A valid low-state day resets age to zero; gaps or unavailable rolling states invalidate it, requiring a fresh 126-row threshold window. No parameter tuning or variant search was performed.

The per-symbol HAR baseline is `log(RV5_fwd) ~ 1 + log(RV1) + log(RV5) + log(RV22)`; the augmented model adds spell age. Training dates: 2021-01-21 to 2023-12-26. OOS: 2024-01-01 to 2026-12-03. Five forward returns end by 2023-12-31 for the training observations (purge). Each symbol requires at least 100 complete train and 20 OOS rows. Both models use identical rows, training-only OLS and training residual exponential smearing. QLIKE is averaged equally across symbols within each date and equally across dates. Uncertainty uses 5,000 circular 7-date block bootstrap replications, seed 20261212.

## Results

| Measure | HAR-RV baseline | HAR-RV + spell age |
|---|---:|---:|
| Universe members | 1,167 | 1,167 |
| Model-ready instruments | 149 | 149 |
| Training observations | 85,870 | 85,870 |
| OOS observations | 159,132 | 159,132 |
| OOS dates | 1,068 | 1,068 |
| Mean date-first QLIKE | **0.6874411359** | 0.7140655542 |

Augmented-minus-baseline QLIKE was **+0.0266244183**, or **+3.872974%** relative worsening. The 95% circular seven-date block interval was **[+0.0194537732, +0.0350585275]**, wholly worse. The median fitted training spell-age coefficient was **−0.03320249**; only 42.95% of eligible per-symbol coefficients were positive. Under the frozen criterion, disposition is **TEST_COMPLETED_REJECT**.

The 149 model-ready contracts comprise 123 crypto, 25 unclassified and one commodity. Equity and FX remain in the full 1,167-member universe but did not satisfy this experiment's model-specific readiness rule. They are not permanently excluded.

## Independent reproduction and implementation audit

[The independent audit](INDEPENDENT_AUDIT.md) rebuilds the source cohort, candle returns, rolling features, spell age, forward target, per-symbol fits, QLIKE and bootstrap without importing the primary analysis functions. Counts and numeric outputs match to floating-point precision. Five deterministic tests pass; the primary runner's results JSON regenerates byte-identically.

The final audit records all baseline fits as rank 4/4 (149/149) and all augmented fits as rank 5/5 (149/149), with no rank-deficient symbols. Smearing factors and forecasts are checked for finite positive values; each symbol's rank and singular values are emitted by the primary runner's `--diagnostics` option.

## Procedure reconciliation

The original hypothesis, feature, split, sample and decision rule were committed before initial OOS calculation. A concurrent owner-authored addendum at commit `c62a23a` subsequently clarified implementation-level details (linear quantile interpolation, epsilon floors, OLS rank/singular-value logging and fail-fast numerical checks). It did not change the hypothesis, data, sample, estimator, split or decision rule. Following that addendum, the primary test was rerun with the complete numerical diagnostics and the independent implementation was rerun; the result and all primary metrics remained unchanged. This chronology is disclosed rather than describing the supplemental addendum as part of the original freeze.

## Interpretation

This one daily OHLCV spell-age proxy did not add forecast information beyond HAR-RV and instead performed significantly worse. It is not a full duration-dependent Markov-switching model; this result does not reject all possible volatility-regime methods. The sample is conditioned on a current catalogue snapshot with unresolved historical listing/delisting completeness. No funding predictor, portfolio, trade, execution-cost or strategy-return calculation was used. **No validated/promotable trading alpha is established.**
