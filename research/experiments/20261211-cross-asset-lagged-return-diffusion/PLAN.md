# Frozen plan — MEXC cross-asset lagged-return information diffusion

ID: MEXC-CROSS-ASSET-LAGGED-RETURN-DIFFUSION-2026-12-11  
Status: exploratory in-session freeze; not independently preregistered.

## Candidate comparison (six components, 0–2 each)
A. Same-category, strict leave-one-out peer return diffusion: plausibility 2, distinctness 2, point-in-time fields 2, all-category breadth 1, OOS feasibility 2, economic materiality 1 = 10/12. Selected.
B. BTC-only lagged return predicting all other instruments: 2, 1, 2, 0, 2, 1 = 8/12. Not tested; narrower crypto-centric scope.

## Hypothesis
A focal MEXC perpetual's next UTC daily close-to-close log return contains incremental predictable information from the preceding UTC day's return of other instruments in the same explicit MEXC metadata category, beyond its own prior-day return. Prediction: the peer coefficient is positive and the augmented model reduces OOS MSE.

## Source and cohort
Only existing Actions run 48133793141 / artifact 16212166674. ZIP SHA-256 eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de. Exact predicate: futureType==1, positionOpenType in {2,3}, state==0, apiAllowed is not False, non-empty symbol. Retain all 1,167 eligible instruments and all categories/denominations. Current-catalogue survivor cohort, not a proven historical universe.

## Variables and timing
Daily return r(i,t)=log(close(i,t)/close(i,t-1)) only for adjacent timestamps exactly 86,400 seconds apart. Peer(i,t) is the same-category, same-UTC-date mean return of all other observed instruments; require at least five other peers. Predict next consecutive daily return r(i,t+1). No gaps bridged; no funding predictors.

## Models and split
Training decisions: 2021-01-21 through 2023-12-26. OOS outcomes: 2024-01-01 through 2026-12-03. Per-symbol training mean is the intercept. Baseline pooled within-symbol OLS: demeaned target ~ demeaned own lag. Augmented: baseline plus demeaned peer lag. Fit training only; require at least 100 training and 20 OOS paired rows per symbol.

## Metric and uncertainty
Primary: date-first MSE, equal-weight symbols within date and then dates. Compare augmented minus baseline; negative is better. 5,000 circular moving-block bootstrap draws, 7-date blocks, seed 20261211.

## Integrity and boundaries
Verify ZIP SHA/CRC and manifest; contiguous daily returns; all-category readiness. No protected separate 256-panel indices 584–730. No new market-data requests, workflows, future capture, paper/mock trading, live trading, capital deployment, credentials or schedule changes. Source and historical-universe acceptance remain NOT_ESTABLISHED.
