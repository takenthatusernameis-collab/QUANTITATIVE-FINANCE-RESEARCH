# Pre-outcome preregistration — MEXC idiosyncratic-volatility premium

**Experiment ID:** 20261214-idiosyncratic-volatility-premium  
**Parent assignment:** issue #124; environment prerequisite #125  
**Frozen against:** main commit 4beb8cd6e80ba9d04b1c2f6bee0607f034e2a222  
**Source:** MEXC run 48133793141 / artifact 16212166674 / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`  
**Status at freeze:** feature-coverage and feasibility only; no forward-return outcome summaries inspected.

## Candidate screen (maximum three)

| Candidate | Mechanism | Plausibility | Distinctness | Point-in-time fields | Breadth | OOS feasibility | Materiality | Total / 12 | Decision |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| A. Idiosyncratic-volatility premium | Lottery demand / limits to arbitrage may associate high residual volatility with lower subsequent returns | 2 | 2 | 2 | 2 | 2 | 2 | **12** | Select |
| B. Volatility-beta premium | Sensitivity to group-market volatility innovations | 2 | 1 | 2 | 2 | 1 | 1 | 9 | Do not test; too close to prior low-beta/commonality/volatility studies and no independent volatility-risk factor |
| C. Intraday order-flow imbalance | Informed trading and inventory pressure | 2 | 2 | 0 | 0 | 0 | 2 | 6 | Infeasible; retained data are daily OHLCV, not timestamped trades/order book |

Literature anchor: Ang, Hodrick, Xing & Zhang (2006), *The Cross-Section of Volatility and Expected Returns*, Journal of Finance 61(1), 259–299, DOI 10.1111/j.1540-6261.2006.00836.x. Their equity result motivates a replication question, not a prior that the effect must exist in MEXC perpetuals. The nearest prior repository experiment is the trailing-60-session low-beta long/short study (INCONCLUSIVE); this candidate measures **idiosyncratic residual volatility**, not systematic beta. It is also distinct from prior forward-volatility forecasting tests because the outcome is a subsequent cross-sectional return.

## Data identity and cohort

- Verify archive SHA-256 exactly as above and ZIP CRC before parsing.
- Rebuild membership from the raw MEXC catalogue using exactly: `futureType == 1`, `positionOpenType in {2,3}`, `state == 0`, `apiAllowed is not false`, non-empty symbol.
- Expected cohort: 1,167 of 1,180 catalogue records. Retain all categories, quote coins and settlement coins. Two eligible symbols have zero candle rows; six row-local malformed OHLCV observations are quarantined and never repaired.
- The 1,167 are a current-snapshot active cross-margin survivor cohort, not a proven historical universe. Source and historical-universe acceptance remain NOT_ESTABLISHED.
- Do not access protected separate 256-panel candle indices 584–730.

## Frozen predictor, benchmark and target

1. Daily log returns are valid only when the symbol has consecutive UTC daily bars (exact 86,400-second timestamp difference). No interpolation, gap bridging or forward filling.
2. Form a contemporaneous leave-one-out peer return for each symbol from the equal-weight mean of other eligible symbols sharing raw MEXC `typeLabel` and `quoteCoin`. Require at least 9 valid peers for a daily factor observation. This is a within-stratum benchmark, not an external market index.
3. Idiosyncratic residual return is own daily log return minus that leave-one-out peer return.
4. Predictor at close (t): `log(std(residual_return[t-59:t+1], ddof=1))`, using exactly 60 consecutive valid residual observations. Higher predictor values mean higher idiosyncratic volatility. Frozen directional prediction: **higher idiosyncratic volatility predicts lower subsequent residual returns**.
5. Primary target: sum of the next five consecutive daily idiosyncratic residual returns, (t+1) through (t+5). Any missing daily return in the forward window invalidates that symbol-date; no bridging.
6. Cross-sectional evaluation is date-first and within raw `typeLabel × quoteCoin` strata with at least 20 eligible symbol observations on that date. All 1,167 contracts remain in membership accounting; model-readiness exclusions are reason-coded and never redefine the cohort.
7. Primary statistic: per-date, per-stratum Spearman correlation between **negative** log idiosyncratic volatility (low-volatility score) and the five-day forward residual return; average eligible strata equally within each date, then average dates equally. Baseline is zero predictive rank correlation.
8. Secondary diagnostic: per-date cross-sectional regression of forward residual return on standardized log idiosyncratic volatility, controlling for standardized trailing five-day residual momentum and 60-day beta to the same leave-one-out peer return, with stratum fixed effects. Report coefficient sign and date-block uncertainty. The secondary regression cannot override the primary statistic.
9. Secondary descriptive spread: within each eligible stratum/date, mean forward residual return of the lowest idiosyncratic-volatility quintile minus the highest quintile; average strata equally within date. This is a forecast diagnostic, **not** a portfolio backtest or alpha claim.

## Sample, feasibility and uncertainty

- Feature/outcome evaluation dates: 2025-01-01 through 2026-12-03 inclusive; the five-day forward target ends no later than 2026-12-08.
- Feature-coverage screen (before target evaluation): 989 symbols and 702 dates had 60-day idiosyncratic-volatility, five-day residual-momentum and 60-day beta features. Applying the frozen minimum-20 stratum/date rule leaves 964 symbols across 702 dates and three recurring strata: raw typeLabel 0 × USDT (673 symbols, 702 dates), typeLabel 0 × USDC (36, 537 dates), and typeLabel 2 × USDT (255, 340 dates). Median rankable cross-section is 473 symbols/date (range 261–963). Among rankable symbols: 734 crypto, 195 unclassified, 16 commodity, 13 equity and 6 FX. These are model-readiness counts, not universe exclusions; all other members remain reported with reason codes.
- OOS date count is 702. With overlapping five-day targets and a circular seven-date block bootstrap, the planning approximation is (N_{eff}=702/7\approx100) independent blocks.
- Prospective MDE sensitivity: assume the date-level rank-IC standard deviation is 0.15 (planning assumption, not estimated from the evaluation outcomes). At two-sided 5% size and 80% power, (MDE\approx(1.96+0.84)\times0.15/\sqrt{100}=0.042) rank-IC units. If the true date-level SD is 0.10–0.20, the corresponding MDE range is approximately 0.028–0.056. The design is underpowered for smaller effects; do not lower the threshold after seeing results.
- Uncertainty: 5,000 circular moving-block bootstrap replications of the date-level primary statistic, fixed seed 20261214, block length seven dates. Report 95% percentile interval. Also report the full date-level distribution and eligible group/date counts.

## Frozen decision rule

- **ADVANCE (forecast-only):** mean primary rank IC at least +0.042 and the 95% block interval entirely above zero, with the secondary coefficient direction consistent.
- **REJECT:** 95% block interval entirely below zero, or primary mean rank IC is non-positive and the secondary coefficient is also non-negative.
- **INCONCLUSIVE:** all other valid completed outcomes.
- If coverage or numerical rank makes the frozen statistic non-estimable, report INFEASIBLE; do not weaken the 20-member group threshold, 60-day lookback, five-day target or MDE.
- No parameter search, alternate lookbacks, category/quote filters, or post-outcome model rescue.

## Interpretation and boundaries

This is a survivor-conditioned cross-sectional predictive replication. The current cohort does not establish historical listings/delistings; peer factors use contemporaneous current-cohort members; the residual target is not a directly investable numeraire-normalized return. No fees, slippage, funding, borrow, capacity or execution modeling is included, so this cannot establish tradable alpha. Keep realized strategy alpha separate from predictive diagnostics.

Use only the exact retained archive. No new MEXC requests, workflow dispatches/edits, future capture, trading/capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Preserve source/historical-universe status as NOT_ESTABLISHED.
