# Rolling 20-session drawdown depth → five-session forward realized variance

Frozen in-session before relevant OOS outcomes were inspected; exploratory, not independently preregistered.

## Hypothesis
A contract's current log drawdown from its trailing 20-session closing-price peak contains incremental information about its next-five-session realized variance beyond its own recent realized-variance history. Prediction: deeper drawdowns (more negative depth) associate with higher forward variance; the fitted coefficient on signed drawdown depth should be positive.

## Definitions
- At decision date t: DD20 = log(close_t / max(close[t-19:t])), using 20 consecutive valid daily closes including t.
- Baseline predictors: log(RV1_t), log(RV7_t), log(RV28_t), each the sum of squared close-to-close log returns over the named trailing consecutive sessions.
- Augmented model: baseline plus signed DD20.
- Target: sum of squared close-to-close log returns over the next five consecutive daily sessions.
- Separate OLS fits per symbol; minimum 100 training rows per symbol; Duan smearing estimated on training residuals only.
- Development: decision dates 2021-01-01 through 2023-12-26. OOS: 2024-01-01 through 2026-12-07. Five-session forward target purge is enforced by the date boundary.
- Primary metric: date-first mean QLIKE across scored instruments, lower is better.
- Uncertainty: 5,000 circular seven-date block-bootstrap replications, seed 20261212, on date-first augmented-minus-baseline loss.

## Cohort and integrity
Pinned MEXC acquisition run 48133793141, artifact 16212166674, ZIP SHA-256 eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de. Apply exactly the 1,167 active cross-margin perpetual predicate: futureType=1, positionOpenType in {2,3}, state=0, apiAllowed is not false, non-empty symbol. Preserve every category and quote/settlement denomination at membership level. Remove only the six source-quarantined malformed rows; no repair, fill, interpolation or gap bridging. Model readiness is separate from universe membership. No protected 256-panel indices 584–730 are accessed.

## Decision rule
Advance only if augmented OOS QLIKE improves and the 95% block interval for augmented-minus-baseline loss is wholly below zero, with the predicted coefficient direction and adequate stable coverage. Reject if the interval is wholly above zero or coefficient direction is contrary. Otherwise inconclusive.

## Limitations
Current-active catalogue survivor cohort; historical listing/delisting and catalogue exhaustiveness are not established. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. Forecast diagnostic only; no portfolio returns or trading alpha tested.
