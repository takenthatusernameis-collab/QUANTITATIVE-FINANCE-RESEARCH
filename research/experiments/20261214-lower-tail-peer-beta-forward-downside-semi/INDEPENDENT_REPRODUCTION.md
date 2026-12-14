# Independent reproduction — lower-tail peer beta

**Status: PASS for the frozen numerical result.** This is a separate implementation audit, not a second independent data source.

## Independent implementation

The primary calculation used pandas/NumPy with a Numba rolling-feature kernel. The independent implementation re-opened the exact ZIP and parsed each candle member using Python's standard-library `csv`, `gzip` and `zipfile`; it then rebuilt the return matrix, peer series and tail-beta feature with explicit NumPy loops and `partition`, and solved the per-symbol regressions through QR decomposition rather than the primary least-squares path.

Both implementations used the exact MEXC raw contract-detail response and exact predicate:
`futureType == 1`, `positionOpenType in {2,3}`, `state == 0`, `apiAllowed is not false`, and non-empty symbol.

## Reconciliation

| Quantity | Primary | Independent |
|---|---:|---:|
| Eligible contracts | 1,167 | 1,167 |
| Candle-member hashes verified | 1,167 | 1,167 |
| Valid adjacent-day returns | 618,076 | 618,076 |
| Feature rows | 468,557 | 468,557 |
| Model-ready symbols | 404 | 404 |
| Training rows | 249,162 | 249,162 |
| OOS rows | 136,148 | 136,148 |
| OOS dates | 337 | 337 |
| Baseline date-first QLIKE | 5.8053532432 | 5.8053532432 |
| Augmented date-first QLIKE | 281927.7770354454 | 281927.7770354446 |
| Augmented-minus-baseline | 281921.9716822021 | 281921.9716822014 |

Maximum absolute difference between the two daily QLIKE-difference series: **6.33e−8**.

Independent 5,000-draw circular seven-date bootstrap (seed 20261214) reproduced the 95% interval **[107.5904, 851113.9201]** to displayed precision.

## Process limitation

The independent reproduction validates the final strict-adjacent-day implementation. The primary session first ran and discarded a preliminary version that used default pandas fill behavior; the correction was committed before the final recomputation, but after preliminary outcomes had been seen. The final result must therefore be treated as exploratory, not fully confirmatory.

## Audit conclusion

The primary disposition **TEST_COMPLETED_REJECT** is reproduced. The loss is dominated by unstable out-of-sample extrapolation in STRK_USDC and several other contracts. No post-outcome change to the cohort, feature, target, estimator, loss or decision rule was made.

Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. This is not trading alpha.

## Remaining repository gate

The exact current-main `research/validate_research_state.py` was fetched through the GitHub connector, but a genuine local Git checkout could not be obtained in this execution environment: `git clone https://github.com/...` failed with `Could not resolve host: github.com`. No reconstructed file snapshot is represented as a real checkout and no validator pass is claimed. Issue #126 remains OPEN pending validator execution in a genuine checkout and complete canonical state integration.
