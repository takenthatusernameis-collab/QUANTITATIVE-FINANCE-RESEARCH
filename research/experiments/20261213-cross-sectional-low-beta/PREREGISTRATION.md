# Pre-outcome freeze — cross-sectional low-beta anomaly

**Freeze timestamp:** 2026-12-13T05:50:30Z (before outcome calculation)  
**Parent:** issue #115.  
**Data:** MEXC run 48133793141, artifact 16212166674, SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.

## Candidate screen (0–2 each)
1. Rolling downside beta / low-risk premium: plausibility 2, distinctness 2, point-in-time fields 2, breadth 1, OOS feasibility 2, economic materiality 2 = 11/12. Select.
2. Return autocorrelation conditional on market state: excluded as close to prior momentum/diffusion/sign-pattern tests.
3. Amihud-style price impact: plausible but overlaps turnover/volume-surprise family and would require denomination-normalized notional comparability.

## Frozen hypothesis
Within sufficiently populated MEXC category × quoteCoin groups, instruments with lower trailing 60-session beta to the same-group equal-weight market return will have higher subsequent five-session returns than the highest-beta instruments (a cross-sectional low-beta premium).

- Universe: exact 1,167 active cross-margin perpetual cohort, retaining all categories, quoteCoin and settleCoin. No category/quote filter for membership.
- Signal date: UTC daily close t. Use only 60 consecutive daily close-to-close returns ending at t.
- Group benchmark: equal-weight mean return of other eligible group members on each date (leave-one-out for each instrument); group is raw metadata category × quoteCoin. A group-date requires at least 20 eligible peers. Preserve unclassified as a category.
- Beta: sample covariance of instrument returns with its leave-one-out group index divided by sample variance of that index over the trailing 60 complete aligned sessions. Require all 60 consecutive observations and positive benchmark variance.
- Formation: evaluate every fifth UTC session on a fixed calendar schedule (Monday UTC) after the first eligible signal; rank beta within each category × quoteCoin group with at least 20 eligible instruments. Long lowest beta quintile, short highest beta quintile; equal-weight within each leg and group. Combine group sleeves equally, then normalize total gross exposure to 2.0 (1.0 long, 1.0 short).
- Holding: next five consecutive UTC daily close-to-close returns, non-overlapping Monday-to-Friday signal/holding blocks; if the next five sessions are not all observed for an instrument, omit it from that block and renormalize only within its frozen group sleeve, reporting omissions. No forward fill.
- OOS: signal dates on/after 2024-01-01. Development period ends 2023-12-26. No tuning.
- Primary metric: equal-weight mean of daily NAV contributions aggregated over each non-overlapping five-session holding block, net of assumed costs; compare long-minus-short spread to zero and report benchmark/leg attribution. Report annualized return, volatility, Sharpe, max drawdown, turnover and block-bootstrap uncertainty across holding blocks.
- Cost assumption: 8 bp per one-way traded notional per side, plus 5 bp slippage per one-way traded notional per side; apply to actual entry and exit turnover. Show zero/2.5/5/10 bp slippage sensitivity. These are assumptions, not verified account fees.
- Missing data: preserve membership; model readiness and group eligibility are separate. No gap bridging, interpolation, row repair or cross-quote return conversion. Exclude only signal/target observations failing the frozen consecutive-history rules and report counts.
- Inference: circular 5-block bootstrap with 5,000 draws and fixed seed 20261213; report 95% interval for mean net block return and gross spread. This is exploratory due current-active survivor cohort and reuse of a shared archive.
- Decision: ADVANCE only if net mean return >0, 95% block interval lower bound >0, both legs' concentration/coverage diagnostics acceptable and independent reproduction agrees. REJECT if upper bound <0 or net result materially negative; otherwise INCONCLUSIVE. This is not trading authorization.

No parameter sweep, alternative beta horizon, group definition, portfolio width, holding period or cost tuning. No new MEXC requests, workflow dispatch, future capture, trading, credentials or automation changes. Do not access protected separate 256-panel candle indices 584–730. Source and historical-universe acceptance remain NOT_ESTABLISHED.
