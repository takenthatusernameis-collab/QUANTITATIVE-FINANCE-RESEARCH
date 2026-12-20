# Evidence-based alpha and predictive-mechanism leaderboards — 2026-12-16

## Realized strategy alpha

**No validated/promotable trading alpha established.** No forecast-only diagnostic is eligible for this board. Existing pair, reversal and corrected momentum strategy tests remain rejected or inconclusive under their published costs/validation; Daily MAX and other non-qualified studies retain their existing dispositions. Nothing in this session changes those results.

## Predictive mechanisms — not trading alpha

| Mechanism | Disposition | Evidence |
|---|---|---|
| Turnover surprise → five-day forward realized variance | ADVANCE (forecast only) | Mean date-level QLIKE reduction 0.016155; prior four-date moving-block 95% interval [−0.024041, −0.008359]. |
| HAR-RV multi-horizon volatility memory | INCONCLUSIVE (forecast only) | Mean date-first QLIKE difference −0.006829; 95% seven-date block interval [−0.017710, +0.004370]. |
| Month-end price-pressure reversal | INCONCLUSIVE (forecast only) | Prior published three-month block interval crosses zero. |
| Category × quote-group notional HHI → forward group RV | INCONCLUSIVE (forecast only) | OOS QLIKE worsened 0.378%; 95% seven-date interval [-0.009440,+0.010496] crosses zero; training coefficient has opposite sign. |
| Same-category leave-one-out lagged-return diffusion | REJECT (forecast only) | Augmented date-first MSE worsened 0.2490%; 95% seven-date interval for augmented-minus-baseline loss [+0.0000013966, +0.0000128870]. |
| Cross-sectional downside breadth → forward group RV | INCONCLUSIVE (forecast only) | Augmented date-first QLIKE 0.158623 vs baseline 0.150719; baseline-minus-augmented improvement -0.007904; 95% seven-date block interval [-0.021711,+0.005215]. |
| Daily tail-event incidence → five-session forward RV | REJECT (forecast only) | OOS date-first QLIKE worsened by 0.070510; 95% seven-date interval for baseline-minus-augmented improvement [-0.088858,-0.054092]; log-RMSE 1.7145% worse. |

| Cross-sectional left-skewness → five-session forward RV | INCONCLUSIVE (forecast only) | OOS QLIKE worsened 0.8282%; delta +0.00236556; 95% seven-observation block interval [-0.00021964,+0.00512210] crosses zero; training coefficient +0.014944. |

Forecast loss improvements are not portfolio returns, causal evidence or trading alpha. Rejected/inconclusive tests remain in their experiment result files.

## Next-hypothesis priority (six components, 0–2 each)

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | OOS feasibility | Economic materiality | Total / 12 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Daily tail-event incidence → five-session forward RV | 2 | 2 | 2 | 2 | 2 | 1 | **11** | Tested; rejected |
| Cross-sectional left-skewness → five-session forward RV | 2 | 2 | 2 | 2 | 2 | 1 | **11** | Tested; inconclusive |
| Rolling average pairwise return correlation → five-session forward MEXC market-index variance | 2 | 2 | 2 | 2 | 2 | 1 | **11** | Tested; rejected |
| Fresh distinct MEXC candidate after cross-sectional commonality rejection | TBD | TBD | TBD | TBD | TBD | TBD | TBD | Issue #96; test required |
| Cross-sectional downside breadth → forward group RV | 2 | 2 | 2 | 1 | 2 | 1 | **10** | Tested; inconclusive |
| Category × quote-group notional concentration → forward RV | 2 | 2 | 2 | 1 | 2 | 1 | **10** | Tested; inconclusive |
| Same-category leave-one-out lagged-return diffusion | 2 | 2 | 2 | 1 | 2 | 1 | 10 | Tested; rejected |
| HAR-RV multi-horizon volatility memory | 2 | 2 | 2 | 1 | 2 | 0 | 9 | Tested; inconclusive |
| Stale-bar catch-up | 2 | 2 | 2 | 1 | 0 | 1 | 8 | Infeasible; no training events |

Scores are research-priority judgments, not probabilities or alpha estimates. The category × quote-group concentration candidate is distinct from per-symbol turnover surprise because it measures cross-sectional allocation of activity within comparable denomination groups; it still requires a pre-outcome design freeze and explicit group-readiness analysis.

| Crypto weekend absolute-return premium | REJECT (descriptive replication) | OOS weekend/weekday ratio 0.8576; weekend-minus-weekday -0.006286; 95% four-week block interval [-0.008954,-0.003522]. This is not predictive or trading alpha. |
| Volatility-of-volatility → five-session forward RV | REJECT (forecast only) | Augmented date-first QLIKE worsened by 0.0179075; 95% seven-date interval [-0.000531,+0.035347] crosses zero. |



## Latest predictive-mechanism result — 2026-12-11

| Mechanism | Disposition | Evidence |
|---|---|---|
| Rolling average pairwise return correlation → five-session forward MEXC market-index variance | REJECT (forecast only) | OOS QLIKE 1.603702 vs baseline 1.176897 (+36.27%); training coefficient −0.184475; 95% seven-day interval for augmented-minus-baseline loss [+0.258557,+0.644340]. Independent reproduction passed. |

This diagnostic is not trading alpha. The realized strategy-alpha board remains empty: no validated/promotable trading alpha is established. The next candidate is unselected; issue #96 requires a fresh distinct hypothesis and immediate empirical test.


## Latest predictive-mechanism result — 2026-12-11

| Mechanism | Disposition | Evidence |
|---|---|---|
| Three-return sign-pattern entropy → five-session forward RV | INCONCLUSIVE (forecast only) | OOS QLIKE 1.577784 vs baseline 1.583030 (0.331% lower); training entropy coefficient −0.043115 opposed the positive prediction; 95% seven-date block interval for augmented-minus-baseline loss [−0.013227,+0.003675] crosses zero. Independent within-instrument reproduction matched to <2e-13. |

This is not trading alpha. The realized strategy-alpha board remains without validated/promotable trading alpha. The next distinct empirical test is tracked by issue #97.


## Latest descriptive event-study evidence — 2026-12-11

| Mechanism | Disposition | Evidence |
|---|---|---|
| MEXC contract-age volatility decay: first seven vs next seven complete post-opening daily returns | ADVANCE (descriptive event study only; not predictive alpha or trading alpha) | 791/1,167 current active cross-margin contracts eligible; mean log RV ratio +0.24113; contract-bootstrap 95% interval [0.15807,0.32396]; 473/791 positive. Current-active survivorship and incomplete historical listing/delisting coverage remain. |

No validated/promotable trading alpha is established. This event-study result is not ranked on the realized strategy-alpha board. The next distinct hypothesis test is issue #98.

