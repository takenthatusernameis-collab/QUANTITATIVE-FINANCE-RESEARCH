# Sortino-ranked long/short with realized MEXC funding carry

**Disposition: ADVANCE TO A FURTHER RESEARCH STAGE; DO NOT PROMOTE OR DEPLOY.**  
**Sample:** 2025-06-18 to 2026-12-07 UTC.  
**Frozen design:** PREREGISTRATION.md.  
**Machine-readable results:** RESULTS.json.  
**Independent reconstruction:** INDEPENDENT_REPRODUCTION.md.

## Finding

The hypothesis that a Sortino-ranked long/short spread can receive positive realized funding carry **passed this historical test**. The result held in the exploratory validation period and remained positive after the predeclared fee/slippage assumptions.

| Metric | Development | Exploratory validation |
|---|---:|---:|
| Calendar dates | 378 | 160 |
| Active portfolio dates | 375 | 160 |
| Net funding contribution (additive NAV) | **+12.98%** | **+4.78%** |
| Mean daily funding contribution | +3.43 bp | +2.99 bp |
| 95% 7-day block-bootstrap CI for mean funding | +1.93 to +4.75 bp/day | **+1.72 to +4.34 bp/day** |
| Active days with positive net funding | 79.5% | **78.1%** |
| Price-only net return, additive, 8 bp fee + 5 bp slippage/side | +58.64% | +4.73% |
| Price + funding net return, additive, same costs | +71.62% | **+9.51%** |
| Price-only net return, compounded | +71.01% | +2.31% |
| Price + funding net return, compounded | +94.64% | **+7.31%** |
| Price + funding compounded return at 8 bp fee + 10 bp slippage/side | +81.54% | **+4.30%** |

In validation, funding added **4.78 percentage points of additive NAV return** to the price-only strategy. The funding contribution's 95% block-bootstrap interval was entirely above zero. The result also survived the 10 bp/side slippage sensitivity, although the validation sample is only 160 calendar days.

### Which leg earned the carry?

- Development: long funding contributed +22.24% additive NAV; short funding detracted 9.26%; net +12.98%.
- Validation: long funding contributed +4.01%; short funding contributed +0.77%; net +4.78%.

Thus the validation result was not solely a long-leg effect: both legs contributed positive realized funding in that segment. This is a portfolio attribution result, not evidence that funding rates were predictable.

## Universe and data provenance

The pinned MEXC archive contained 1,180 catalogue perpetuals and **1,167 active cross-margin linear perpetuals**. The acquisition contained 620,033 candle rows and 1,812,557 funding rows; all 1,167 candle/funding member pairs were hash-verified and funding pagination/count reconciliation passed.

- The source preserved all categories and settlement currencies, including 72 non-USDT-settled instruments, two zero-candle symbols and six quarantined OHLCV rows.
- The primary portfolio used **1,095 USDT-settled contracts** to avoid mixing settlement currencies without a point-in-time conversion series. This is not a crypto-only or category filter: USDT-settled non-crypto instruments remained eligible.
- 930 symbols were signal-ready on at least one date. The daily signal-ready cross-section ranged from 335 to 929, with a median of 516.5.
- 538 dates had a signal-ready cross-section. 535 produced a complete portfolio outcome; three dates were flat because one had a long/short overlap and two lacked a selected next-day candle. No replacement assets were substituted.
- The active cross-margin source cohort is a current-catalogue snapshot. Historical listings/delistings and historical eligibility are not established; source acceptance remains NOT_ESTABLISHED.

## Frozen portfolio and accounting

- 60 completed consecutive daily close-to-close returns; zero target Sortino; downside RMS over all 60 returns; annualized by √365.
- Long the top 30% by ordinary-return Sortino; short the top 30% by inverted-return Sortino. No positive-Sortino gate.
- Equal notional: 1.0x NAV long and 1.0x NAV short (2.0x gross), daily rebalance.
- Funding was included only as a realized cash flow on positions already selected by price history. Positive funding debits longs and credits shorts; negative funding reverses the payment. MEXC documents this sign convention and the position-value × funding-rate formula in its official funding rules.
- Funding events were included only strictly inside each open holding interval. Event times exactly at entry or exit were excluded. The archive's settleTime is an event timestamp, not publication/availability time; it was never used as a signal.
- Funding amounts use the entry-notional proxy because intraday mark/fair-price history was not in the archive. This is an approximation to MEXC's actual position-value-at-settlement calculation.
- MEXC notes that settlement times vary by pair and batch processing can be delayed by up to 15 seconds. The backtest uses the recorded event timestamp and excludes exact entry/exit boundaries; actual execution around a settlement boundary needs a timing buffer. Official explanation: https://www.mexc.com/support/article/mexc-futures-funding-rate-305432020820705280
- Costs: 8 bp fee plus 0/2.5/5/10 bp slippage per traded notional side; turnover includes entry, daily rebalance, closing before data gaps and terminal close. These are assumptions, not historical fill or fee observations.

## Interpretation

The hypothesis is worth advancing: the Sortino-selected spread did not merely have positive price returns; its realized funding cash flows were positive in both development and validation, and improved the validation net result after the specified costs.

This does **not** establish a deployable edge. The data panel has prior repository exposure, the validation window is not pristine OOS, the universe has survivor bias, costs are proxies, funding notional is approximated, and historical spreads/depth/market impact/liquidation are absent. The positive result may also be sensitive to the current-active universe and the specific 30% portfolio width; no post-hoc alternative widths or subgroups were tested.

**Next evidence step:** independently validate on a genuinely new future period or a newly captured point-in-time universe with synchronized funding settlement mark values and realistic execution costs. Do not optimize the current sample or promote the strategy.
