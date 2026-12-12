# UTC daily open-gap shock → next-day realized variance

Frozen 2026-12-12T00:16:33Z, before OOS metric calculation. Disposition: TEST_COMPLETED_REJECT. Exploratory forecast diagnostic only; not trading alpha.

## Hypothesis
The absolute discontinuity between a MEXC UTC daily candle open and the preceding UTC daily close contains information about the next consecutive daily close-to-close squared return beyond a trailing 10-day realized-variance baseline.

## Definitions and design
- Predictor at day t: absolute log(open_t / close_(t-1)).
- Target: [log(close_(t+1) / close_t)] squared.
- Baseline: OLS log(target) on log(mean of prior 10 squared close-to-close returns).
- Augmented: same baseline plus log(1 + absolute open gap).
- Only exact consecutive UTC daily observations; no fill, interpolation, bridging or calendar imputation.
- Fixed cohort: all 1,167 active cross-margin MEXC perpetuals under the Trend Quality predicate; all categories and quote/settlement denominations retained. Readiness is separate from membership.
- Chronological split: 70% of unique eligible dates for development; remaining dates OOS. One full predictor date purged at the boundary. All fitting and Duan smearing factors use development only.
- Primary metric: date-first mean QLIKE, q = log(forecast variance) + realized squared return / forecast variance. Lower is better.
- Uncertainty: 5,000 circular seven-date block bootstrap replications, seed 20261212, on date-first augmented-minus-baseline loss.
- No portfolio or trading claim.

## Exclusions
This is not a relabeling of momentum, reversal, OHLC-range estimation, turnover surprise, volatility-of-volatility, stale-bar catch-up, calendar effects, funding prediction, or listing-age effects. The candidate uses the UTC open/previous-close discontinuity as an information-shock feature and next-day squared close-to-close return as target.

## Decision rule
Advance only if augmented OOS QLIKE improves and the 95% block interval for augmented-minus-baseline loss is wholly below zero, with a non-degenerate development predictor and no material distribution shift. Reject if OOS loss is worse with interval wholly above zero. Otherwise inconclusive.

## Source and limitations
Pinned MEXC Actions run 48133793141, artifact 16212166674, ZIP SHA-256 eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de. Current-catalogue survivor cohort only. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. Protected 256-panel indices 584–730 were not accessed.