## Next-hypothesis priority update — 2026-12-11

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | OOS feasibility | Economic materiality | Total / 12 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| MEXC contract-age volatility decay | 2 | 2 | 2 | 2 | 2 | 1 | **11** | Tested; exploratory event-study advance; not alpha |
| Fresh distinct MEXC candidate after listing-age event study | TBD | TBD | TBD | TBD | TBD | TBD | TBD | Issue #98; mandatory test |

Scores are research-priority judgements, not probabilities or alpha estimates. Event-study advancement does not establish tradable returns.


## Latest predictive-mechanism result — 2026-12-12

| Mechanism | Disposition | Evidence |
|---|---|---|
| UTC daily open/previous-close discontinuity → next-day squared close-to-close return | REJECT (forecast only) | OOS date-first QLIKE worsened by +0.0001902842; 95% seven-date block interval for augmented-minus-baseline loss [+0.0000737866,+0.0003350636]. Predictor nonzero in only 14/209,462 development rows versus 1,037/392,408 OOS rows, indicating a severe prevalence shift. |

This forecast diagnostic is not trading alpha. The realized strategy-alpha board remains without validated/promotable trading alpha. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.


## Candidate-priority update — 2026-12-12

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | OOS feasibility | Economic materiality | Total / 12 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| UTC daily open-gap discontinuity → next-day squared return | 2 | 2 | 2 | 2 | 1 | 1 | **10** | Tested; rejected: feature nearly absent in development and OOS loss worsened |
| Fresh distinct MEXC mechanism after open-gap rejection | TBD | TBD | TBD | TBD | TBD | TBD | TBD | Issue #99; mandatory test |

The open-gap candidate's score is retrospective research-priority context, not an alpha estimate. The next candidate is deliberately unselected until the next agent completes a bounded literature/data-feasibility screen. No validated/promotable trading alpha is established.


## Latest predictive-mechanism result — 2026-12-12

| Mechanism | Disposition | Evidence |
|---|---|---|
| Rolling 20-session drawdown depth → five-session forward realized variance | REJECT (forecast only) | Date-first OOS QLIKE worsened from 0.6707189020 to 0.6945483476 (+3.5528%); augmented-minus-baseline +0.0238294456; 95% seven-date block interval [+0.0125507513,+0.0366323838]. Independent standard-library reproduction matched to floating-point precision. |

The result is forecast-only, not portfolio alpha or causal evidence. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.

## Candidate-priority update — 2026-12-12

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | OOS feasibility | Economic materiality | Total / 12 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Rolling 20-session drawdown depth → five-session forward RV | 2 | 2 | 2 | 1 | 2 | 1 | **10** | Tested; rejected: OOS QLIKE +3.55%, block interval wholly worse |
| Fresh distinct MEXC mechanism after drawdown-depth rejection | TBD | TBD | TBD | TBD | TBD | TBD | TBD | Issue #100; mandatory test |

Scores are research-priority judgments, not probabilities or alpha estimates. The drawdown test remains exploratory and forecast-only. The realized strategy-alpha board remains without validated/promotable trading alpha.


## Signed-shock downside-semivariance result — 2026-12-12

| Mechanism | Disposition | Evidence |
|---|---|---|
| Signed return-shock asymmetry → five-session forward downside semivariance | INCONCLUSIVE (forecast only) | Baseline date-first QLIKE -3.98306056; augmented -3.97268390; delta +0.01037666 (worse); 95% seven-date circular block interval [-0.00055220,+0.02315357] crosses zero. Independent stdlib/NumPy reconstruction matched the primary calculation. |

No realized strategy alpha is added. **No validated/promotable trading alpha is established.** Source and historical-universe acceptance remain NOT_ESTABLISHED.

## Next-hypothesis priority after signed-shock test

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | OOS feasibility | Economic materiality | Total / 12 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Signed-shock asymmetry → downside semivariance | 2 | 1 | 2 | 2 | 2 | 1 | 10 | Tested; inconclusive; do not reopen |
| Intraday trade/order-flow imbalance | 2 | 2 | 0 | 0 | 0 | 2 | 6 | Not feasible from retained daily OHLCV |
| Historical quote/depth imbalance | 2 | 2 | 0 | 0 | 0 | 2 | 6 | Not feasible from retained archive |
| Fresh materially distinct mechanism after signed-shock test | TBD | TBD | TBD | TBD | TBD | TBD | TBD | Issue #101; empirical test required |

Scores are research-priority judgments, not probabilities or alpha estimates.

## Latest predictive-mechanism result — 2026-12-12

| Mechanism | Disposition | Evidence |
|---|---|---|
| Daily close-location × relative-volume pressure → next-day return | REJECT (forecast only) | OOS date-first MSE worsened 0.29060%; 95% seven-date block interval for augmented-minus-baseline loss [+0.0000057624,+0.0000104964]. Independent stdlib/NumPy reproduction matched. |

No realized strategy alpha is added. No validated/promotable trading alpha is established.

| Fresh distinct MEXC candidate after close-location pressure rejection | TBD | TBD | TBD | TBD | TBD | TBD | TBD | Issue #102; mandatory test |


## Latest predictive-mechanism result — 2026-12-12

| Mechanism | Disposition | Evidence |
|---|---|---|
| Cross-sectional return variance → five-session equal-weighted cohort return | REJECT (forecast only) | Training dispersion coefficient +2.53380467 opposed the preregistered negative prediction; OOS MSE worsened 1.1792%; baseline-minus-augmented improvement -0.0000847743; 95% seven-date block interval [-0.00016023,-0.00001102]. Independent vectorized reconstruction matched. |

No realized strategy alpha is added. No validated/promotable trading alpha is established. Source and historical-universe acceptance remain NOT_ESTABLISHED.

## Next-hypothesis priority update — 2026-12-12

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | OOS feasibility | Economic materiality | Total / 12 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Cross-sectional return dispersion → five-session aggregate return | 2 | 2 | 2 | 2 | 2 | 1 | **11** | Tested; rejected: coefficient sign opposed and OOS MSE worsened |
| Fresh distinct MEXC mechanism after dispersion rejection | TBD | TBD | TBD | TBD | TBD | TBD | TBD | Issue #103; mandatory test |

Scores are research-priority judgments, not probabilities or alpha estimates.


## Funding-response feasibility — 2026-12-12

| Mechanism | Disposition | Evidence |
|---|---|---|
| Prior-day signed return → next-24-hour realized funding sum | INFEASIBLE (no training sample) | First date meeting frozen ≥100-signal-ready / ≥80%-coverage rule was 2026-09-07; 92 dates qualified, all after the frozen 2025-12-31 training cutoff. No coefficient or OOS forecast score was computed. |

No realized strategy alpha is added. No validated/promotable trading alpha is established. Source and historical-universe acceptance remain NOT_ESTABLISHED.

## Next-hypothesis priority after funding-response infeasibility

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | OOS feasibility | Economic materiality | Total / 12 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Prior-day return → next-24-hour realized funding response | 2 | 2 | 2 | 2 | 0 | 1 | **9** | Infeasible: zero training dates under frozen funding coverage rule |
| Fresh distinct MEXC mechanism after funding-response infeasibility | TBD | TBD | TBD | TBD | TBD | TBD | TBD | Issue #104; mandatory test |

