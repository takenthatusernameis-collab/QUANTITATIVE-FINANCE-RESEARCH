# Independent reproduction

A separate implementation using pandas and Statsmodels independently parsed the exact pinned archive, verified all 1,167 selected candle-member SHA-256 values against coverage.csv, rebuilt the 30-return window, calculated leave-one-out market residuals and refit the cross-sectional regression.

It reproduced the indexOrigin coefficient as −0.1390242785. Because the full sample includes a singleton raw typeLabel=3 stratum, HC3 is not estimable on the full sample. A disclosed sensitivity excluding that single observation (n=1,099) gives HC3 SE 0.1004312 and 95% CI [−0.3358658,+0.0578173]. The independently computed 5,000-draw within-typeLabel × quoteCoin permutation p-value was 0.21676.

The independent path agrees with the primary conclusion: the directional estimate is negative, but the evidence does not meet the frozen advance criteria. It remains INCONCLUSIVE. This is not a second independent market sample; it is a computational reproduction.
