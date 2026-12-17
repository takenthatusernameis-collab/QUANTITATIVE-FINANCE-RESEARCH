# Experiment registry

> **Current registry snapshot (2026-12-17):** 46 entries; 45 completed tests (7 ADVANCE, 19 INCONCLUSIVE, 19 REJECT) and 1 infeasible attempt. This is an experiment-disposition count, not a trading-alpha hit rate. See [research-efficiency scorecard](../RESEARCH_EFFICIENCY_SCORECARD.md). The latest overall experiment is the multi-window extreme gainer/loser forward-performance tracker (TEST_COMPLETED_INCONCLUSIVE_DESCRIPTIVE; no alpha). Issue #140 completed as NO_GO; see [decision report](../tasks/ISSUE-140-NO-GO-2026-12-16.md). User-directed descriptive tracker issues #141 and #142 are completed.

This is a compact index, not a substitute for the experiment plans and full results.

| Date | Experiment | Disposition | Claim class | Primary evidence |
|---|---|---|---|---|
| 2026-12-10 | Turnover surprise → five-day forward realized variance | TEST_COMPLETED_ADVANCE | Forecast only | [Results](20261210-volume-surprise-forward-rv/RESULTS.md) |
| 2026-12-11 | HAR-RV multi-horizon volatility memory | TEST_COMPLETED_INCONCLUSIVE | Forecast only | [Results](20261211-har-rv-multi-horizon-memory/RESULTS.md) |
| 2026-12-11 | Category × quote-group notional HHI → forward group RV | TEST_COMPLETED_INCONCLUSIVE | Forecast only | [Results](20261211-category-quote-group-hhi-forward-rv/RESULTS.md) |
| 2026-12-11 | Same-category strict leave-one-out lagged-return diffusion | TEST_COMPLETED_REJECT | Forecast only | [Results](20261211-cross-asset-lagged-return-diffusion/RESULTS.md) |

| 2026-12-11 | Cross-sectional downside breadth → forward group RV | TEST_COMPLETED_INCONCLUSIVE | Forecast only | [Results](20261211-downside-breadth-forward-rv/RESULTS.md) |

No validated/promotable trading alpha is established. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. Forecast diagnostics are not trading alpha.

| 2026-12-11 | Crypto perpetual weekend absolute-return premium | TEST_COMPLETED_REJECT | Descriptive calendar pattern, not alpha | [Results](20261211-crypto-weekend-volatility/RESULTS.md) |

| 2026-12-11 | Volatility-of-volatility → five-session forward realized variance | TEST_COMPLETED_REJECT | Forecast only | [Results](20261211-volatility-of-volatility-forward-rv/RESULTS.md) |
| 2026-12-11 | Daily tail-event incidence → five-session forward RV | TEST_COMPLETED_REJECT | Forecast only | [Results](20261211-daily-tail-event-incidence-forward-rv/RESULTS.md) |
| 2026-12-11 | Cross-sectional left-skewness → five-session forward RV | TEST_COMPLETED_INCONCLUSIVE | Forecast only | [Results](20261211-cross-sectional-return-skewness-forward-rv/RESULTS.md) |

| 2026-12-11 | Rolling average pairwise return correlation → five-session forward MEXC market-index variance | TEST_COMPLETED_REJECT | Forecast only | [Results](20261211-cross-sectional-correlation-commonality-forward-rv/RESULTS.md) · [Independent audit](20261211-cross-sectional-correlation-commonality-forward-rv/INDEPENDENT_AUDIT.md) |

| 2026-12-11 | Three-return sign-pattern entropy → five-session forward RV | TEST_COMPLETED_INCONCLUSIVE | Forecast only | [Results](20261211-sign-pattern-entropy-forward-rv/RESULTS.md) · [Independent audit](20261211-sign-pattern-entropy-forward-rv/INDEPENDENT_AUDIT.md) |

| 2026-12-11 | MEXC contract-age volatility decay (first 7 vs next 7 complete post-opening daily returns) | TEST_COMPLETED_ADVANCE | Exploratory survivor-conditioned event study; not alpha | [Results](20261211-listing-age-volatility-decay/RESULTS.md) · [Independent audit](20261211-listing-age-volatility-decay/INDEPENDENT_AUDIT.md) |

