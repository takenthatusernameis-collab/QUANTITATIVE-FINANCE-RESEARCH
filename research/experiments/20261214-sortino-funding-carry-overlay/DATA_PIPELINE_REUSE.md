# MEXC data pipeline reuse: Crypto Betting Against Beta → Quantitative Finance Research

## What was reused

The Crypto-Betting-Against-Beta MEXC runner provides useful acquisition patterns:

- refresh rolling daily history per instrument rather than refetching every instrument's full history;
- detect missing daily stamps and distinguish insufficient history from request failures;
- resume from persisted per-instrument market data and retain instrument-level status;
- use a bulk market ticker feed with a REST fallback for current snapshots.

The BAB wrapper's refresh_bab_rolling_history and ticker fallback are part of a paper-simulation runner that imports its high_vs_low implementation from a sibling engine package. Its universe also applies BAB-specific account eligibility and instrument exclusions. Copying that runner wholesale would import a beta strategy, paper-account/execution code and a narrower eligibility policy—not a reusable historical funding collector.

## Adaptation in QFR

The study therefore reused the acquisition architecture, not the paper engine. The self-contained offline importer/validator is research/mexc_sortino_funding_overlay.py. It applies the relevant robust patterns:

1. reconstruct the exact active MEXC cross-margin universe from the raw contract catalogue;
2. validate each instrument's candle and funding member against coverage.csv SHA-256 values;
3. fail closed on source status, funding-page reconciliation, row-count or timestamp-order errors;
4. preserve per-instrument ragged histories, zero-candle sources and quarantined OHLCV rows rather than silently repairing them;
5. use funding history only as realized settlement cash flow after price-only selection.

The pinned QFR archive is already broader than the BAB paper universe: 1,167 active cross-margin contracts across all categories, versus the BAB runner's roughly 1,000 USDT-account-eligible contracts. It contains 620,033 daily candle rows and 1,812,557 funding rows, with all funding pages reconciled. The 1,095 USDT-settled contracts form the common-numeraire portfolio cohort; the other 72 settlement types remain preserved in the source audit.

No new MEXC request, workflow edit/dispatch, future capture or schedule change was made. The archive SHA-256 is frozen in PREREGISTRATION.md and RESULTS.json.