Scores are research-priority judgments, not probabilities or alpha estimates.


## Latest predictive-mechanism result — 2026-12-12: duration of elevated-volatility spell rejected

| Mechanism | Disposition | Evidence |
|---|---|---|
| Age of current high-RV5 spell → five-session forward RV beyond per-symbol HAR-RV | **REJECT (forecast only)** | Baseline date-first QLIKE 0.68744114; augmented 0.71406555; augmented-minus-baseline +0.02662442 (+3.87%); 95% seven-date block interval [+0.01945377,+0.03505853], wholly worse. Median fitted spell-age coefficient −0.03320249. |

The independent standard-library/NumPy reproduction matched counts, QLIKE, loss difference, coefficients and bootstrap interval to floating-point precision. Five deterministic tests passed. All 149 baseline fits were rank 4/4 and all 149 augmented fits rank 5/5; no singular models were dropped. The daily OHLCV duration proxy is not a full duration-dependent Markov-switching model, nor is this result causal evidence or trading alpha. The primary runner can emit per-symbol singular-value diagnostics using `--diagnostics`. Source and historical-universe acceptance remain NOT_ESTABLISHED.

## Next-hypothesis priority after volatility-spell duration rejection

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | OOS feasibility | Economic materiality | Total / 12 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Duration of elevated-volatility spell → forward RV beyond HAR-RV | 2 | 2 | 2 | 1 | 2 | 1 | **10** | Tested; rejected: OOS QLIKE worsened 3.87%, interval wholly worse |
| Fresh distinct MEXC mechanism after duration rejection | TBD | TBD | TBD | TBD | TBD | TBD | TBD | Issue #105; mandatory discovery and empirical test |

Scores are research-priority judgments, not probabilities or alpha estimates. The realized strategy-alpha board remains without validated/promotable trading alpha.


## Latest predictive-mechanism result — 2026-12-12: signed return → forward total RV

| Mechanism | Disposition | Evidence |
|---|---|---|
| Signed daily return → five-session forward total RV beyond HAR-RV | **ADVANCE (forecast only)** | Baseline date-first QLIKE 0.7286533082; augmented 0.7264693159; delta −0.0021839923 (−0.2997%); 95% seven-date block interval [−0.00393494,−0.00047764]. Median signed-return coefficient +0.38190; 65% of symbol coefficients positive. Independent stdlib/NumPy reproduction PASS. |

The positive median coefficient is consistent with inverse rather than conventional leverage asymmetry in this pooled median, but coefficients are heterogeneous. The result is a forecast diagnostic on a current-catalogue survivor cohort, not causal evidence or trading alpha. Source and historical-universe acceptance remain NOT_ESTABLISHED. **No validated/promotable trading alpha is established.**

## Next-hypothesis priority after asymmetric return–variance result

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | OOS feasibility | Economic materiality | Total / 12 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Signed return → five-session forward total RV | 2 | 2 | 2 | 2 | 2 | 1 | **11** | Tested; advanced on forecast criterion only |
| Fresh distinct MEXC mechanism after asymmetric return–variance result | TBD | TBD | TBD | TBD | TBD | TBD | TBD | Issue #107; mandatory empirical test |

Scores are research-priority judgments, not probabilities or alpha estimates. Realized strategy-alpha board remains without validated/promotable trading alpha.


## Latest predictive-mechanism result — 2026-12-12: path directional efficiency → forward total RV

| Mechanism | Disposition | Evidence |
|---|---|---|
| Five-session path choppiness → five-session forward total RV beyond HAR-RV | **INCONCLUSIVE (forecast only)** | Baseline date-first QLIKE 0.6688209415; augmented 0.6727592957; delta +0.0039383542 (+0.58885%); 95% seven-date block interval [−0.0006140811,+0.0094761760]. Median fitted coefficient −0.24659; 18.125% positive. Independent stdlib/NumPy reproduction matched. |

The point estimate worsened but the interval crosses zero; retain INCONCLUSIVE under the frozen rule. This is a forecast diagnostic, not trading alpha or causal evidence. Source and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.

## Next-hypothesis priority after path directional-efficiency result

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | OOS feasibility | Economic materiality | Total / 12 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Five-session path directional efficiency → forward total RV | 2 | 2 | 2 | 2 | 2 | 1 | **11** | Tested; inconclusive; point estimate worse |
| Fresh distinct MEXC mechanism after path-efficiency test | TBD | TBD | TBD | TBD | TBD | TBD | TBD | Issue #108; mandatory discovery and empirical test |

Scores are research-priority judgments, not probabilities or alpha estimates. Realized strategy-alpha board remains without validated/promotable trading alpha.


## Latest predictive-mechanism result — 2026-12-12: wick-rejection asymmetry rejected

| Mechanism | Disposition | Evidence |
|---|---|---|
| Normalized upper-minus-lower daily candle wick imbalance → five-session forward realized-return skewness | **REJECT (forecast only)** | Baseline date-first MSE 0.4279430275; augmented 0.4287798409 (+0.19554%); 95% seven-date block interval for augmented-minus-baseline loss [+0.00061698,+0.00106539], wholly worse. Median fitted wick coefficient +0.00847436; 60.625% positive. Independent stdlib/NumPy reproduction PASS. |

This is an exploratory MEXC current-catalogue survivor-cohort forecast diagnostic, not novel candlestick research, order-flow evidence, causal inference or trading alpha. The pre-outcome design was fixed in-session and the script preceded calculation, but the plan was committed afterward. Source and historical-universe acceptance remain NOT_ESTABLISHED; no validated/promotable trading alpha is established.

## Next-hypothesis priority after wick-rejection asymmetry

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | OOS feasibility | Economic materiality | Total / 12 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Wick-rejection asymmetry → forward return skewness | 2 | 1 | 2 | 2 | 2 | 1 | **10** | Tested; rejected; literature-known shadow feature |
| Fresh distinct MEXC mechanism after wick-rejection asymmetry | TBD | TBD | TBD | TBD | TBD | TBD | TBD | Issue #109; mandatory discovery and empirical test |

Scores are research-priority judgments, not probabilities or alpha estimates. Realized strategy-alpha board remains without validated/promotable trading alpha.


## Latest predictive-mechanism result — 2026-12-12: contract-age maturation inconclusive

| Mechanism | Disposition | Evidence |
|---|---|---|
| Log elapsed time since official MEXC openingTime → five-session forward RV beyond recent own-contract RV | **INCONCLUSIVE (forecast only)** | Baseline OOS demeaned-log-RV MSE 1.61475849; augmented 1.61442454 (0.02068% lower); log-age coefficient +0.04363, opposite preregistered negative prediction; 95% circular seven-date block interval for augmented-minus-baseline loss [−0.00176091,+0.00106326], crosses zero. Independent NumPy-only least-squares/de-meaning path reproduced coefficients and MSE to floating-point precision. |

