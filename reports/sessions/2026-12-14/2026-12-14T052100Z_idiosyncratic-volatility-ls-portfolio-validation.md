# Session report — 2026-12-14: idiosyncratic-volatility portfolio validation

## Execution

The session exceeded the requested six-minute terminal wait using successive short intervals. The execution plan was iteratively refined around current-main reconciliation, the actual open assignment (#126), pre-outcome freezing, all-member hash verification, separate settlement-compatible sleeves, full-turnover costs, funding-history truncation, independent audit scope and a bounded successor.

The canonical README and issue #126 were fetched first. The exact workflow artifact 16212166674 was downloaded through the connected GitHub integration to the execution workspace. Archive SHA-256 matched `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC passed. The pre-outcome portfolio plan was committed as `b65ee94` before outcome calculation.

## Data and design

- 1,180 MEXC perpetual catalogue records; exact active cross-margin predicate retained 1,167.
- All 1,167 candle and 1,167 funding member-file hashes verified.
- 619,271 candle rows and 1,808,234 funding rows; funding page/count reconciliation passed for the retained 1,180-symbol acquisition.
- All categories, quote and settlement denominations remain in the cohort ledger. Two zero-candle symbols and six quarantined OHLCV rows were not repaired.
- Only two sleeves met the frozen 40-name catalogue minimum: typeLabel 0/USDT/USDT (697 names) and typeLabel 2/USDT/USDT (396 names). Other sleeves remain recorded below minimum.
- Non-overlapping five-session holds, close signal / next-open entry / open exit, 1x long + 1x short, equal dollar legs.
- 13 bp per traded notional per side, full 2x gross entry and exit turnover = 52 bp per block.
- Funding cash-flow sensitivity uses actual retained events and fixed entry notional; it is not fully mark-to-market funding P&L.

## Results

No-funding net means: typeLabel 0 −1.2597% per block (95% two-block interval [−1.8363%, −0.6700%]); typeLabel 2 −0.3440% ([−1.4033%, +0.7837%]). On 52 common dates, equal-sleeve mean −0.7876%, interval [−1.6343%, +0.1207%]. Observed-funding sensitivity mean −0.8013%, interval [−1.6912%, +0.0535%]. The frozen disposition is TEST_COMPLETED_INCONCLUSIVE.

The parent task's nominal 2025-01-01 start was narrowed before outcome inspection to 2025-06-20 because funding history is left-censored (earliest event in the full catalogue: 2025-06-17; symbol-specific starts vary). This deviation is disclosed in the preregistration/results. No outcome-blind MDE was available and none is claimed.

## Reproduction and limitations

A separate standard-library audit re-read raw candle/funding members for all 888 selected symbols and independently reproduced open-to-open price returns, observed funding cash flows and costs across 158 portfolio blocks to <1e-12 conditional on the frozen holdings. It did not independently rebuild the 60-session residual-volatility signal or ranking. The full primary runner and daily holdings JSON remain in the execution workspace and are not yet persisted as a complete repository bundle. The offline research-state validator was not run because no local checkout was available and direct GitHub cloning from the container failed DNS resolution. No validator pass is claimed.

Issue #126 remains open. Issue #127 is the canonical successor: complete full raw-to-signal independent reproduction and run the offline validator, then execute one distinct empirical hypothesis test. Source and historical-universe acceptance remain NOT_ESTABLISHED; no validated/promotable trading alpha is established.

No new MEXC requests, workflow dispatches/edits, future capture, trading/capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes occurred.
