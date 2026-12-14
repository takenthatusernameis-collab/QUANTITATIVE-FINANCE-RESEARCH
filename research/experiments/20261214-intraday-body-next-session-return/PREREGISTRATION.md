# Pre-outcome freeze — intraday-body information diffusion to next-session body return

**Experiment:** 2026-12-14-intraday-body-next-session-return  
**Source:** MEXC run 48133793141 / artifact 16212166674 / SHA-256 eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de  
**Freeze status:** commit this file before calculating any target outcomes.

## Mechanism and prediction
A daily candle's open-to-close body return is a coarse proxy for price discovery during the exchange's UTC daily session. If information assimilation is incomplete, the signed body return may contain incremental information about the next observed session's body return after controlling for the prior close-to-close return. Frozen direction: positive incremental slope / lower OOS MSE.

This is not signed trade flow, intraday order-book evidence, causal information discovery or trading alpha.

## Cohort and data
Rebuild all 1,167 active cross-margin perpetuals from the 1,180-record raw MEXC catalogue using exactly futureType=1, positionOpenType in {2,3}, state=0, apiAllowed is not false and non-empty symbol. Preserve all categories, quote/settlement denominations, ragged history, two zero-candle symbols and six quarantined OHLCV rows. Verify archive SHA-256, ZIP CRC, all 1,167 candle and funding member hashes and coverage row counts. Funding is not used.

No protected separate 256-panel indices 584–730 may be accessed. No new MEXC requests or external data.

## Variables and timing
For symbol i and daily bar t:
- body_t = log(close_t / open_t)
- close_return_t = log(close_t / close_(t-1)), valid only for consecutive UTC 86,400-second bars
- target y_(t+1) = log(close_(t+1) / open_(t+1))
Predictors are known at close t; target is the next daily bar body. No missing date is bridged or filled. Require positive finite OHLC prices and the validated source rows.

## Split, baseline and primary metric
- Development: target dates through 2024-12-31.
- OOS: target dates 2025-01-01 through 2026-12-07.
- Baseline: per-symbol fixed effect plus lagged close-to-close return.
- Augmented: same baseline plus lagged open-to-close body return.
- Fit transformations/coefficients on development only. No OOS tuning.
- Primary metric: date-first mean MSE difference (augmented minus baseline), each date equally weighted.
- Report pooled and per-date counts, symbol/category readiness, coefficient and its sign.

## Dependence and decision rule
Use 5,000 circular seven-date moving-block bootstrap replications of the date-level paired MSE difference, seed 20261214. Advance only if augmented-minus-baseline mean is negative, its 95% interval is wholly below zero, and the fitted incremental body coefficient is positive. Reject if the interval is wholly above zero or the coefficient is non-positive with no MSE improvement. Otherwise inconclusive. If sample/model rank is insufficient, report infeasible; do not weaken thresholds.

## Claim boundary and constraints
This is an exploratory current-active survivor-cohort predictive diagnostic. It cannot establish historical universe completeness, causal price discovery, executable returns or trading alpha. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. No schedule/workflow/cron/external automation changes, trading/capital actions, credentials, proxy/VPN/IP rotation, or new MEXC requests.