This is an exploratory current-catalogue survivor-cohort diagnostic. Only 303 of 1,167 active cross-margin instruments met openingTime and 300-bar model-readiness; all categories remained eligible. No causal inference or trading alpha is established. Source and historical-universe acceptance remain NOT_ESTABLISHED.

## Next-hypothesis priority after contract-age maturation

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | OOS feasibility | Economic materiality | Total / 12 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Contract-age maturation → forward RV | 1 | 2 | 2 | 1 | 2 | 1 | **9** | Tested; inconclusive; age coverage limits breadth |
| Fresh distinct MEXC mechanism after contract-age test | TBD | TBD | TBD | TBD | TBD | TBD | TBD | Issue #110; mandatory empirical test |

Scores are research-priority judgments, not probabilities or alpha estimates. Realized strategy-alpha board remains without validated/promotable trading alpha.


## Latest predictive-mechanism result — 2026-12-12: volume-conditioned downside pressure inconclusive

| Mechanism | Disposition | Evidence |
|---|---|---|
| Negative return × positive own-contract notional surprise → next-observed-session standardized return | **INCONCLUSIVE (forecast only)** | Baseline date-first OOS MSE 1.6208640440; augmented 1.6221119842 (+0.07699%); interaction coefficient −0.04125697 (opposite prediction); 95% seven-date block interval for augmented-minus-baseline loss [−0.00187278,+0.00485666] crosses zero. Independent stdlib/NumPy reproduction PASS. |

The 1,167-symbol current active cross-margin membership and all category/quote denominations were preserved. 241 symbols met the >=100-row pre-2025 training rule (190 crypto, 49 unclassified, 2 commodity); no equity/FX symbol was model-ready. This is a forecast diagnostic, not causal evidence or trading alpha. Source and historical-universe acceptance remain NOT_ESTABLISHED.

## Next-hypothesis priority after volume-conditioned downside-pressure test

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | OOS feasibility | Economic materiality | Total / 12 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Fresh distinct MEXC mechanism after volume-conditioned downside-pressure inconclusive result | TBD | TBD | TBD | TBD | TBD | TBD | TBD | Issue #111; mandatory discovery and empirical test |
| Negative return × positive own-contract notional surprise → next-observed-session standardized return | 2 | 2 | 2 | 1 | 2 | 1 | **10** | Tested; inconclusive; OOS MSE worsened 0.077%, block interval crosses zero |

Scores are research-priority judgments, not probabilities or alpha estimates. Realized strategy-alpha board remains without validated/promotable trading alpha.


## Latest non-predictive calibration study — 2026-12-12

| Study | Disposition | Evidence |
|---|---|---|
| Current MEXC maxLeverage versus trailing 30-session realized variance, controlling for raw typeLabel and quoteCoin | ADVANCE (exploratory cross-sectional association only; not forecast or alpha) | 1,100/1,167 active cross-margin contracts ready. log(maxLeverage) coefficient −0.18019 (HC3 SE 0.05553, p=0.00118, 95% CI [−0.28902,−0.07135]); adjusted R² 0.21273 → 0.22125. Unadjusted Spearman rho +0.02748, p=0.363. Current-snapshot metadata only; historical leverage settings unknown. |

The non-significant unadjusted rank correlation and current-snapshot-only metadata materially limit interpretation. This is not a forecast or causal claim. The realized strategy-alpha board remains empty: **no validated/promotable trading alpha is established**.

## Next-hypothesis priority update — 2026-12-12

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | Chronological OOS feasibility | Materiality | Total / 12 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Current MEXC maxLeverage → trailing RV30, conditional on raw typeLabel and quoteCoin | 2 | 2 | 1 | 2 | 0 | 1 | **8** | Tested; exploratory cross-sectional association only |
| Fresh distinct MEXC mechanism after leverage calibration | TBD | TBD | TBD | TBD | TBD | TBD | TBD | Issue #112; mandatory empirical test |


**Inference caveat:** HC3 handles heteroskedasticity but not cross-sectional dependence among contracts exposed to common market shocks; the nominal p-value may overstate precision. The unadjusted Spearman result is not significant. Treat the finding as an exploratory conditional association only.


## Latest exploratory calibration diagnostic — 2026-12-13

| Study | Disposition | Evidence |
|---|---|---|
| Current MEXC maintenanceMarginRate versus trailing 30-session downside semivariance, conditional on raw typeLabel, quoteCoin and maxLeverage | **INCONCLUSIVE (exploratory cross-sectional association only)** | 1,100/1,167 ready. log(maintenanceMarginRate) coefficient −0.60581 (HC3 SE 0.08699, p=3.30e−12; 95% CI [−0.77630,−0.43531]); adjusted R² 0.28347 → 0.31411; within-stratum 5,000-permutation p=0.00020. Exploratory in-session selection after a descriptive preview; current snapshot only, no historical margin series. |

This is not forecast, causal evidence or trading alpha. The realized strategy-alpha board remains without validated/promotable trading alpha. Source and historical-universe acceptance remain NOT_ESTABLISHED.

## Next-hypothesis priority after maintenance-margin diagnostic

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | Chronological OOS feasibility | Materiality | Total / 12 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Maintenance margin rate → trailing downside semivariance conditional on maxLeverage | 2 | 1 | 1 | 2 | 2 | 1 | **9** | Exploratory diagnostic; not confirmatory |
| Fresh distinct MEXC mechanism after maintenance-margin diagnostic | TBD | TBD | TBD | TBD | TBD | TBD | TBD | Issue #113; strict pre-outcome freeze and independent test required |

Scores are research-priority judgments, not probabilities or alpha estimates.


## Latest exploratory calibration diagnostic — 2026-12-13: relative tick granularity rejected

| Study | Disposition | Evidence |
|---|---|---|
| Current MEXC relative tick size (priceUnit / 2026-12-07 close) versus trailing RV30, conditional on raw typeLabel, quoteCoin, log close, maxLeverage and maintenanceMarginRate | **REJECT (exploratory cross-sectional association only)** | 1,100/1,167 ready. log-relative-tick coefficient +0.180146 (HC3 SE 0.042258; 95% CI [+0.097321,+0.262971]; p=0.000020); adjusted R² 0.337430 → 0.352944; within-stratum 5,000-permutation p=0.000200. Positive coefficient contradicted frozen negative prediction. Current snapshot only; no historical tick rules. |

This is not causal evidence, a historical forecast or trading alpha. The realized strategy-alpha board remains without validated/promotable trading alpha. Source and historical-universe acceptance remain NOT_ESTABLISHED.

