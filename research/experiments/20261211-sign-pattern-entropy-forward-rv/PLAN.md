# Sign-pattern entropy → five-session forward realized variance

**Frozen before OOS outcome evaluation — 2026-12-11.**  
**Mechanism:** temporal uncertainty in the ordering of return directions.  
**Directional prediction:** greater rolling three-return sign-pattern entropy predicts higher next-five-session realized variance, conditional on trailing realized variance.  
**Target class:** forecast diagnostic only, not strategy alpha.

## Candidate screen

Three distinct data-feasible candidates were considered: (1) temporal sign-pattern entropy; (2) volatility-of-volatility, excluded because it is too close to the already tested HAR-RV/volatility-clustering family; (3) cross-sectional concentration of activity, excluded because category×quote activity HHI has already been tested. Candidate (1) was selected because it measures ordering complexity of a single instrument's return-sign path, not cross-sectional dispersion, commonality, turnover surprise or lagged-return diffusion.

Literature context: Christoffersen & Diebold (2006), *Financial Asset Returns, Direction-of-Change Forecasting, and Volatility Dynamics*, Management Science, DOI 10.1287/mnsc.1060.0520, links sign dependence and volatility dynamics. Pele & Mazurencu-Marinescu-Pele (2019), *Using High-Frequency Entropy to Forecast Bitcoin's Daily Value at Risk*, DOI 10.3390/e21020102, studies entropy-based risk forecasting. These motivate a test, not a claim of novelty.

## Frozen definitions

For each MEXC instrument, calculate close-to-close log returns only across consecutive UTC daily bars. Do not bridge gaps.

At decision date t, encode each three-return sign word ending at t as one of eight states (negative=0, nonnegative=1; chronological bits). Compute normalized Shannon entropy over the latest 38 overlapping three-return words, corresponding to 40 consecutive daily returns:

H_t = -sum(p_k log p_k) / log(8).

The target is sum of squared returns at t+1 through t+5, requiring five consecutive daily returns. Baseline predictors are log RV1, log RV7 and log RV28, where each uses only returns ending at or before t. Augmented model adds training-standardized H_t.

Both models are pooled OLS in log forward variance with instrument fixed intercepts. Residual smearing is estimated on training observations only. Positive forecasts are evaluated using QLIKE. Primary aggregation is mean QLIKE per date across eligible instruments, then equal-weight mean across dates.

## Sample and controls

- Source: MEXC run 48133793141, artifact 16212166674.
- ZIP SHA-256: eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de.
- Universe predicate: futureType=1; positionOpenType in {2,3}; state=0; apiAllowed is not false; non-empty symbol. Preserve all categories and quote/settlement types.
- Training decision dates: through 2023-12-26 inclusive; five-day target purge.
- OOS decision dates: 2024-01-01 through 2026-12-03 inclusive.
- Model readiness: at least 60 complete training rows per instrument; this is a model-specific eligibility rule, not universe membership.
- Entropy standardization uses training mean and standard deviation only.
- Primary uncertainty: 5,000 circular moving-block bootstrap replicates of seven consecutive OOS decision dates, seed 20261211.
- No parameter search, no access to protected 256-panel indices 584–730, no new data requests, no future-data capture.

Advance only if the augmented model's OOS mean date-level QLIKE is lower and the 95% block interval for augmented-minus-baseline loss is wholly below zero. Otherwise classify as REJECT if the interval is wholly above zero or INCONCLUSIVE if it crosses zero. 
