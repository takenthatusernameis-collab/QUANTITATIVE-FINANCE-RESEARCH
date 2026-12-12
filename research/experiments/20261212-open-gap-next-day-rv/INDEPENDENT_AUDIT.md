# Independent numerical audit

The source archive SHA-256 was independently checked against the pinned task value and the ZIP CRC test passed. The raw MEXC contract catalogue was independently filtered with the exact predicate: futureType=1, positionOpenType in {2,3}, state=0, apiAllowed is not false, non-empty symbol. The resulting cohort count is 1,167.

A second implementation used NumPy least-squares rather than scikit-learn LinearRegression. The primary analyze.py deterministically rebuilds the intermediate paired_panel.csv from the exact pinned archive; independent_audit.py then reads that generated intermediate and recomputes model fitting, smearing, QLIKE and bootstrap without importing the primary model. The intermediate panel is reproducible and is not committed as a separate large data artifact. It independently reconstructed:
- Baseline coefficients [-3.0108171294377644, 0.720164298471011].
- Augmented coefficients [-3.010812800517973, 0.7201653359057469, 91.44496710880175].
- Smearing factors [5.430194630480336, 5.430201842875635].
- Baseline QLIKE -4.782408366764581.
- Augmented QLIKE -4.782218082554770.
- Delta +0.0001902842098099335.
- Seven-date circular bootstrap 95% interval [+0.000073786612758, +0.000335063560716].

These match the primary outputs to floating-point precision. Development and OOS row counts and the 648 date-level paired observations also match.

The audit confirms a serious predictor-prevalence shift: 14 nonzero observations in development versus 1,037 OOS. The independent reproduction supports rejection, not advancement. The full raw archive was used only from the already-existing Actions artifact; no market-data request was made. Protected indices 584–730 were not opened.