| 2026-12-12 | UTC daily open-gap shock → next-day squared close-to-close return | TEST_COMPLETED_REJECT | Forecast only | [Results](20261212-open-gap-next-day-rv/RESULTS.md) · [Independent audit](20261212-open-gap-next-day-rv/INDEPENDENT_AUDIT.md) |

| 2026-12-12 | Rolling 20-session drawdown depth → five-session forward realized variance | TEST_COMPLETED_REJECT | Forecast only | [Results](20261212-drawdown-depth-forward-rv/RESULTS.md) · [Independent audit](20261212-drawdown-depth-forward-rv/INDEPENDENT_AUDIT.md) |

| 2026-12-12 | Signed return-shock asymmetry → five-session forward downside semivariance | TEST_COMPLETED_INCONCLUSIVE | Forecast only | [Results](20261212-signed-shock-downside-semivariance/RESULTS.md) · [Independent audit](20261212-signed-shock-downside-semivariance/independent_audit.py) |

| 2026-12-12 | Daily close-location × relative-volume pressure → next-day return | TEST_COMPLETED_REJECT | Forecast only | [Results](20261212-close-location-volume-pressure/RESULTS.md); [pre-outcome freeze](20261212-close-location-volume-pressure/PREREGISTRATION.md); [independent reproduction](20261212-close-location-volume-pressure/independent_reproduce.py) |

| 2026-12-12 | Cross-sectional return dispersion → five-session aggregate cohort return | TEST_COMPLETED_REJECT | Forecast only | [Results](20261212-cross-sectional-return-dispersion-forward-market-return/RESULTS.md) · [Pre-outcome freeze](20261212-cross-sectional-return-dispersion-forward-market-return/PREREGISTRATION.md) · [Independent reproduction](20261212-cross-sectional-return-dispersion-forward-market-return/INDEPENDENT_REPRODUCTION.md) |

| 2026-12-12 | Prior-day signed return → next-24-hour realized funding response | INFEASIBLE — no training dates under frozen coverage rule | Funding-event forecast feasibility only; not alpha | [Preregistration](20261212-lagged-return-next-day-funding-response/PREREGISTRATION.md) · [Results](20261212-lagged-return-next-day-funding-response/RESULTS.md) · [Independent feasibility audit](20261212-lagged-return-next-day-funding-response/INDEPENDENT_FEASIBILITY_AUDIT.md) |

| 2026-12-12 | Duration of elevated own-contract RV5 spell → five-session forward RV beyond HAR-RV | TEST_COMPLETED_REJECT | Forecast only | [Plan](20261212-volatility-spell-duration-forward-rv/PLAN.md) · [Results](20261212-volatility-spell-duration-forward-rv/RESULTS.md) · [Independent audit](20261212-volatility-spell-duration-forward-rv/INDEPENDENT_AUDIT.md) |

| 2026-12-12 | Signed daily return → five-session forward total RV beyond HAR-RV | TEST_COMPLETED_ADVANCE | Forecast only | [Plan](20261212-asymmetric-return-forward-rv/PLAN.md) · [Results](20261212-asymmetric-return-forward-rv/RESULTS.md) · [Independent audit](20261212-asymmetric-return-forward-rv/INDEPENDENT_AUDIT.md) |

| 2026-12-12 | Five-session path directional efficiency (choppiness) → five-session forward total RV beyond HAR-RV | TEST_COMPLETED_INCONCLUSIVE | Forecast only | [Plan](20261212-five-day-path-directional-efficiency-forward-rv/PLAN.md) · [Results](20261212-five-day-path-directional-efficiency-forward-rv/RESULTS.md) · [Machine-readable results](20261212-five-day-path-directional-efficiency-forward-rv/results.json) |

| 2026-12-12 | Normalized upper-minus-lower wick imbalance → five-session forward realized-return skewness | TEST_COMPLETED_REJECT | Forecast only; exploratory in-session freeze | [Plan](20261212-wick-rejection-asymmetry-forward-skewness/PLAN.md) · [Results](20261212-wick-rejection-asymmetry-forward-skewness/RESULTS.md) · [Independent reproduction](20261212-wick-rejection-asymmetry-forward-skewness/INDEPENDENT_REPRODUCTION.md) |
| 2026-12-12 | Official MEXC openingTime / log contract age → five-session forward RV beyond recent RV | TEST_COMPLETED_INCONCLUSIVE | Forecast only | [Plan](20261212-contract-age-maturation-forward-rv/PLAN.md) · [Results](20261212-contract-age-maturation-forward-rv/RESULTS.md) · [Independent audit](20261212-contract-age-maturation-forward-rv/INDEPENDENT_AUDIT.md) |

