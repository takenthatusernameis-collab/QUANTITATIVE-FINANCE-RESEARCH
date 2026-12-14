# Independent raw-to-signal-to-portfolio audit — 2026-12-14

## Disposition

**Full signal/ranking reconstruction: PASS against the published portfolio aggregates.**  
**Issue #126: remains OPEN pending canonical state-validator execution and complete research-board integration.**  
**Issue #127: remains OPEN; its separate mandatory new-hypothesis test is not yet executed in this session.**

## Execution environment and source

The exact retained GitHub Actions artifact was downloaded without any new MEXC request:

- Run: 48133793141
- Artifact: 16212166674
- Archive SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`
- ZIP CRC: PASS
- Catalogue: 1,180 records
- Exact active cross-margin predicate: 1,167 contracts
- Valid candle rows: 619,271
- Candle member hashes: 1,167/1,167
- Funding member hashes: 1,167/1,167
- Funding all-pages manifest flag: true
- Signal-ready symbol series reconstructed: 1,147

All categories and quote/settlement denominations remain in the membership audit. Two zero-candle symbols and six quarantined OHLC rows were not repaired or bridged. No protected separate 256-panel indices 584–730 were accessed.

## Independent method

A materially separate standard-library implementation reads the original ZIP, verifies each member hash, reconstructs consecutive UTC daily log returns, builds contemporaneous leave-one-out peer returns within raw `typeLabel × quoteCoin`, and computes the exact 60-observation sample standard deviation of residual returns.

For each frozen five-calendar-day signal date from 2025-06-20 through 2026-11-27, it requires the complete next-open-to-exit-open path before ranking. Within each raw `typeLabel × quoteCoin × settleCoin` sleeve, names are sorted by (signal, symbol), the lowest half is long and highest half short, with equal weights. The standard-library implementation independently recalculates open-to-open leg returns and observed funding cash flows.

The resulting complete daily holdings are persisted by the runner to a machine-readable JSON output supplied by the operator at runtime. No primary daily holdings file was available in the repository; the independent implementation does not depend on the missing primary workspace file.

## Reproduced portfolio results

| Sleeve | Blocks | First signal | Last signal | Mean gross | Mean net, no funding | Mean observed-funding sensitivity |
|---|---:|---|---|---:|---:|---:|
| 0 / USDT / USDT | 106 | 2025-06-20 | 2026-11-27 | -0.7397095% | -1.2597095% | -1.3436632% |
| 2 / USDT / USDT | 52 | 2026-03-17 | 2026-11-27 | +0.1760428% | -0.3439572% | -0.3355199% |

The two sleeves share 52 dates (2026-03-17 through 2026-11-27). Equal-sleeve common-date means:

- No-funding net: **-0.7875815% per five-session block**.
- Observed-funding sensitivity: **-0.8012905% per block**.

These means reproduce the published primary values to rounding precision. In particular, the previously reported typeLabel 2 discrepancy (an independent estimate of approximately -0.39296% versus published -0.34396%) is no longer present when the exact frozen signal-date grid, full path-readiness rule, within-sleeve ranking and deterministic symbol tie-break are rebuilt from raw data. The independent typeLabel 2 mean is -0.3439572%, matching the published -0.3440%.

The 13 bp per traded-notional side cost is applied to full 2x-gross entry and exit turnover (52 bp of sleeve NAV per block). Funding is a realized event-time sensitivity only; its history is left-censored and fixed entry notional is an approximation. It is not certified fully net P&L.

## Independent accounting check

A second standard-library pass recalculated price returns, funding cash flows and 52 bp round-trip costs conditional on the reconstructed holdings:

- Selected symbols: 888
- Reverified selected candle/funding member hashes: 1,776
- Portfolio blocks recalculated: 158
- Maximum absolute discrepancy against the reconstructed daily holdings output: 4.17e-17

The published block-bootstrap intervals remain those in the primary RESULTS.md. The new runner independently reproduces point estimates and full daily holdings; its own circular-block bootstrap implementation should be retained as a separate audit output rather than silently substituted for the primary interval.

## Conclusion

The frozen portfolio disposition remains **TEST_COMPLETED_INCONCLUSIVE**. The combined net mean is negative and the published 95% block interval crosses zero. Both sleeves have negative mean net spread at the frozen 13 bp/side cost. The strategy is not advanced and no validated/promotable trading alpha is established.

## Outstanding repository acceptance

- The independent raw-to-signal-to-portfolio runner is committed at `research/experiments/20261214-idiosyncratic-volatility-ls-validation/independent_signal_reproduction.py`.
- The complete daily holdings JSON is generated locally by the runner; it is not committed as a large derived artifact in this session.
- The exact `research/validate_research_state.py` was inspected but **not executed in a real checkout**. The available runtime could not clone GitHub (DNS resolution failed); the GitHub connector can fetch individual files but does not provide a complete local checkout.
- Registry, boards, scorecard and README have not yet been updated to reflect this audit. Therefore issue #126 remains open and issue #127 remains the canonical open successor.
- The separate new-hypothesis test required by issue #127 has not been executed. The next agent must complete that test, update all canonical state, run the validator in a real checkout, and close #126 only after all postconditions pass.

No new market-data requests, workflows/dispatches/edits, future capture, trading, capital deployment, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes occurred. Source acceptance and historical-universe acceptance remain **NOT_ESTABLISHED**.
