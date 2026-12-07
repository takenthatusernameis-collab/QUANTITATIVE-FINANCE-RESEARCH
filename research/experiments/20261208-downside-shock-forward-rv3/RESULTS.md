# MEXC downside-shock asymmetry and forward three-day realized volatility

**Disposition: exploratory conditional volatility diagnostic; not a trading strategy or evidence of independent confirmation.**

- Fixed cohort: 256 current-catalogue survivor contracts.
- Common candle calendar: 2024-12-07T00:00:00Z through 2026-12-07T00:00:00Z (731 daily bars).
- Scheduled events: 221; valid OLS 221; invalid OLS 0.
- First/last signal day: 2025-02-10T00:00:00Z / 2026-12-02T00:00:00Z.
- Development/holdout valid events: 154 / 67.
- Input candle SHA-256: 82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24.

## Primary conditional downside coefficient

| Segment | Valid events | Mean beta_down | Median | Population SD | Fraction positive |
|---|---:|---:|---:|---:|---:|
| All valid events | 221 | -0.004636630092455993 | -0.0029613114560719817 | 0.015498753939728369 | 0.4072398190045249 |
| Development | 154 | -0.0038196351586275486 | -0.002890993006867705 | 0.01567957970176723 | 0.4025974025974026 |
| Chronological holdout | 67 | -0.00651449904483779 | -0.0029613114560719817 | 0.014906110877598855 | 0.417910447761194 |

Descriptive circular moving-block bootstrap 95% interval for mean beta_down: [-0.006567674442452711, -0.0025949370044502035].

Model: log1p(forward_RV3) = intercept + beta_down*down + beta_abs*zscore(abs_move) + beta_prior*zscore(prior_RV5) + error.

Predictors are standardized within event using population standard deviation; down is 1 for a strictly negative signal-day return and 0 otherwise. prior_RV5 includes the signal-day return; forward_RV3 begins strictly after the signal-day close.

A positive beta_down is a conditional cross-sectional association, not a causal effect. Each event is fit independently; development/holdout splits are descriptive chronology.

## Raw downside versus non-negative return observations

| Side | Observations | Mean forward RV3 | Median forward RV3 |
|---|---:|---:|---:|
| Downside | 29730 | 0.07362935697357957 | 0.06122500707020397 |
| Non-negative | 26846 | 0.07745192278669007 | 0.06112097995103159 |

Pooled downside-minus-nonnegative mean difference: -0.0038225658131104956.
Mean event-level downside-minus-nonnegative mean difference: -0.005874453619382792.

## Absolute signal-move quintiles

| Quintile (low to high absolute move) | Symbols per event | Downside count | Non-negative count | Pooled mean difference | Mean event difference |
|---:|---:|---:|---:|---:|---:|
| 1 | 51 | 5799 | 5472 | -0.0002832127488901215 | -0.0017893441473219238 |
| 2 | 51 | 6070 | 5201 | -0.0006066966164684495 | -0.00016129760569256487 |
| 3 | 51 | 6163 | 5108 | -0.0009768084445348074 | -0.00401820760343305 |
| 4 | 51 | 6059 | 5212 | -0.0022866483276553773 | -0.003340009706716473 |
| 5 | 52 | 5639 | 5853 | -0.011772768089567842 | -0.016473185395700363 |

## Invalid regression events

No scheduled event was invalid for the frozen OLS model.

## Frozen design and interpretation limits

- Exact 256-symbol cohort from the pinned MEXC source manifest; no performance-based inclusion or exclusion.
- Signal schedule preserved from the preceding RV3 study: indices 65, 68, 71, ... 725 (221 scheduled events).
- Five completed signal-side returns feed prior RV5; the three target returns begin after the signal close.
- Absolute-return quintiles are sorted ascending with symbol-ascending tie-breaks; sizes are 51, 51, 51, 51 and 52.
- No parameter search, threshold optimization, trading P&L, portfolio, funding feature or paper simulation.
- The data panel has prior repository exposure from trend/HODL, CLV and volatility-compression research; the holdout is hypothesis-specific exploratory assessment, not pristine untouched history.
- The 256 symbols are current-catalogue survivors. Historical listing/delisting completeness is not established.
- Daily close-to-close RV3 is an OHLC proxy, not intraday realized volatility.
- Source acceptance: NOT_ESTABLISHED; historical-universe acceptance: NOT_ESTABLISHED.

## Reproducibility

- Script SHA-256: 0a89096d2b1b78e9544c3c60f8496493de99219493a524fdb2b97d9d193dff89.
- Preregistration SHA-256: c23d7877a805bdfffcafb8d309b54f1d9093a4fcde09a5b451203995fedb78de.
- Source manifest SHA-256: f481853abf61364959b835c7ea42c8d69760b1f1b5d137e2ee532b7088ce7c5f.
- Candle panel SHA-256: 82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24.
- The shared input loader verifies both committed panel hashes, cohort membership, row counts, UTC daily timestamps, monotonicity, gaps and OHLC invariants before the study runs.
