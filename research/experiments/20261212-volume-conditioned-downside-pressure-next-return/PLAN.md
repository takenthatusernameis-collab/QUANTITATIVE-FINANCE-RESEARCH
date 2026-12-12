# Pre-outcome plan — high-volume downside pressure and next-session reversal

**Experiment ID:** `20261212-volume-conditioned-downside-pressure-next-return`  
**Disposition before execution:** FROZEN; no outcome metrics inspected.  
**Claim class:** one-step return forecast diagnostic only; not trading alpha or causal evidence.

## Candidate screen (maximum three)

| Candidate | Mechanism | Feasibility / distinction | Decision |
|---|---|---|---|
| A | Negative daily return accompanied by unusually high own-contract notional turnover may reflect temporary liquidity pressure; test whether this interaction predicts a next-observed-session rebound beyond the separate return and turnover main effects. | Directly measurable from MEXC daily OHLCV `close` and `amount`; within-symbol normalization avoids comparing unlike quote units. Distinct from unconditional reversal, turnover-surprise-to-RV, and cross-sectional lagged-return diffusion. | **SELECT** |
| B | Difference between quote-group notional-weighted and equal-weighted returns predicts subsequent group volatility. | Requires quote-group aggregation and overlaps the existing category×quote activity concentration / volume-surprise family; less distinct. | Do not test this cycle. |
| C | Own-return autocorrelation varies with turnover regime. | Literature-grounded but too close to already-tested own-return reversal and lagged-return diffusion; avoid cosmetic re-expression. | Exclude. |

## Economic rationale and literature

Campbell, Grossman and Wang (1993), *Trading Volume and Serial Correlation in Stock Returns*, QJE 108(4), 905–939, DOI 10.2307/2118454, model liquidity traders' demand shocks accommodated by risk-averse market makers. Their mechanism predicts that price changes on high-volume days may be more transitory and more likely to reverse than similar changes on low-volume days. This is a traditional-market theoretical/empirical reference, not evidence that the effect transfers to MEXC perpetuals.

Primary references: https://doi.org/10.2307/2118454 ; https://www.nber.org/papers/w4193

## Frozen hypothesis

**Prediction:** Among MEXC perpetuals, a negative close-to-close return accompanied by unusually high own-contract quote-notional turnover predicts a higher next-observed-daily-candle standardized return, beyond the separate main effects of the current return and turnover surprise.

- Unit: exact MEXC contract symbol; no cross-venue substitutions.
- Universe: exact current active cross-margin predicate from the pinned catalogue: `futureType == 1`, `positionOpenType in {2,3}`, `state == 0`, `apiAllowed is not false`, non-empty symbol. Preserve all 1,167 members and all categories, quote/settlement denominations; readiness is separate.
- Source: GitHub Actions run `48133793141`, artifact `16212166674`, ZIP SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.
- Feature date `t`: use each symbol's observed daily candles in timestamp order. Do not fill, interpolate, repair or bridge missing observations.
- Return: `r_t = log(close_t / close_{t-1})` for adjacent observed rows.
- Turnover surprise: `v_t = log1p(amount_t) - median(log1p(amount_{t-20:t-1}))`, using the prior 20 observed rows of that same symbol only. `amount` is never compared across symbols or quote denominations.
- Scale: `s_t` is the sample standard deviation of the prior 20 observed close-to-close returns for that symbol. Require finite positive `s_t`.
- Target: `y_{t+1} = log(close_{next} / close_t) / s_t`, where `next` is the next recorded daily candle for the same symbol. This is explicitly the next observed daily bar, not necessarily exactly 24 hours; report elapsed-time distribution and do not synthesize missing bars.
- Interaction: `p_t = max(-r_t / s_t, 0) * max(v_t, 0)`.
- Baseline predictors: `r_t/s_t`, `v_t`, and an intercept per symbol (symbol fixed effects).
- Augmented model: baseline plus `p_t`.
- Training: target timestamps through 2024-12-30 UTC. Purge target timestamp 2024-12-31 UTC. OOS: target timestamps from 2025-01-01 UTC through the final usable pinned observation.
- Model readiness: at least 100 valid training rows per symbol; do not remove symbols from the catalogue. Report readiness by category and quote.
- Estimation: pooled OLS with symbol fixed effects; center predictors and target by training symbol means; estimate slopes on training only. Apply training symbol means/slopes to OOS. No OOS fitting, tuning or normalization.
- Primary metric: date-first mean squared error of standardized next-observed returns, with each OOS target date equally weighted after within-date averaging across eligible symbols.
- Uncertainty: 5,000 circular moving-block bootstrap replications of the date-level paired augmented-minus-baseline loss difference, block length seven dates, fixed seed `20261212`.
- Decision: `ADVANCE` only if interaction coefficient is positive, augmented MSE is lower, and the 95% block interval for augmented-minus-baseline loss is wholly below zero. `REJECT` if the interval is wholly above zero or coefficient is significantly opposite direction. Otherwise `INCONCLUSIVE`.

## Integrity checks

Verify the exact archive SHA-256 and ZIP CRC before parsing. Reconcile all 1,180 catalogue records, 1,167 eligible unique symbols and all per-symbol candle members. Validate positive OHLC/amount, OHLC inequalities and unique ordered timestamps; exclude the six source-quarantined malformed rows at their exact timestamps, without repair. Report rows and symbols lost for every readiness reason. Report category/quote membership separately from model readiness. Do not access protected 256-panel candle indices 584–730.

## Boundaries

Offline pinned data only. No new MEXC or other-venue requests, workflows/dispatches, future capture, credentials, proxy/VPN/IP rotation, schedule/cron or external automation changes, paper/mock trading, live trading or capital deployment. Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`. No strategy-alpha claim.
