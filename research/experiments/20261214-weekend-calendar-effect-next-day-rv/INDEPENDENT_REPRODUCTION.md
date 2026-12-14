# Independent reproduction — weekend calendar effect

A second implementation used Python standard-library ZIP/GZIP/CSV parsing rather than pandas CSV ingestion, then NumPy least-squares estimation. It independently reconstructed the exact 1,167 active cross-margin membership predicate from the pinned catalogue and read each candle member directly from the raw ZIP.

Reproduced:
- Model-ready symbols: 241 (all raw typeLabel 0).
- Training rows: 187,637.
- OOS rows: 170,146.
- OOS dates: 706.
- Baseline QLIKE: 4.508891041836003.
- Augmented QLIKE: 4.504757513369873.
- Mean loss difference: −0.004133528466128795.

The independent implementation did not recompute the circular block-bootstrap interval. No exact validator pass or real Git checkout is claimed. This is an independent point-estimate/sample reconstruction, not full source acceptance.
