# Session report — volatility-spell duration forecast test

**Session record timestamp:** 2026-12-12T09:25:00Z  
**Initial pre-outcome freeze:** `8d685e68e9b01e21e44961401fb8f1aad4a8cc85`  
**Concurrent implementation-lock addendum:** `c62a23ad5bda94e8eaf28a67e70212db860a7f05`  
**Executed task:** issue #104 (to be closed after publication)  
**Successor:** issue [#105](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/105)

## Work completed

Executed the offline experiment frozen in `research/experiments/20261212-volatility-spell-duration-forward-rv/PLAN.md`. The source was MEXC run 48133793141 / artifact 16212166674 with SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`. The source archive CRC, source manifest, exact active cross-margin predicate, coverage rows and per-symbol candle-file SHA-256 values were checked.

The model retained all 1,167 eligible contracts at membership. 149 met this model's minimum history criteria (123 crypto, 25 unclassified, one commodity); no category or quote filter was applied to membership. Training contained 85,870 observations; OOS contained 159,132 observations over 1,068 dates.

## Result

**TEST_COMPLETED_REJECT.** Baseline mean date-first QLIKE was 0.6874411359; augmented HAR-RV plus spell age was 0.7140655542. Augmented-minus-baseline was +0.0266244183 (+3.87297% relative worsening), with 95% seven-date block interval [+0.01945377,+0.03505853]. Median training spell-age coefficient was −0.03320249; 42.95% of per-symbol coefficients were positive.

Independent standard-library/NumPy reproduction matched counts, QLIKE, delta, relative change, coefficient summary, bootstrap bounds and model-rank counts to floating-point tolerance. Five deterministic tests passed. A second primary execution produced a byte-identical result JSON. All 149 baseline fits were rank 4/4 and all 149 augmented fits rank 5/5; there were no rank-deficient symbols.

## Preregistration chronology

The main hypothesis, feature, sample, split, benchmark and decision rule were committed before the first OOS calculation. A concurrent owner-authored implementation addendum arrived later in the session and clarified linear quantile interpolation, numerical floors, rank/singular-value logging, fail-fast numerical checks and bootstrap details. The addendum did not change the model or decision criteria. The audited primary and independent re-runs after the amendment preserved all reported metrics. See [procedure reconciliation](../../../research/experiments/20261212-volatility-spell-duration-forward-rv/PROCEDURE_RECONCILIATION.md) for precise chronology.

## Integrity limits and boundaries

The catalogue is a single snapshot with undocumented pagination, not an accepted exhaustive or historical universe. Coverage includes 2 zero-row symbols, 24 internal-gap symbols / 1,177 days, 305 leading-gap symbols / 253,544 pre-first-bar days and six quarantined OHLCV rows. Source and historical-universe acceptance remain NOT_ESTABLISHED. No funding predictor was used, no protected 256-panel indices 584–730 were read, and no market-data requests, workflows/dispatches, future capture, trading, credentials, schedules or external automation changes occurred.

No validated/promotable trading alpha is established. This result is forecast-only.

## Successor

Issue #105 and `research/tasks/MEXC-NEXT-HYPOTHESIS-AFTER-VOLATILITY-SPELL-DURATION-REJECTION-2026-12-12.md` require a new bounded screen, pre-outcome freeze, at least one empirical test and independent reproduction. Do not reopen or tune the rejected spell-age specification.
