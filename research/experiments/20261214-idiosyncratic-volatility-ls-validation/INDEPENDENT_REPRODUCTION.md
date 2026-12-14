# Independent portfolio-accounting audit

**Status: PASS, conditional on the frozen holdings.**

A second implementation using only Python standard-library ZIP/CSV/GZIP parsing (no pandas or primary panel-construction code) independently:
1. Rechecked the archive SHA-256 and ZIP CRC.
2. Rechecked candle and funding member SHA-256 values for all 888 symbols selected in the 158 recorded sleeve/holding blocks.
3. Re-read raw OHLCV open prices and raw funding settlement events.
4. Recomputed every selected long and short open-to-open return, funding cash flow under the fixed-entry-notional convention, and 52 bp round-trip fee/slippage.
5. Compared gross, funding and net values against the primary daily output.

All 158 blocks matched to absolute error below 1e-12 (reported maximum error 0.0 at printed precision).

**Important limitation:** this is an independent reproduction of portfolio accounting conditional on the holdings chosen by the primary pipeline. It does not independently reconstruct the 60-session leave-one-out residual-volatility signal, the daily ranks, or sleeve membership selection. It is therefore not a full independent raw-to-signal-to-portfolio reproduction. Issue #126 remains open until that second signal/ranking implementation and the offline research-state validator pass.

No independent source acceptance or historical-universe acceptance is implied.