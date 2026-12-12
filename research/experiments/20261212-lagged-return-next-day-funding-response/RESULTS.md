# Lagged daily return → next-24-hour realized funding response

**Disposition: INFEASIBLE — no chronological training sample under the frozen coverage rule.**  
**Claim class:** Funding-event forecast feasibility diagnostic; not trading alpha or causal evidence.  
**Pre-outcome freeze:** [PREREGISTRATION.md](PREREGISTRATION.md), committed before forward outcomes were calculated.  
**Source:** MEXC run 48133793141 / artifact 16212166674.  
**Artifact SHA-256:** `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.

## Frozen question

Does the prior completed UTC daily signed return predict the next fixed 24-hour sum of realized funding rates? The frozen expected association was positive. Funding was strictly an outcome, never a predictor. The fixed universe was the exact 1,167 active cross-margin MEXC perpetuals; all categories and quote denominations remained included.

## Source and execution integrity

- Downloaded the exact retained Actions artifact once; SHA-256 matched the frozen value above.
- ZIP integrity test passed with no corrupt members.
- Archive manifest: 1,180 catalogue perpetuals; 1,167 selected by the exact Trend Quality active cross-margin predicate.
- 1,180 candle files and 1,180 funding files were retained; funding pages reconciled for all 1,180.
- Source acceptance and historical-universe acceptance remain **NOT_ESTABLISHED**.
- Funding settlement timestamps are event times only; publication/availability time is not supplied.
- Funding schedules are heterogeneous. In the retained pair construction the 24-hour window contains a median of three settlements, with both three- and six-event schedules prominent. No fixed 8-hour assumption was used.

## Feasibility result

The frozen date eligibility rule required at least 100 signal-ready contracts and at least 80% complete funding-outcome coverage among those signal-ready contracts. The first date meeting this threshold was **2026-09-07**, with 936 valid funding outcomes among 941 predictor-ready contracts (99.47%). The last qualifying date was 2026-12-07; 92 dates qualified in total.

There were 360,089 symbol/date pairs with a prior consecutive daily candle and a bracketed funding history before the date-level threshold. The 92 qualifying dates contained 95,883 valid pairs. Their full date range lies after the frozen training cutoff (2025-12-31). Therefore:

- Eligible training dates: **0**.
- Eligible exploratory OOS dates in the frozen 2026-01-06–2026-12-03 window: **88**.
- The frozen training-only slope cannot be estimated.
- The preregistered OOS MSE comparison and block bootstrap cannot be validly run.

**Decision: INFEASIBLE under the frozen design.** No thresholds, split dates, minimum breadth, outcome windows or signal definitions were weakened or moved after seeing the coverage result. No forward outcome model was fit and no strategy P&L was calculated.

## Independent feasibility reproduction

A separate audit reconstructed daily predictor-ready denominators from the per-symbol candle coverage boundaries and counted observed funding-paired symbol/date records from the raw-derived panel. It independently confirmed the first qualifying date (2026-09-07), 92 qualifying dates, zero qualifying training dates and 88 dates inside the frozen exploratory OOS window. This is a feasibility reproduction, not an independent model-result reproduction; there is no model result to reproduce.

## Interpretation and limitations

The candidate is not rejected economically; it is untestable with the available point-in-time funding coverage and the frozen chronological split. Funding data do not establish publication-time availability. The fixed active-catalogue survivor cohort does not establish historical universe membership. No forecast improvement, tradable return, causal mechanism or validated/promotable trading alpha is established.

No new market-data requests, workflows/dispatches, future capture, paper/mock/live trading, capital deployment, credentials, proxy/VPN/IP rotation, schedule/cron or external automation changes occurred. Protected separate 256-panel indices 584–730 were not accessed.
