# Independent reproduction

A materially separate standard-library/NumPy implementation parsed the pinned ZIP directly (without pandas or Statsmodels), rechecked the archive SHA-256/CRC, rebuilt the 1,167-member cohort, verified all 1,167 selected candle-member hashes against coverage.csv, and reconstructed the exact 31-close window.

It independently reproduced n=1,100, baseline adjusted R² 0.2351018055, augmented adjusted R² 0.2770142680 and the log(priceCoefficientVariation) coefficient +0.5612745231. It also independently repeated the 5,000 within-typeLabel × quoteCoin residualized-feature permutations (seed 20261213), obtaining p=0.00019996.

The independent design-matrix audit identified a singleton raw typeLabel=3 fixed-effect cell with leverage 1.0. Consequently full-sample HC3 is non-estimable; the finite nominal Statsmodels output is not treated as valid inference. Removing only that singleton as a disclosed diagnostic reproduces HC3 SE 0.12192556 and 95% interval [0.32230482,0.80024423] at n=1,099. This sensitivity does not replace the frozen primary sample.

Conclusion independently agrees: TEST_COMPLETED_INCONCLUSIVE under the frozen rule, despite a positive point estimate and permutation result. No causal, historical forecast or trading-alpha claim.