| 2026-12-12 | Negative return × positive own-contract notional surprise → next-observed-session standardized return | TEST_COMPLETED_INCONCLUSIVE | Forecast only | [Plan](20261212-volume-conditioned-downside-pressure-next-return/PLAN.md) · [Results](20261212-volume-conditioned-downside-pressure-next-return/RESULTS.md) · [Independent audit](20261212-volume-conditioned-downside-pressure-next-return/INDEPENDENT_AUDIT.md) |

| 2026-12-12 | Current MEXC maxLeverage → trailing 30-session RV30, conditional on raw typeLabel and quoteCoin | TEST_COMPLETED_ADVANCE | Exploratory cross-sectional risk-control calibration association; not forecast or alpha | [Results](20261212-type-label-volatility-memory/RESULTS.md) · [Independent audit](20261212-type-label-volatility-memory/INDEPENDENT_AUDIT.md) · [Machine-readable results](20261212-type-label-volatility-memory/results.json) |

| 2026-12-13 | Current maintenanceMarginRate → trailing 30-session downside semivariance, conditional on raw typeLabel, quoteCoin and maxLeverage | TEST_COMPLETED_INCONCLUSIVE | Exploratory cross-sectional calibration association only | [Results](20261213-maintenance-margin-downside-semivariance/RESULTS.md) · [Independent audit](20261213-maintenance-margin-downside-semivariance/INDEPENDENT_AUDIT.md) |

| 2026-12-13 | Relative tick granularity (priceUnit / close) → trailing 30-session RV30 | TEST_COMPLETED_REJECT | Exploratory cross-sectional calibration association only; positive coefficient contradicted frozen negative prediction | [Plan](20261213-relative-tick-granularity-rv30/PLAN.md) · [Results](20261213-relative-tick-granularity-rv30/RESULTS.md) · [Independent audit](20261213-relative-tick-granularity-rv30/INDEPENDENT_AUDIT.md) |


| 2026-12-13 | Daily Parkinson high-low range variance -> five-session forward RV beyond HAR-RV | TEST_COMPLETED_ADVANCE | Forecast only; exploratory | [Results](20261213-parkinson-range-forward-rv/RESULTS.md) · [Plan](20261213-parkinson-range-forward-rv/PLAN.md) · [Independent reproduction](20261213-parkinson-range-forward-rv/independent_reproduce.py) |

| 2026-12-13 | Trailing-60-session leave-one-out group beta → five-session low-beta long / high-beta short | TEST_COMPLETED_INCONCLUSIVE | Exploratory long/short portfolio; not validated alpha | [Pre-outcome freeze](20261213-cross-sectional-low-beta/PREREGISTRATION.md) · [Results](20261213-cross-sectional-low-beta/RESULTS.md) · [Independent reproduction](20261213-cross-sectional-low-beta/independent_reproduce.py) |

| 2026-12-13 | Prior realized-volatility state → 24h funding sign reversal after extreme settlement events | TEST_COMPLETED_INCONCLUSIVE | Exploratory event-transition diagnostic; not alpha | [Results](20261213-volatility-conditioned-funding-sign-reversal/RESULTS.md) · [Preregistration](20261213-volatility-conditioned-funding-sign-reversal/PREREGISTRATION.md) · [Independent reproduction](20261213-volatility-conditioned-funding-sign-reversal/INDEPENDENT_REPRODUCTION.md) |

| 2026-12-13 | MEXC indexOrigin token breadth → 30-session leave-one-out market-adjusted residual variance | TEST_COMPLETED_INCONCLUSIVE | Exploratory cross-sectional association; not forecast/causal/alpha | [Results](20261213-index-origin-breadth-idio-rv/RESULTS.md) · [Independent reproduction](20261213-index-origin-breadth-idio-rv/INDEPENDENT_REPRODUCTION.md) |

| 2026-12-13 | Current MEXC priceCoefficientVariation → trailing 30-session RV30, conditional on raw typeLabel, quoteCoin and maxLeverage | TEST_COMPLETED_INCONCLUSIVE | Exploratory current-snapshot calibration association only; full-sample HC3 non-estimable due singleton typeLabel=3 | [Freeze](20261213-price-coefficient-variation-rv30/PREREGISTRATION.md) · [Results](20261213-price-coefficient-variation-rv30/RESULTS.md) · [Independent reproduction](20261213-price-coefficient-variation-rv30/INDEPENDENT_REPRODUCTION.md) |

