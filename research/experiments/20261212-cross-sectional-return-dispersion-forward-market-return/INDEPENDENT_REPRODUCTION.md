# Independent reproduction — cross-sectional dispersion → five-session cohort return

The primary calculation iterated instrument arrays, formed valid daily log returns only across consecutive UTC-midnight bars, then accumulated date-keyed cross-sectional statistics and forward targets.

A separate vectorized pandas path rebuilt the same quantities:
- Rolling 20-return signal readiness plus an explicit rolling count of consecutive daily intervals.
- Forward five-return sums aligned by a five-row shift and rolling sum, with a separate consecutive-interval check.
- Date-grouped cross-sectional variance, target-complete mean return, counts and target coverage.
- Twenty prior consecutive market-return observations for the baseline predictor.

**Agreement:**
- 1,507 included dates matched exactly.
- Maximum absolute feature difference: 0.
- Maximum absolute target difference: 1.11e-16.
- Training/OOS date splits and counts matched exactly (434 / 1,068).
- A separate normal-equation OLS fit matched least-squares coefficients within 2.23e-15.
- Baseline and augmented OOS MSE matched to floating-point precision.
- Independent 5,000-replication circular seven-date bootstrap, seed 20261212, matched the 95% interval within 8.2e-20.

The two paths used different windowing/aggregation implementations. Both used the same hash-pinned raw MEXC archive and the same frozen specification; this is computational reproduction, not independent source provenance.