## Next-hypothesis priority after relative-tick granularity

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | Chronological OOS feasibility | Materiality | Total / 12 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Relative tick granularity → trailing RV30 | 2 | 2 | 1 | 2 | 2 | 1 | **10** | Tested; rejected: coefficient positive, opposite frozen prediction |
| Fresh distinct MEXC mechanism after relative-tick rejection | TBD | TBD | TBD | TBD | TBD | TBD | TBD | Issue #114; mandatory empirical test |

Scores are research-priority judgments, not probabilities or alpha estimates.


## Latest predictive-mechanism result — 2026-12-13

| Mechanism | Disposition | Evidence |
|---|---|---|
| Daily Parkinson high-low range variance -> five-session forward RV beyond HAR-RV | ADVANCE (forecast only; exploratory) | Date-first QLIKE 0.66882094 -> 0.65434580 (−2.1643%); paired delta −0.01447514; 95% seven-date block interval [−0.02012952,−0.00860584]; median coefficient +0.2227445; independent reproduction passed. |

This is forecast-only, not intraday realized variance, causal evidence or trading alpha. Source and historical-universe acceptance remain NOT_ESTABLISHED; no validated/promotable trading alpha is established.

## Next-hypothesis priority update — 2026-12-13

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | OOS feasibility | Economic materiality | Total / 12 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Parkinson range variance -> five-session forward RV | 2 | 2 | 2 | 2 | 2 | 1 | **11** | Tested; exploratory forecast advance, not alpha |
| Fresh distinct MEXC mechanism after Parkinson-range advance | TBD | TBD | TBD | TBD | TBD | TBD | TBD | Issue #115; mandatory next test |


## Latest strategy test — 2026-12-13: cross-sectional low beta

| Study | Disposition | Evidence |
|---|---|---|
| Trailing-60-session leave-one-out group beta; long lowest quintile / short highest quintile; five-session weekly holding | **INCONCLUSIVE — unranked** | 153 blocks; net mean +0.6251%; 95% circular five-week interval [−0.4087%, +1.6667%] crosses zero. Net compounded +86.67%, Sharpe 0.683, max drawdown −42.40%; low-beta long leg lost 72.98%, short leg drove gains. Narrow 1–3 group coverage and current-active survivor cohort. |

This does not qualify as validated/promotable trading alpha. The point estimate is positive but the uncertainty interval crosses zero, drawdown is substantial, and the long leg is negative. Source and historical-universe acceptance remain NOT_ESTABLISHED.

## Next-hypothesis priority after low-beta test

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | OOS feasibility | Economic materiality | Total / 12 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Trailing group beta → low-beta long/high-beta short | 2 | 2 | 2 | 1 | 2 | 2 | **11** | Tested; inconclusive, unranked alpha |
| Fresh distinct MEXC mechanism after low-beta inconclusive result | TBD | TBD | TBD | TBD | TBD | TBD | TBD | Issue #116; strict pre-outcome freeze and independent test required |

## Latest predictive/event-transition result — 2026-12-13

| Mechanism | Disposition | Evidence |
|---|---|---|
| Prior RV7 state → 24h funding sign reversal after trailing-q90 extreme funding event | INCONCLUSIVE (event-transition diagnostic only) | Primary date-first Brier improvement −0.00001691; 95% circular seven-date interval [−0.00002986,−0.00000599] (augmented worse). Independent solver: −0.00000438, interval [−0.00001326,+0.00000521]. High-vol coefficient +0.00113, opposite prediction. |

No funding publication-time claim, causal claim or trading alpha. The realized strategy-alpha board remains without validated/promotable trading alpha. Source and historical-universe acceptance remain NOT_ESTABLISHED.

## Next-hypothesis priority after funding sign-reversal test

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | OOS feasibility | Economic materiality | Total / 12 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Prior RV7 state → 24h funding sign reversal after extreme event | 2 | 2 | 2 | 1 | 2 | 1 | **10** | Tested; inconclusive; do not reopen |
| Fresh distinct MEXC mechanism after funding sign-reversal inconclusive result | TBD | TBD | TBD | TBD | TBD | TBD | TBD | Issue #117; mandatory empirical test |

Scores are research-priority judgments, not probabilities or alpha estimates.


## Latest exploratory cross-sectional association — 2026-12-13: indexOrigin breadth

| Study | Disposition | Evidence |
|---|---|---|
| Distinct indexOrigin token count versus 30-session leave-one-out market-adjusted residual variance | **INCONCLUSIVE (descriptive association only)** | n=1,100; coefficient −0.139024; full-sample within-typeLabel × quoteCoin permutation p=0.21196. Full-sample HC3 unavailable due singleton raw typeLabel=3; 1,099-row sensitivity HC3 95% CI [−0.335866,+0.057817]. |

The indexOrigin field is a current 2026-12-08 snapshot and its token semantics are not independently established. The outcome window ends 2026-12-07; this is not a historical point-in-time forecast or causal claim. No validated/promotable trading alpha is established.

## Next-hypothesis priority after indexOrigin association

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | Chronological feasibility | Materiality | Total / 12 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| IndexOrigin token breadth → market-adjusted residual RV30 | 2 | 2 | 1 | 2 | 2 | 1 | **10** | Tested; INCONCLUSIVE |
| Fresh distinct MEXC mechanism after indexOrigin result | TBD | TBD | TBD | TBD | TBD | TBD | TBD | Issue #118; mandatory empirical test |


## Latest exploratory cross-sectional calibration — 2026-12-13: priceCoefficientVariation

| Study | Disposition | Evidence |
|---|---|---|
| Current MEXC priceCoefficientVariation versus trailing 30-session RV30, conditional on raw typeLabel, quoteCoin and maxLeverage | **INCONCLUSIVE (descriptive calibration association only)** | n=1,100; coefficient +0.561275; adjusted R² 0.235102 → 0.277014; within-stratum permutation p=0.000200. Full-sample HC3 is non-estimable because singleton typeLabel=3 has leverage 1.0. The singleton-excluded sensitivity is not the primary test. |

The current 2026-12-08 snapshot's field semantics and historical values are not established. This is not a historical point-in-time forecast, causal claim or trading alpha. Source and historical-universe acceptance remain NOT_ESTABLISHED.

## Next-hypothesis priority after priceCoefficientVariation association

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | OOS feasibility | Materiality | Total / 12 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Current priceCoefficientVariation → trailing RV30 | 2 | 2 | 1 | 2 | 2 | 1 | **10** | Tested; INCONCLUSIVE due non-estimable full-sample HC3 |
| Fresh distinct MEXC mechanism | TBD | TBD | TBD | TBD | TBD | TBD | TBD | Issue #119; mandatory empirical test |

## Latest operational feasibility diagnostic — 2026-12-13: minimum contract-lot notional

| Study | Disposition | Evidence |
|---|---|---|
| MEXC minimum-lot quote notional versus illustrative 5 quote-unit per-name line | **TEST_COMPLETED_REJECT** | 1,109/1,167 contracts fit (95.03%); 51 exceed the line and 7 lack a usable pre-snapshot price, so 58 (4.97%) are not feasible/assessable. This is below the frozen 10% materiality threshold. At a 50-unit line, 1,156/1,167 (99.06%) fit. |

