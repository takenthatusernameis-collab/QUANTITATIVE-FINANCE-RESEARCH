# Task closure — MEXC daily cross-sectional reversal replication

**Task:** `MEXC-DAILY-CROSS-SECTIONAL-REVERSAL-2026-12-09`  
**Execution:** completed 8 December 2026  
**Disposition:** `REJECTED_FOR_THIS_FIXED_COHORT_REPLICATION`  
**Source acceptance:** `NOT_ESTABLISHED`  
**Historical-universe acceptance:** `NOT_ESTABLISHED`

## Work completed

- Verified the pinned recovery artifact ZIP, coverage, raw contract detail, catalogue snapshot and exact 256-symbol cohort digest.
- Reconciled all 256 selected candle/funding member hashes, 731 common daily bars per contract, funding row/page counts, strict settlement ordering and at least 365 days of settled funding.
- Implemented an offline replay, 14 deterministic tests, machine-readable results and 144 daily validation observations with leg-level price/funding/fee/slippage attribution.
- Repeated the full replay and confirmed byte-identical JSON and daily CSV outputs.
- No new MEXC requests, final-segment outcomes, paper trading, live orders or capital deployment.

## Conclusion

At 8 bp fee plus 5 bp slippage per traded side, validation additive return was -0.7204 initial-NAV units, daily Sharpe -0.342, additive maximum drawdown -0.7238 and win rate 38.2%. The 95% circular block-bootstrap interval for the mean daily return was [-0.006749, -0.003260]; HAC lag-7 t-statistic was -5.686. The result is exploratory because the validation period has prior repository exposure.

Both legs were net-negative. The long loser leg also lost on price; the short winner leg had positive price contribution, but funding and costs more than offset it. The strategy was negative after fees even at zero slippage, the fully funded development subset was negative, and it underperformed the 1x equal-weight daily-rebalanced cohort benchmark.

Reject this specified one-day reversal replication for the pinned 256-contract current-catalogue survivor cohort. Do not tune or reopen it. This is not a universal rejection of crypto reversal and does not establish full-universe source acceptance.

## Evidence

The offline implementation, 14-test suite, machine-readable result file, source manifest and daily validation CSV were generated and byte-reproducibility checked in the execution workspace. They have not yet been persisted as individual repository files; the reproducibility bundle is available from the execution attachment.

- [Full results](RESULTS.md)
- [Next task](../../tasks/MEXC-50D-CROSS-SECTIONAL-MOMENTUM-2026-12-09.md)
