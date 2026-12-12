# Reproduction

The primary runner requires Python 3, NumPy and pandas. The independent runner requires NumPy and the Python standard library. Neither runner makes network requests.

```bash
python -m unittest -v research/experiments/20261212-volatility-spell-duration-forward-rv/test_analysis.py

python research/experiments/20261212-volatility-spell-duration-forward-rv/analyze.py \
  --zip /path/to/mexc-historical-acquisition-48133793141.zip \
  --out /tmp/primary-results.json \
  --diagnostics /tmp/model-diagnostics.csv

python research/experiments/20261212-volatility-spell-duration-forward-rv/independent_reproduce.py \
  --zip /path/to/mexc-historical-acquisition-48133793141.zip \
  --out /tmp/independent-results.json
```

Both runners require archive SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de` and a passing ZIP CRC. The frozen manifest run ID is 48133793141; the artifact ID is 16212166674. No protected separate 256-panel indices 584–730 are read.
