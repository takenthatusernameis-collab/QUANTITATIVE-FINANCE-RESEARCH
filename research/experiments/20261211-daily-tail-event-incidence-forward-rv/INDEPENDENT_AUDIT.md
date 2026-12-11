# Independent audit — daily tail-event incidence forecast

**Audit status: PASS — independent reconstruction matches the primary result.**

The verifier reads the original pinned acquisition ZIP independently; it does not consume the primary analyzer's intermediate symbol samples or fitted predictions. It uses Python csv.reader rather than DictReader, statistics.median rather than NumPy median, and numpy.linalg.pinv rather than numpy.linalg.lstsq. The analysis paths therefore independently reconstruct returns, the robust threshold reference, event counts, forward targets, per-symbol fits and OOS scoring.

## Input checks

- Archive: MEXC Futures run 48133793141 / artifact 16212166674.
- SHA-256: eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de.
- ZIP member CRC test passed.
- Raw catalogue count: 1,180; eligible active cross-margin perpetuals: 1,167.
- Coverage CSV hash and one-to-one symbol reconciliation passed.
- Each retained eligible candle file was checked against its coverage hash and declared row count. OHLC and timestamp invariants were reconstructed independently.
- Both partial-row-quarantine sidecar hashes passed; the malformed rows remained excluded.

## Reproduction checks

All checks passed:

| Check | Independent result |
|---|---|
| Eligible universe symbol digest | Exact match |
| Eligible count | 1,167 exact match |
| Model-ready symbols | 152 exact match |
| Training observations | 94,850 exact match |
| OOS symbol-date observations | 162,336 exact match |
| OOS decision dates | 1,068 exact match |
| Baseline date-first QLIKE | -3.070820515553724 |
| Augmented date-first QLIKE | -3.000310464088295 |
| Baseline-minus-augmented QLIKE improvement | -0.070510051465430 |
| Seven-date bootstrap 95% interval | [-0.088857999277013, -0.054092420953279] |
| Baseline date-first log-RMSE | 1.011321411687625 |
| Augmented date-first log-RMSE | 1.028660501594635 |
| Symbols per OOS date | 152 on every date |

Numerical metric agreement is within 1e-10; bootstrap endpoints agree within 1e-9. The source script also regenerated deterministic OOS-date and symbol CSV files with SHA-256 values recorded in results.json.

## Conclusion

The independent reconstruction confirms the primary analyzer's disposition: **TEST_COMPLETED_REJECT**. The baseline-minus-augmented QLIKE difference is negative and its 95% block interval is entirely below zero. This confirms rejection of this frozen forecast specification; it does not reject all possible tail/jump risk measures.

The primary analysis and independent verifier are committed as analyze.py and independent_verify.py beside PLAN.md, RESULTS.md and results.json. The two regenerated detailed CSVs are not committed; they can be regenerated with the primary script and their hashes are preserved in results.json.

Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. This is forecast-only, not trading alpha. No validated/promotable trading alpha is established.
