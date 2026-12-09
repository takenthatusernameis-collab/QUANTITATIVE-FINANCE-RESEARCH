# Reproducing the low-volatility replication

Requirements: Python 3, NumPy, pandas and SciPy.

The script reads the committed compact input panels, verifies their SHA-256 values and the exact 256-symbol digest, truncates the outcome matrix at index 583, and writes `RESULTS.json` and `WEEKLY_RESULTS.csv`.

From the repository root:

```bash
python research/mexc_low_volatility_premium.py
python research/test_mexc_low_volatility_premium.py
```

The source recovery artifact is GitHub Actions run 47902763003, artifact 16097339015. The source manifest records the archive, coverage, catalogue and compact-panel hashes. The study is a fixed current-catalogue survivor cohort, not a historically accepted MEXC universe. Funding settleTime is an event timestamp, not publication availability. No live trading or execution-quality claim is implied.
