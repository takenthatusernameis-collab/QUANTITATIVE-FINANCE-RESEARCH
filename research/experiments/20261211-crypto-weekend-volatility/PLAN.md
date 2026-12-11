# Frozen plan — crypto perpetual weekend risk premium

**Frozen:** 2026-12-11T12:15:00Z, before outcome calculations.
**Archive:** Actions run 48133793141 / artifact 16212166674; SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.
**Product/cohort:** MEXC Futures perpetuals satisfying the exact Trend Quality active cross-margin predicate: futureType=1, positionOpenType in {2,3}, state=0, apiAllowed is not false. Apply the repository's canonical `classify_mexc_category` and retain only `crypto_digital_asset`, because weekend institutional-participation differences are the stated crypto-specific mechanism. No quote filter. This is a fixed current-catalogue survivor cohort, not a historically complete universe.
**Hypothesis:** reduced institutional participation / different market microstructure on UTC weekends yields higher absolute daily close-to-close returns than weekdays for crypto perpetuals.
**Primary variable:** per-symbol absolute log return from adjacent UTC daily closes; retain only exact 86,400-second adjacent observations. No gap bridging or interpolation.
**Aggregation:** equal-weight mean across available selected contracts per UTC date; weekly comparison requires both Saturday and Sunday and at least four weekdays with observations. Week assigned by UTC Monday.
**Development:** weeks beginning 2021-01-01 through 2023-12-31. **OOS:** weeks beginning 2024-01-01 through 2026-12-07.
**Primary effect:** mean weekly (weekend mean cross-sectional absolute return minus weekday mean). Two-sided circular moving-block bootstrap, four-week blocks, 10,000 resamples, seed 20261211. Also report weekend/weekday ratio and annual OOS effects.
**Advance criterion:** positive point estimate, lower 95% interval above zero, and positive effect in all three OOS calendar years. A non-positive estimate rejects the positive-premium hypothesis. No trading-alpha claim.
