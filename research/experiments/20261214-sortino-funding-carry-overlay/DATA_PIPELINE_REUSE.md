# MEXC data-pipeline architecture notes

## Purpose

This document records reusable engineering patterns for broad, auditable MEXC historical data acquisition. It is a design note for this repository, not a claim that every described capability is already present in the production collector.

## Patterns to preserve

- Refresh rolling historical data per instrument rather than re-downloading every instrument's full history on every run.
- Track coverage and missing daily timestamps independently by instrument and by source. A valid latest observation does not prove that earlier history is complete.
- Persist per-instrument progress, watermarks and failure status so interrupted acquisition can resume from the first missing or failed window.
- Use an authoritative bulk response only for the snapshot it actually represents; use documented per-instrument history endpoints for backfills and verify each response.
- Keep candles and funding independent. Validate and retain a completed source even when the other source fails for the same instrument.
- Preserve the complete raw catalogue and distinguish research membership from model-specific readiness or account eligibility.
- Keep strategy implementation and account constraints out of shared acquisition code. A strategy-specific cohort must not become a hidden global universe filter.

## Application to this experiment

The pinned source archive covers 1,167 active MEXC cross-margin perpetual contracts across the observed category and denomination groups. The experiment's common-numeraire portfolio calculation uses its eligible USDT-settled subset; the other settlement types remain preserved in source evidence and are not silently erased from the research catalogue.

The offline importer and validator is research/mexc_sortino_funding_overlay.py. It:

1. Reconstructs the exact active MEXC cross-margin universe from the raw contract catalogue.
2. Validates candle and funding members against the coverage-file SHA-256 values.
3. Fails closed on source status, funding-page reconciliation, row count or timestamp-order errors.
4. Preserves ragged histories, zero-candle cases and quarantined OHLCV rows instead of silently repairing them.
5. Uses funding only as realized settlement cash flow after price-based selection; settlement time is not treated as publication/availability time.

These are experiment-input integrity and offline-reproduction guarantees. They do not prove historical listing/delisting completeness, independent source acceptance, or that the current collector supports continuous incremental refresh. The broader target design and implementation-status boundary are specified in [the autonomous data-acquisition and historical-backtesting policy](../../../MEXC_AUTONOMOUS_HISTORICAL_BACKTEST_POLICY.md).

No new MEXC request, workflow dispatch/edit, future capture or schedule change was performed for this experiment.

