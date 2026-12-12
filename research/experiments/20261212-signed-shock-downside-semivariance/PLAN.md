# Exploratory plan — signed return shock asymmetry and forward downside semivariance

**Design decision:** 2026-12-12, specified in-session before model fitting. The written GitHub plan was persisted after the calculation, so there is no independently timestamped pre-outcome preregistration. Treat this as exploratory. The archive and related literature have prior exposure.

## Mechanism and prediction
A leverage/asymmetric-volatility mechanism predicts that negative close-to-close return shocks may add information about subsequent downside variation beyond symmetric own-history volatility. Crypto evidence is mixed and may exhibit inverse asymmetry; this is a replication/transportability question, not an assumed fact.

## Candidate screen (0–2 each)
| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | Chronological feasibility | Materiality | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| Signed-shock asymmetry → forward downside semivariance | 2 | 1 | 2 | 2 | 2 | 1 | 10/12 |
| New intraday order-flow imbalance | 2 | 2 | 0 | 0 | 0 | 2 | 6/12 (no trades/order-flow data) |
| Contract-level quote/depth imbalance | 2 | 2 | 0 | 0 | 0 | 2 | 6/12 (no historical order-book panel) |

Selected the only testable candidate. The signed-shock family is not wholly novel; the contribution is a bounded MEXC cross-margin, all-category data replication with a downside-semivariance target.

## Data and cohort
- MEXC acquisition run 48133793141, artifact 16212166674.
- ZIP SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC verified.
- Exact predicate: futureType=1; positionOpenType in {2,3}; state=0; apiAllowed not false; non-empty symbol.
- 1,167 eligible of 1,180 catalogue perpetuals. Preserve all categories and quote denominations in membership.
- Six malformed candle rows remain source-quarantined; no repair/interpolation. Two eligible instruments have zero candle rows.
- Consecutive UTC daily close-to-close returns only; gaps are not bridged.

## Frozen definitions
At origin date t:
- r_t = log(C_t/C_{t-1}), only when timestamps are exactly one UTC day apart.
- Baseline predictors: log trailing five-session downside semivariance and log trailing 20-session total realized variance.
- Augmented predictors: baseline plus 100 max(-r_t,0) and 100 max(r_t,0), entered separately.
- Target: sum of squared negative close-to-close returns over t+1 through t+5. All five future returns must exist on consecutive UTC dates.
- Per-symbol OLS on log(target + 1e-10); training-only Duan smearing retransforms forecasts.
- Minimum 100 complete training observations per symbol.
- Development origins through 2023-12-31; OOS origins from 2024-01-08. This leaves a seven-date gap and prevents training targets crossing the OOS boundary.
- Primary metric: date-first mean QLIKE, log(prediction)+target/prediction.
- Uncertainty: 5,000 circular moving-block draws of seven consecutive OOS dates, seed 20261212.
- Directional prediction: negative shock adds useful information; no directional result is assumed.

## Interpretation boundary
This is forecast-only, not a causal leverage-effect estimate, trading strategy, execution simulation or alpha claim. Existing research has inspected overlapping crypto asymmetry mechanisms. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. The result is exploratory and conditioned on the current active catalogue.