A secondary within-quote category permutation found current-snapshot heterogeneity (quote-demeaned partial R² 0.04795; 5,000-draw p=0.000200). It is descriptive only and does not change the primary rejection. This does not establish liquidity, depth, execution, causal category effects or trading alpha. The realized strategy-alpha board remains without validated/promotable trading alpha; source and historical-universe acceptance remain NOT_ESTABLISHED.

**Evidence:** [Pre-outcome freeze](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/blob/main/research/experiments/20261213-minimum-order-notional-feasibility/PREREGISTRATION.md) · [Results](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/blob/main/research/experiments/20261213-minimum-order-notional-feasibility/RESULTS.md) · [Independent reproduction](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/blob/main/research/experiments/20261213-minimum-order-notional-feasibility/INDEPENDENT_REPRODUCTION.md) · [Session report](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/blob/main/reports/sessions/2026-12-13/2026-12-13T133910Z_minimum-order-notional-feasibility.md).

## Next-hypothesis priority after minimum-order feasibility rejection

| Candidate | Plausibility | Distinctness | Point-in-time fields | All-category breadth | Chronological feasibility | Materiality | Total / 12 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| MEXC minimum contract-lot notional at a 5-unit line | 2 | 2 | 2 | 2 | 1 | 2 | **11** | Tested; REJECTED under the preregistered 10% materiality threshold |
| Fresh distinct MEXC mechanism after minimum-order feasibility rejection | TBD | TBD | TBD | TBD | TBD | TBD | TBD | Issue [#120](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/120); mandatory empirical test |

Scores are ordinal research-priority judgments, not probabilities or alpha estimates. Do not reopen the rejected experiment.


## Current canonical repository state — 2026-12-13

- Latest overall repository experiment: [minimum-order notional feasibility](../experiments/20261213-minimum-order-notional-feasibility/RESULTS.md), TEST_COMPLETED_REJECT; operational feasibility only.
- Latest predictive-board entry: [priceCoefficientVariation → RV30](../experiments/20261213-price-coefficient-variation-rv30/RESULTS.md), TEST_COMPLETED_INCONCLUSIVE. It is not the latest overall repository experiment.
- Canonical successor: [issue #120](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/120) · [task specification](../tasks/MEXC-NEXT-HYPOTHESIS-AFTER-MINIMUM-ORDER-NOTIONAL-REJECTION-2026-12-13.md).
- [Research-efficiency scorecard](../RESEARCH_EFFICIENCY_SCORECARD.md): 7.5/10 internal process score; no global GitHub ranking measured.
- **No validated/promotable trading alpha established.** Source and historical-universe acceptance remain NOT_ESTABLISHED.


## Latest calibration result — 2026-12-13: MEXC taker-fee tier

| Mechanism | Disposition | Evidence |
|---|---|---|
| Current MEXC takerFeeRate → trailing 30-session RV30, conditional on quoteCoin and log(1+maxLeverage) | ADVANCE (descriptive calibration only) | n=1,100/1,167; coefficient −0.707082; HC3 95% interval [−0.959960,−0.454204]; adjusted R² −0.002062→+0.031805; within-typeLabel×quoteCoin residualized-feature permutation p=0.000200 in five eligible strata (n=1,087). Independent stdlib/NumPy reproduction passed. Current 2026-12-08 snapshot only; no historical fee schedule, causality or trading alpha. |

No validated/promotable trading alpha is established. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.

## Next-hypothesis priority after taker-fee calibration

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | OOS feasibility | Economic materiality | Total / 12 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Current MEXC taker-fee tier → trailing RV30 | 1 | 2 | 1 | 2 | 2 | 1 | **9** | Tested; advanced for descriptive calibration only; not forecast or alpha |
| Fresh distinct MEXC mechanism after fee-tier calibration | TBD | TBD | TBD | TBD | TBD | TBD | TBD | [Task specification](../tasks/MEXC-NEXT-HYPOTHESIS-AFTER-TAKER-FEE-CALIBRATION-2026-12-13.md) · Issue #121; mandatory empirical test |

Scores are research-priority judgments, not probabilities or alpha estimates. The next task must exclude fee-tier calibration and all prior frozen mechanisms.


## Latest overall experiment — 2026-12-13: funding interval normalization

| Mechanism | Disposition | Evidence |
|---|---|---|
| Actual MEXC settlement interval → absolute per-event funding-rate magnitude | **TEST_COMPLETED_REJECT** | 1,801,193 consecutive 1/4/8-hour event intervals; 1,164 symbols; 540 UTC dates; 362,960 symbol-date cells. Symbol-date weighted two-way FE coefficient −0.240899; symbol/date clustered 95% CI [−0.323902, −0.157896]. Independent pandas/groupby reproduction passed. Descriptive event measurement only; not forecast, causal, carry or alpha. |

Do not reopen or reverse this frozen result. Funding `settleTime` is event time, not proof of publication/availability time. Source and historical-universe acceptance remain NOT_ESTABLISHED.

## Next-hypothesis priority after funding interval rejection

| Candidate | Plausibility | Distinctness | Point-in-time fields | All-category breadth | Chronological feasibility | Economic materiality | Total / 12 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Inter-settlement duration → absolute per-event funding-rate magnitude | 2 | 2 | 2 | 2 | 2 | 1 | **11** | Tested; REJECT; descriptive measurement only |
| Fresh, genuinely distinct MEXC mechanism after funding interval rejection | TBD | TBD | TBD | TBD | TBD | TBD | TBD | [Task specification](../tasks/MEXC-NEXT-HYPOTHESIS-AFTER-FUNDING-INTERVAL-NORMALIZATION-REJECT-2026-12-13.md) · [Issue #122](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/122) |

Scores are ordinal research-priority judgments, not probabilities or alpha estimates. The successor must exclude this test and every prior frozen mechanism. The realized strategy-alpha board remains without validated/promotable trading alpha.


## Latest predictive-mechanism test — 2026-12-13: Amihud-style illiquidity

| Mechanism | Disposition | Evidence |
|---|---|---|
| Trailing 20-session mean absolute return / MEXC daily quote turnover → five-session forward RV, conditional on HAR RV1/RV7/RV28 | **TEST_COMPLETED_INCONCLUSIVE** | 506 train/OOS-supported symbols; 326,320 training rows; 169,643 OOS rows across 337 dates. OOS QLIKE 0.95757120 → 0.95740954 (0.01688% reduction); 95% seven-date interval for augmented-minus-baseline loss [−0.00083179,+0.00061875]. Illiquidity coefficient −0.006418; two-way symbol/date clustered 95% CI [−0.027215,+0.014379]. Independent statsmodels reproduction PASS. All 506 training-supported symbols were raw typeLabel=0; 565 OOS-only symbols (73,057 rows) were not scored. Forecast only; no alpha. |

The point estimate is a very small improvement, uncertainty crosses zero and the coefficient contradicts the frozen positive direction. The formal MDE was not documented pre-outcome. Do not tune or reopen. See [freeze](../experiments/20261213-amihud-illiquidity-forward-rv/PREREGISTRATION.md), [results](../experiments/20261213-amihud-illiquidity-forward-rv/RESULTS.md) and [independent reproduction](../experiments/20261213-amihud-illiquidity-forward-rv/INDEPENDENT_REPRODUCTION.md).

## Next-hypothesis priority after Amihud illiquidity inconclusive result

| Candidate | Plausibility | Distinctness | Point-in-time fields | All-category breadth | Chronological feasibility | Economic materiality | Total / 12 | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Amihud-style illiquidity → five-session forward RV | 2 | 2 | 2 | 0 | 2 | 1 | **9** | Tested; INCONCLUSIVE; only raw typeLabel=0 had training support |
| Fresh distinct MEXC mechanism after Amihud illiquidity | TBD | TBD | TBD | TBD | TBD | TBD | TBD | [Task specification](../tasks/MEXC-NEXT-HYPOTHESIS-AFTER-AMIHUD-ILLIQUIDITY-INCONCLUSIVE-2026-12-13.md) · Issue #123 |

Scores are ordinal research-priority judgments, not probabilities or alpha estimates. Realized strategy alpha remains **NO VALIDATED/PROMOTABLE TRADING ALPHA ESTABLISHED**; source and historical-universe acceptance remain NOT_ESTABLISHED.


## Latest descriptive calibration — index-origin breadth and RV30

**TEST_COMPLETED_REJECT; not forecast, causal evidence or trading alpha.** On 1,087 estimable contracts, the distinct `indexOrigin` count coefficient was +0.175949 (HC3 95% CI [+0.116608,+0.235289]), opposite the frozen negative prediction. Within-typeLabel×quoteCoin permutation two-sided p=0.000200. Independent reproduction passed. The current snapshot does not establish historical index-source composition or causal price-discovery benefits. See [freeze](../experiments/20261213-index-origin-breadth-rv30/PREREGISTRATION.md), [results](../experiments/20261213-index-origin-breadth-rv30/RESULTS.md) and [independent reproduction](../experiments/20261213-index-origin-breadth-rv30/INDEPENDENT_REPRODUCTION.md).

## Next-hypothesis priority after index-origin breadth rejection

The next assignment is [fresh MEXC hypothesis discovery](../tasks/MEXC-NEXT-HYPOTHESIS-AFTER-INDEX-ORIGIN-BREADTH-REJECTION-2026-12-13.md) tracked by [issue #124](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/124). It must screen at most three distinct mechanisms, assess MDE/uncertainty before outcomes, freeze one hypothesis, execute a new empirical test and independently reproduce it. No forecast or descriptive calibration is realized trading alpha.

## Latest predictive-mechanism result — 2026-12-14

| Mechanism | Disposition | Evidence |
|---|---|---|
| 60-session leave-one-out idiosyncratic residual volatility → next-five-session peer-residual return | **TEST_COMPLETED_ADVANCE (forecast-only)** | 964 OOS rankable symbols; 357,071 rows over 702 dates. Mean low-volatility rank IC +0.06538693; 95% seven-date block interval [+0.04623573,+0.08408392], above predeclared MDE +0.042. Conditional log-idio-vol slope −0.00379480 (95% interval [−0.00599598,−0.00166279]); low-minus-high residual return +0.00750176 (95% interval [+0.00298631,+0.01198318]). Independent stdlib/NumPy reproduction PASS. |

This is a survivor-conditioned cross-sectional predictive association, not a portfolio backtest, causal result or trading alpha. The current cohort does not establish historical listings/delistings; peer-residual returns are not numeraire-normalized P&L. Source and historical-universe acceptance remain NOT_ESTABLISHED.

## Canonical successor after idiosyncratic-volatility forecast advance

[Task specification](../tasks/MEXC-IDIOSYNCRATIC-VOLATILITY-PREMIUM-PORTFOLIO-VALIDATION-2026-12-14.md) · [Issue #126](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/126). The next agent must conduct a separate pre-outcome, net-cost long/short portfolio test with next-open execution, full turnover, conservative fees/slippage, realized funding only where reconciled, settlement-compatible sleeves and date-block uncertainty. The forecast-only result is not alpha.


## Portfolio validation — 2026-12-14 (not alpha promotion)

The 60-session idiosyncratic-volatility low/high long-short portfolio test is **INCONCLUSIVE**, not a validated strategy. Combined equal-sleeve no-funding net mean was −0.7876% per five-session block with 95% block interval [−1.6343%, +0.1207%]; the interval crosses zero. The first USDT/USDT sleeve was significantly negative; the second was imprecise. This does not change **NO VALIDATED/PROMOTABLE TRADING ALPHA ESTABLISHED**. Full independent signal/ranking reproduction and offline state validation remain open under issues #126/#127.

Canonical successor task: [MEXC-NEXT-SESSION-INDEPENDENT-PORTFOLIO-AUDIT-AND-NEW-TEST-2026-12-14.md](../tasks/MEXC-NEXT-SESSION-INDEPENDENT-PORTFOLIO-AUDIT-AND-NEW-TEST-2026-12-14.md), tracked by issue #127. Issue #126 remains open until full independent signal/ranking reproduction and offline state validation pass.


## Latest predictive-mechanism result — 2026-12-14

| Mechanism | Disposition | Evidence |
|---|---|---|
| 20-session lag-1 autocorrelation of log daily amount → five-session forward RV beyond HAR-RV | **TEST_COMPLETED_REJECT (forecast-only)** | 160 model-ready symbols; 105,491 training rows; 170,196 OOS rows / 1,068 dates. Date-first QLIKE worsened 3.8747%; 95% seven-date interval for augmented-minus-baseline loss [+0.018620,+0.034305]. Independent raw-archive reproduction PASS. |

This negative forecast result is not strategy alpha. The alpha board remains **NO VALIDATED/PROMOTABLE TRADING ALPHA ESTABLISHED**. Source and historical-universe acceptance remain NOT_ESTABLISHED.

Canonical successor: [activity-autocorrelation rejection follow-up](../tasks/MEXC-NEXT-HYPOTHESIS-AFTER-ACTIVITY-AUTOCORRELATION-REJECTION-2026-12-14.md) · [Issue #129](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/129).


## Latest predictive-mechanism result — 2026-12-14

| Mechanism | Disposition | Evidence |
|---|---|---|
| Lower-tail peer beta → five-session forward downside semivariance beyond own downside-HAR | **REJECT (forecast only)** | 404 model-ready symbols (all raw typeLabel 0); baseline date-first QLIKE 5.80535324 vs augmented 281927.77703545; delta +281921.97168; 95% circular seven-date interval [+107.5904,+851113.9201]. STRK_USDC contributes 99.77% of augmented QLIKE through severe out-of-sample feature/coefficient extrapolation. Independent standard-library/NumPy reproduction PASS; strict-adjacent-day final run is exploratory after a discarded preliminary fill-behavior run. |

This is a forecast-model rejection on a current-active survivor cohort, not a causal result or trading alpha. The broad 1,167-contract cohort was retained, but model-ready coverage was 404 typeLabel-0 contracts only. Source and historical-universe acceptance remain NOT_ESTABLISHED. **No validated/promotable trading alpha is established.**

## Canonical successor

[Issue #130](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/130) — [real-checkout validator, #126 integration and fresh MEXC test](../tasks/MEXC-NEXT-HYPOTHESIS-AFTER-LOWER-TAIL-PEER-BETA-REJECTION-2026-12-14.md). Issue #126 remains open until the exact current-main validator passes in a genuine Git checkout. Forecast-only results remain excluded from the realized strategy-alpha board.


## Latest exploratory forecast result — 2026-12-14

The weekend target-date indicator modestly reduced date-first OOS QLIKE by 0.0917%, but its 95% seven-date interval crosses zero. Only 241 symbols were model-ready and all were raw typeLabel 0. The freeze was written after outcome inspection; result is exploratory, not confirmatory. It is not realized strategy alpha. **NO VALIDATED/PROMOTABLE TRADING ALPHA ESTABLISHED.** See [results](../experiments/20261214-weekend-calendar-effect-next-day-rv/RESULTS.md) and [independent reproduction](../experiments/20261214-weekend-calendar-effect-next-day-rv/INDEPENDENT_REPRODUCTION.md).


## Latest predictive-mechanism result — 2026-12-14

| Mechanism | Disposition | Evidence |
|---|---|---|
| Raw typeLabel 0 aggregate return → next-adjacent-day raw typeLabel 2 aggregate return beyond own lag | **TEST_COMPLETED_REJECT (forecast-only)** | 403 paired dates; 241 training / 162 OOS. Baseline MSE 0.00011525420; augmented MSE 0.00011770640 (+2.12765% worse); seven-date block interval for loss delta [+2.27e-7,+4.96e-6]. HAC(7) cross-lag coefficient +0.02275, p=0.5818. Independent standard-library raw-archive reproduction PASS. |

This is a directional aggregate forecast test, not causal evidence, portfolio performance or trading alpha. The two raw MEXC labels are metadata and should not be assumed to be homogeneous asset classes. The sample is a current-catalogue survivor cohort with only 403 paired dates; label-2 history is much shorter. Source and historical-universe acceptance remain NOT_ESTABLISHED. **NO VALIDATED/PROMOTABLE TRADING ALPHA ESTABLISHED.** See [freeze](../experiments/20261214-type-label-cross-market-lead-lag/PREREGISTRATION.md), [results](../experiments/20261214-type-label-cross-market-lead-lag/RESULTS.md) and [independent reproduction](../experiments/20261214-type-label-cross-market-lead-lag/INDEPENDENT_REPRODUCTION.md).

## Canonical successor

[Issue #133](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/133) — [real-checkout validator, audit reconciliation and next empirical test](../tasks/MEXC-NEXT-HYPOTHESIS-AFTER-CROSS-LABEL-LEAD-LAG-REJECTION-2026-12-14.md). Issue #126 remains open until the exact current-main validator passes in a genuine Git checkout. Forecast-only results remain excluded from the realized strategy-alpha board.


## Latest overall experiment — 2026-12-16: daily extreme-perpetual winners and losers

[Daily extreme-perpetual event study](../experiments/20261216-daily-extreme-perpetual-event-study/RESULTS.md) is **TEST_COMPLETED_INCONCLUSIVE_DESCRIPTIVE**. Across 2,162 daily events, winner-minus-loser open-to-open spread is indistinguishable from zero at all 1/2/3/5/7/14/30 observed-interval horizons after 30-date block inference and Holm correction. Later dates are not an untouched holdout. This is not a forecast or trading-alpha claim.

The revised idiosyncratic-volatility low/high long-short portfolio test is **TEST_COMPLETED_REJECT**: no-funding net −0.933% per five-day block, 95% block interval [−1.409%, −0.426%], and all three sleeves negative. Funding coverage is incomplete; no fully net result is claimed.

## Latest state — 2026-12-16

The daily extreme-perpetual event study remains **TEST_COMPLETED_INCONCLUSIVE_DESCRIPTIVE**; the idiosyncratic-volatility portfolio test remains **TEST_COMPLETED_REJECT**. Durable event/coverage ledgers and independent raw-archive reproduction are committed and verified. Neither result is promoted to trading alpha. Source and historical-universe acceptance remain NOT_ESTABLISHED.

The former canonical handoff, issue #139, is complete. Its task specification is MEXC-COMPLETE-VALIDATOR-AND-STATE-RECONCILIATION-2026-12-15.md. Issue #140 completed as NO_GO (see ISSUE-140-NO-GO-2026-12-16.md). The user-directed descriptive tracker [issue #141](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/141) and durable-integration continuation [issue #142](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/142) are complete; the canonical task is `MEXC-MULTI-WINDOW-EXTREME-GAINER-LOSER-TRACKER-2026-12-16.md`. The tracker remains descriptive, not predictive alpha.


## Latest overall experiment — 2026-12-20: Sortino spread matrix lineage accepted

The latest overall registered experiment is [the MEXC Sortino spread matrix](../experiments/20261218-sortino-spread-matrix/RESULTS.md), **TEST_COMPLETED_INCONCLUSIVE**. The December 20 exact pinned-archive primary replay, independent reproduction, and deterministic cross-artifact assertions pass. Canonical full-sample setting: lookback 2 / holding 267; geometric Sortino 3.4049960971124182; CAGR 0.5988510768270479; cumulative return 9.117672458944579; 1,800 realized position-days across seven scheduled blocks; zero exposure-guard exits; maximum observed gross/current-NAV exposure 1.2399579584407139. The 201/328 exposure-guard implementation is superseded, not a competing current result. The 133,956-configuration same-sample ranking has no pristine OOS and omits full execution costs/funding/margin/liquidation. No validated trading alpha is established. The exact replay passed [Actions run 50665764778](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50665764778); full repository validation passed [run 50666570615](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50666570615).

**NO VALIDATED/PROMOTABLE TRADING ALPHA ESTABLISHED.** Source and historical-universe acceptance remain NOT_ESTABLISHED.

## Canonical successor

[Issue #154](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/154) — [conditional Sortino walk-forward retry](../tasks/QFR-SORTINO-WALK-FORWARD-CONDITIONAL-RETRY-2026-12-20.md). This task is parked until an already-authorized pinned archive contains at least 1,830 consecutive daily observations and passes exact cohort/member-hash coverage checks. No new MEXC requests are authorized.