| 2026-12-13 | MEXC minimum contract-lot quote-notional feasibility at a 5-unit per-name line | TEST_COMPLETED_REJECT | Current-snapshot operational feasibility only; 58/1,167 (4.97%) exceed the line or lack a usable pre-snapshot close, below frozen 10% materiality threshold | [Pre-outcome freeze](20261213-minimum-order-notional-feasibility/PREREGISTRATION.md) · [Results](20261213-minimum-order-notional-feasibility/RESULTS.md) · [Independent reproduction](20261213-minimum-order-notional-feasibility/INDEPENDENT_REPRODUCTION.md) |

| 2026-12-13 | Current MEXC takerFeeRate → trailing 30-session RV30, conditional on quoteCoin and maxLeverage | TEST_COMPLETED_ADVANCE | Exploratory current-snapshot calibration association only; not forecast, causal or alpha | [Pre-outcome freeze](20261213-taker-fee-tier-rv30-calibration/PREREGISTRATION.md) · [Results](20261213-taker-fee-tier-rv30-calibration/RESULTS.md) · [Independent reproduction](20261213-taker-fee-tier-rv30-calibration/INDEPENDENT_REPRODUCTION.md) |

| 2026-12-13 | Actual MEXC inter-settlement duration → absolute per-event funding-rate magnitude | TEST_COMPLETED_REJECT | Descriptive event measurement only; not forecast, causal or alpha | [Pre-outcome freeze](20261213-funding-interval-normalization/PREREGISTRATION.md) · [Results](20261213-funding-interval-normalization/RESULTS.md) · [Independent reproduction](20261213-funding-interval-normalization/INDEPENDENT_REPRODUCTION.md) |

| 2026-12-13 | Amihud-style 20-session absolute-return / quote-turnover illiquidity → five-session forward RV | TEST_COMPLETED_INCONCLUSIVE | Forecast only | [Results](20261213-amihud-illiquidity-forward-rv/RESULTS.md) · [Pre-outcome freeze](20261213-amihud-illiquidity-forward-rv/PREREGISTRATION.md) · [Independent reproduction](20261213-amihud-illiquidity-forward-rv/INDEPENDENT_REPRODUCTION.md) |

| 2026-12-13 | Current MEXC distinct `indexOrigin` reference-source count → trailing RV30, conditional on raw typeLabel and quoteCoin | TEST_COMPLETED_REJECT | Current-snapshot descriptive calibration association only; not forecast, causal or alpha | [Pre-outcome freeze](20261213-index-origin-breadth-rv30/PREREGISTRATION.md) · [Results](20261213-index-origin-breadth-rv30/RESULTS.md) · [Independent reproduction](20261213-index-origin-breadth-rv30/INDEPENDENT_REPRODUCTION.md) |

| 2026-12-14 | 60-session leave-one-out idiosyncratic volatility → next-five-session peer-residual return | TEST_COMPLETED_ADVANCE | Forecast-only cross-sectional predictive association; not causal or trading alpha | [Pre-outcome freeze](20261214-idiosyncratic-volatility-premium/PREREGISTRATION.md) · [Results](20261214-idiosyncratic-volatility-premium/RESULTS.md) · [Independent reproduction](20261214-idiosyncratic-volatility-premium/INDEPENDENT_REPRODUCTION.md) |

| 2026-12-14 | 60-session leave-one-out idiosyncratic-volatility low/high long-short portfolio, five-session holds, full 2x-gross turnover costs | TEST_COMPLETED_REJECT | Revised frozen portfolio test: no-funding net −0.933% per five-day block; 95% block CI [−1.409%, −0.426%]; all three sleeves negative; not validated alpha | [Pre-outcome freeze](20261214-idiosyncratic-volatility-premium/PORTFOLIO_PREREGISTRATION.md) · [Results](20261214-idiosyncratic-volatility-premium/PORTFOLIO_RESULTS.md) · [Machine results](20261214-idiosyncratic-volatility-premium/PORTFOLIO_RESULTS.json) |

