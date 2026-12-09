# MEXC daily MAX cross-sectional long/short replication

**Disposition: INCONCLUSIVE — no promotion.**  
**Completed:** 2026-12-09  
**Task:** `MEXC-DAILY-MAX-LS-2026-12-08`  
**Implementation start recorded before outcome calculation:** 2026-12-09T00:36:00Z

## Source and cohort verification

- Pinned recovery artifact: run [47902763003](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/47902763003), artifact `16097339015`.
- Recovery ZIP SHA-256: `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`; 2,376 ZIP members; ZIP integrity passed.
- The 256-symbol cohort was reconstructed from the pinned coverage using the committed performance-independent eligibility rules. Sorted cohort digest: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`.
- All 256 candle and funding raw members matched their coverage SHA-256 values.
- Rebuilt compact candle panel: 347,594 rows, 4,944,738 bytes, SHA-256 `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24` — exact expected match.
- Rebuilt compact funding panel: 679,301 rows, 5,014,495 bytes, SHA-256 `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed` — exact expected match.
- No new MEXC or other-venue requests were made.

The fixed cohort is a 256-contract **current-catalogue survivor cohort**, not a complete historical MEXC universe. Source and historical-universe acceptance remain `NOT_ESTABLISHED`.

## Frozen implementation

- Signal: maximum of the prior 30 completed close-to-close simple returns, including signal day (t).
- All 256 symbols ranked; long highest 51, short lowest 51; deterministic ascending-symbol tie-break.
- Equal-dollar 1.0x long + 1.0x short; 2.0x gross, initially dollar-neutral.
- Weekly signal at close (t), entry at open (t+1), exit/rebalance at open (t+8).
- 58 development weekly intervals; 20 exploratory validation intervals.
- Validation signal dates run 2026-02-18 through 2026-07-01; last exit was 2026-07-09.
- The outcome engine was physically truncated at index 583 (2026-07-13). The final 147 bars beginning 2026-07-14 were not read for signal or outcome calculations.
- Realized funding only, strictly (entry < settleTime < exit), with positive rates debiting longs and crediting shorts. Funding notional used the event-day daily-open / entry-open price ratio. `settleTime` is an event timestamp, not publication-availability evidence.
- Costs: 8 bp per traded notional side; 0/2.5/5/10 bp slippage sensitivities. Full 4.0x round-trip turnover per weekly interval includes opening, closing and rebalance turnover.
- Returns are additive on fixed initial NAV, not compounded account equity. Margin, liquidation, historical fills, spread, depth, market impact and short-side execution are not observed.

## Results at 5 bp slippage per side

| Metric | Development | Validation |
|---|---:|---:|
| Weekly observations | 58 | 20 |
| Gross total | -0.298190 | +0.110407 |
| Net total | **-0.599790** | **+0.006407** |
| Annualized arithmetic return | -53.92% | +1.67% |
| Annualized volatility | 32.34% | 23.58% |
| Sharpe | -1.667 | +0.071 |
| Additive maximum drawdown | -60.93% | -9.58% |
| Weekly win rate | 36.21% | 45.00% |

### Validation cost sensitivity

| Slippage per side | Net total |
|---:|---:|
| 0 bp | +0.046407 |
| 2.5 bp | +0.026407 |
| 5 bp | +0.006407 |
| 10 bp | -0.033593 |

At 5 bp, validation attribution was:
- Price P&L: +0.042682
- Realized funding: +0.067725
- Fees: -0.064000
- Slippage: -0.040000
- Net: +0.006407

The high-MAX long leg lost **-0.169272** net; the low-MAX short leg gained **+0.175679** net. The small combined gain is almost entirely the short leg offsetting the losing long leg. This is not a robust two-sided result.

Validation's 1x equal-weight weekly-rebalanced cohort benchmark was -0.122403 additive NAV units; passive equal-weight cohort HODL was -0.179320. These are useful controls but are not beta-matched.

The long/short portfolio's weekly-return beta to the equal-weight weekly benchmark was approximately 0.277 (correlation 0.505). Mean gross/net exposure was 2.0x / 0.0x; 102 positions, maximum single-name weight 1/51 = 1.96% per leg.

## Uncertainty and decision

For the 20 validation weekly returns at the 5 bp base case:
- Newey–West/HAC lag 2 mean t-statistic: 0.0485; two-sided p-value: 0.9618.
- Circular moving-block bootstrap: 5,000 replications, block length 2, seed `20261209`.
- 95% bootstrap interval for mean weekly net return: **[-0.011823, +0.014642]**.

The validation result is economically close to zero and statistically uninformative. The development result is negative and validation is not directionally consistent with it. The predicted high-MAX long leg is net-negative in both periods. The validation window is only about 20 weekly observations and was already designated exploratory because the underlying data have prior research exposure.

**Decision: INCONCLUSIVE.** Do not promote, tune, reverse the sign, change the window, change the cohort, or reuse the validation segment to rescue this hypothesis. The final 147-bar segment remains excluded. A new MAX variant would be a new hypothesis and is not authorized by this task.

## Reproducibility and implementation

- The source artifact, cohort digest and both compact panel hashes were independently verified.
- Seven core invariant groups were executed locally: 30-return lookback, deterministic ties, fixed-cohort fail-closed behavior, entry/exit timing, signed long/short P&L, strict funding boundaries/sign, and turnover/cost arithmetic.
- Reusable core functions and deterministic unit tests were committed as `research/mexc_daily_max_ls.py` and `research/test_mexc_daily_max_ls.py`. The seven core invariant groups passed in the local verification run. No repository Actions workflow or new automation was created.
- The full numerical run was executed offline from the pinned artifact's raw data and reproduced the expected compact panel hashes. No holdout bars were accessed.

## Limitations

This is a fixed 256-contract survivor-cohort replication, not evidence for the complete historical MEXC universe. Funding publication availability is unknown. The fee is an assumption and slippage scenarios are not measured fills. The additive NAV accounting is not a margin/liquidation simulation. The 20-observation validation segment has low power and is exploratory, not pristine independent OOS.

No forward paper simulation, live trading, capital deployment, future-data capture, scheduler change or external automation change occurred.
