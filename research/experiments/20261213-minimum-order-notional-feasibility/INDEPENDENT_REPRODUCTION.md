# Independent reproduction — MEXC minimum-order notional feasibility

The analysis was independently rebuilt from the hash-pinned ZIP using a separate standard-library implementation. It does not import the primary runner and does not use NumPy, pandas or Statsmodels. It independently parses the catalogue and coverage file, verifies every eligible compressed candle member hash, checks the completed-bar cutoff, computes lot rounding and the linear/inverse notional branches, and runs its own quote-demeaned category model using Gaussian elimination and a separate Python `random.Random` permutation stream.

## Reproduced facts

- Archive SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; CRC PASS.
- Exact eligible cohort: 1,167; candle hashes verified: 1,167; parsed rows: 619,271.
- Category counts, quote counts and settlement counts match the primary output exactly.
- Assessable contracts: 1,160; not assessable: 7.
- Five quote-unit line: 1,109 feasible; 51 over; 7 not assessable; total not feasible 58 (4.9700086%).
- Fifty quote-unit line: 1,156 feasible; 4 over; 7 not assessable; total not feasible 11 (0.9425878%).
- All 22 non-empty category × quoteCoin × settleCoin cells match the primary output.
- Quote-demeaned category partial R²: 0.04795231715307209 versus primary 0.04795231715307210.
- 5,000 within-quote category permutations: 0/5,000 at least as large as observed; add-one p=0.0001999600079984003.
- Frozen disposition independently confirmed: **TEST_COMPLETED_REJECT**.

The primary and independent calculations agree on all preregistered decision metrics. Minor floating-point differences in the partial R² are below `1e-14`; the permutation p-value is identical. The independent random number generator is deliberately different from NumPy’s primary RNG, while both obtain zero exceedances.

Run with `python independent_reproduce.py --artifact /path/to/mexc-historical-acquisition-48133793141.zip --output independent_reproduction.json`.