| 2026-12-14 | Prior daily open-to-close body return → next-session open-to-close body return, controlling for prior close-to-close return | TEST_COMPLETED_INCONCLUSIVE | Exploratory daily OHLC forecast only; 245 model-ready symbols, 172,970 OOS rows / 706 dates; MSE improvement −4.71e−10 and seven-date interval crosses zero | [Freeze](20261214-intraday-body-next-session-return/PREREGISTRATION.md) · [Results](20261214-intraday-body-next-session-return/RESULTS.md) |

| 2026-12-14 | Lag-1 autocorrelation of 20-session log(1+daily traded amount) → five-session forward RV beyond HAR-RV1/RV5/RV22 | TEST_COMPLETED_REJECT | Forecast only; OOS QLIKE worsened 3.8747%, seven-date interval wholly worse | [Freeze](20261214-activity-autocorrelation-forward-rv/PREREGISTRATION.md) · [Results](20261214-activity-autocorrelation-forward-rv/RESULTS.md) · [Independent reproduction](20261214-activity-autocorrelation-forward-rv/INDEPENDENT_REPRODUCTION.md) |

| 2026-12-14 | Lower-tail peer beta → five-session forward downside semivariance beyond own downside-HAR | TEST_COMPLETED_REJECT | Forecast only; exploratory implementation caveat | [Pre-outcome freeze](20261214-lower-tail-peer-beta-forward-downside-semi/PREREGISTRATION.md) · [Results](20261214-lower-tail-peer-beta-forward-downside-semi/RESULTS.md) · [Independent reproduction](20261214-lower-tail-peer-beta-forward-downside-semi/INDEPENDENT_REPRODUCTION.md) |

| 2026-12-14 | Saturday/Sunday target-date indicator → next adjacent daily squared-return forecast beyond HAR-RV1/RV5/RV22 | TEST_COMPLETED_INCONCLUSIVE | Exploratory forecast only; 241 model-ready symbols, all raw typeLabel 0; 0.0917% QLIKE reduction with seven-date interval crossing zero; post-outcome freeze caveat | [Freeze](../experiments/20261214-weekend-calendar-effect-next-day-rv/PREREGISTRATION.md) · [Results](../experiments/20261214-weekend-calendar-effect-next-day-rv/RESULTS.md) · [Independent reproduction](../experiments/20261214-weekend-calendar-effect-next-day-rv/INDEPENDENT_REPRODUCTION.md) |
| 2026-12-14 | Raw MEXC typeLabel 0 median adjacent-day return → raw typeLabel 2 next-adjacent-day median return, beyond target-label own lag | TEST_COMPLETED_REJECT | Forecast-only; augmented OOS MSE worsened 2.12765%; seven-date block interval wholly worse; independent raw-archive reproduction PASS | [Freeze](20261214-type-label-cross-market-lead-lag/PREREGISTRATION.md) · [Results](20261214-type-label-cross-market-lead-lag/RESULTS.md) · [Independent reproduction](20261214-type-label-cross-market-lead-lag/INDEPENDENT_REPRODUCTION.md) |

| 2026-12-16 | Daily extreme-perpetual winners/losers → next-observed-open 1/2/3/5/7/14/30 interval event study | TEST_COMPLETED_INCONCLUSIVE | Descriptive event study; winner-minus-loser spread is indistinguishable from zero at all horizons after 30-date block inference and Holm correction; no alpha | [Pre-outcome freeze](20261216-daily-extreme-perpetual-event-study/PREREGISTRATION.md) · [Results](20261216-daily-extreme-perpetual-event-study/RESULTS.md) · [Machine results](20261216-daily-extreme-perpetual-event-study/RESULTS.json) |
| 2026-12-17 | Multi-window extreme gainer/loser forward performance (6 formation × 6 forward horizons) | TEST_COMPLETED_INCONCLUSIVE | Descriptive forward-performance event study; no cell survives Holm correction; no alpha | [Preregistration](20261216-multi-window-extreme-gainer-loser-tracker/PREREGISTRATION.md) · [Results](20261216-multi-window-extreme-gainer-loser-tracker/RESULTS.md) · [Independent reproduction](20261216-multi-window-extreme-gainer-loser-tracker/INDEPENDENT_CHECK.json) · [Daily Supertrend overlay preregistration](20261216-multi-window-extreme-gainer-loser-tracker/supertrend_overlay/PREREGISTRATION.md) · [Overlay results](20261216-multi-window-extreme-gainer-loser-tracker/supertrend_overlay/RESULTS.md) |

