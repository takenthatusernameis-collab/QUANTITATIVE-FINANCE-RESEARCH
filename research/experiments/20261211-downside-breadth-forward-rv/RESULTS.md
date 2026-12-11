# Cross-sectional downside breadth → forward group RV

**Task:** MEXC-CROSS-SECTIONAL-DOWNSIDE-BREADTH-FORWARD-RV-2026-12-11  
**Disposition:** TEST_COMPLETED_INCONCLUSIVE — NOT ADVANCED  
**Run date:** 2026-12-11  
**Source:** MEXC historical acquisition run 48133793141 / artifact 16212166674  
**Artifact SHA-256:** eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de

## Frozen question and implementation

Within category × quote groups, does the fraction of signal-ready constituents with a negative close-to-close log return ending on decision date t predict the next five consecutive daily squared-return sum beyond own-history group RV20?

- Universe: exact Trend Quality rule applied to the pinned 1,180-record MEXC perpetual catalogue; 1,167 eligible contracts, all categories and quote denominations retained.
- Source checks: ZIP SHA-256 and ZIP CRC pass; 1,180 unique catalogue symbols; 1,167 exact eligibility matches; coverage reconciles.
- Signal: fraction of signal-ready members with return(t) < 0. A signal-ready member has 20 consecutive daily return intervals ending t (21 consecutive closes).
- Baseline: group mean trailing 20-session sum of squared returns, scaled by 5/20 to the five-session target horizon.
- Target: mean, across forward-complete members, of the sum of squared returns over t+1 through t+5. No missing daily return is bridged.
- Readiness: at least 10 signal-ready members, at least 10 target-complete members, and target coverage >=80% of signal-ready members. Signal membership is computed before target availability.
- Augmented forecast: training-only OLS of target on baseline, downside breadth and group fixed effects; forecasts floored at 1e-12 solely to make QLIKE defined.
- Train decision dates: through 2023-12-26. Five-session purge: 2023-12-27 through 2023-12-31 excluded. OOS: 2024-01-01 through 2026-12-03.
- Primary metric: date-first mean group QLIKE. Uncertainty: circular seven-date moving-block bootstrap, 5,000 replications, seed 20261211.

The candidate shortlist compared downside breadth (selected, priority 10/12: plausibility 2, distinctness 2, point-in-time fields 2, breadth 1, OOS feasibility 2, materiality 1) with downside semivariance intensity (9/12; lower distinctness because it overlaps prior downside-shock work). No second formulation was tested.

## Coverage and sample

The catalogue has 1,167 eligible contracts: crypto 776, equity 162, commodity 22, FX 6, unclassified 201. Two equity contracts had no candle rows; 1,165 eligible symbols supplied usable candle series.

Thirteen category × quote groups were retained in the catalogue. Seven met the >=10-member group threshold: commodity|USDT (15), crypto|USD (10), crypto|USD1 (15), crypto|USDC (35), crypto|USDT (716), equity|USDT (158), unclassified|USDT (200). Smaller groups were retained in the universe ledger but were not model-ready under the frozen minimum.

Only two groups had training observations: crypto|USDT and unclassified|USDT. Training contained 1,476 group-date observations. OOS had 4,066 ready group-date observations across seven groups, but five groups had no training support and were not scored by the fitted fixed-effect model. The supported OOS sample contained 2,136 group-date observations (1,068 dates × 2 groups). The five unsupported groups contributed 1,930 otherwise-ready OOS group-date observations and are explicitly excluded from the paired model comparison, not silently imputed.

## Results

| Metric | Baseline | Augmented |
|---|---:|---:|
| Date-first OOS mean QLIKE | 0.150719 | 0.158623 |
| OOS R² vs training-mean target | -0.001539 | 0.033662 |

Paired QLIKE improvement is defined as baseline loss minus augmented loss:

- Mean date-first improvement: **-0.007904** (the augmented model is worse at the point estimate).
- Circular seven-date block-bootstrap 95% interval: **[-0.021711, +0.005215]**.
- Training OLS R²: 0.123614.
- OOS dates: 1,068; scored groups: 2; scored group-date observations: 2,136.

The primary interval crosses zero and the point estimate favors the baseline. The hypothesis is therefore not advanced. This is a predictive forecast result, not trading alpha, causal evidence or an executable strategy.

## Independent reproduction

The complete feature/target panel was independently reconstructed from the same exact pinned archive using two different numerical implementations: (1) cumulative-sum/count windows and (2) explicit NumPy sliding windows. They produced the same 3,622 group-date rows for the two training-supported groups, with exact date/group/readiness matches; maximum absolute differences were 0 for breadth, 8.7e-17 for baseline and 2.4e-16 for target. The fitted OLS, OOS QLIKE and 5,000-replication bootstrap were then reproduced from the independently constructed panel.

## Limitations

- Current-catalogue survivor cohort: historical MEXC membership is not accepted.
- Category labels and quote groups come from the pinned current catalogue, not a point-in-time historical taxonomy.
- Five of seven OOS-ready category × quote groups have no training support; they cannot be evaluated by the frozen fixed-effect model.
- The result is forecast-only and exploratory; it is not trading alpha.
- Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.
- No MEXC requests, workflow changes/dispatches, protected 256-panel indices 584–730, paper/mock trading, live trading or capital deployment occurred.

## Successor

A new bounded task is prepared for the next agent to shortlist genuinely distinct mechanisms using already-pinned MEXC data and immediately execute one feasible, predeclared hypothesis test. It must not tune or reopen this downside-breadth test or any closed mechanism.
