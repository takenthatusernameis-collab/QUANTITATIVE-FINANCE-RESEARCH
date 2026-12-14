# Exploratory freeze — weekend calendar indicator → next-day realized variance

**Status:** exploratory specification recorded after the analysis run; this is not a valid pre-outcome preregistration. The outcome was already observed before this document was committed. Do not treat the result as confirmatory.

## Question
Does a Saturday/Sunday target-day indicator add information to next-day squared-return forecasts beyond own-contract HAR-style realized-variance features?

## Mechanism
Calendar-time participation and trading-session composition may create a weekend variance regime. This is distinct from the repository's tested volume, correlation, volatility-memory, tail-beta, momentum, reversal, funding and intraday-price-shape mechanisms.

## Data and cohort
Pinned MEXC Futures archive run 48133793141 / artifact 16212166674 / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`. Apply the exact active cross-margin predicate to the observed 1,180-contract catalogue; retain the resulting 1,167 membership records, all categories, quote/settlement denominations, ragged histories and reason-coded gaps. No protected separate 256-panel indices 584–730.

## Construction
Use adjacent UTC daily closes only (exact 86,400-second intervals); do not bridge missing days. At decision day t, predictors are log trailing 1-, 5- and 22-observation mean squared close-to-close returns. Target is the next adjacent daily close-to-close squared return. Weekend indicator refers to the target date (Saturday or Sunday).

Training target dates precede 2025-01-01; OOS target dates begin 2025-01-01. Retain symbols with at least 100 training rows. Estimate pooled within-symbol fixed-effect OLS on log(target variance + 1e-12). Baseline contains the three HAR predictors; augmented model adds the weekend indicator. Evaluate date-first mean QLIKE with forecast exponent clipped to [-30, 10]. Circular seven-date bootstrap, 5,000 draws, seed 20261214.

## Process caveat
This freeze was written after the outcome run. It documents the executed specification but cannot cure the lack of a committed pre-outcome freeze. Result is exploratory only; no tuning or alternate weekend definitions are authorized under this experiment ID.
