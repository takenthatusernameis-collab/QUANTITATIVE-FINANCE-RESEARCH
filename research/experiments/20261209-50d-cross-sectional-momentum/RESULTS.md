# MEXC 50-day cross-sectional momentum long/short replication

**Decision: REJECTED for this frozen 256-contract MEXC current-catalogue survivor cohort.** This is a bounded venue replication of an established momentum mechanism, not a novelty claim or a result about the complete historical MEXC universe.

## Source gate

Pinned Actions artifact `16097339015` from run `47902763003` was downloaded and rechecked before outcome calculation.

- ZIP SHA-256: `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`
- Coverage SHA-256: `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f`
- Raw contract detail SHA-256: `53ad457038f46ef703fd1dbcb0f327ac342645cd59233d839ae688c29b257f51`
- Catalogue snapshot SHA-256: `8b6aee4664dcf624119e179942233de3975dad40b55e62af5b0784a22c17ac50`
- Exact sorted 256-symbol digest: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`
- 1,184 raw contract records; 256 exact selected perpetual identities; 347,594 candle rows; 679,301 funding rows; all 512 selected raw candle/funding member hashes verified.
- Each selected contract has 731 common daily bars from 2024-12-07 through 2026-12-07 UTC. OHLC, volume/amount, timestamps, duplicates, gaps, funding symbol/time/rate, row counts and page-count metadata passed.
- Funding history begins commonly on 2025-06-16 16:00 UTC. Publication availability is not provided.

The pinned source gate passes for this observed cohort. Independent catalogue exhaustiveness, historical listing/delisting completeness and funding publication availability remain unestablished. Both `source_acceptance` and `historical_universe_acceptance` remain `NOT_ESTABLISHED`.

## Frozen specification

At completed close `t`, rank all 256 contracts by `close[t] / close[t-50] - 1`. Long the 64 highest performers and short the 64 lowest, equal weights `+1/64` and `-1/64`, 2.0x gross and zero initial dollar net. Signal at close `t`, enter at open `t+1`, exit at open `t+2`; daily non-overlapping holdings. Ties break by ascending symbol.

| Segment | Signals | Observations | Funding |
|---|---:|---:|---|
| Development | 50–435 | 386 | Price/cost only; early missing funding excluded, not zero |
| Fully funded development | 191–435 | 245 | Settled funding included |
| Exploratory validation | 438–581 | 144 | Settled funding included; prior exposure, not pristine OOS |
| Final segment | 584–730 | 147 bars | Not used for outcomes |

Funding is a realized cash flow only for settlement events strictly inside the open-position interval; positive rates debit longs and credit shorts. Daily-open notional is a proxy, not a publication-time claim. Fees are assumed at 8 bp per traded notional side; slippage sensitivities are 0, 2.5, 5 and 10 bp per side. Initial entry, daily rebalance and terminal-close turnover are charged. Returns are additive on fixed initial NAV, not compounded account returns.

Controls: long-only top-64 winners; short-only bottom-64 losers; 1x equal-weight daily-rebalanced cohort; passive equal-weight price-only HODL. The 1x benchmark is not beta-matched.

## Results at 8 bp fee + 5 bp slippage per traded side

| Metric | Validation |
|---|---:|
| Additive net return | **-35.70% initial NAV** |
| Mean daily net | -0.2479% |
| Annualized arithmetic mean | -90.50% |
| Annualized volatility | 24.34% |
| Daily Sharpe | -3.718 |
| Additive max drawdown | -41.14% |
| Win rate | 41.0% |
| HAC/Newey–West lag-7 t | -2.336 (p=0.0195) |
| Circular block-bootstrap 95% CI for daily mean | [-0.4576%, -0.0379%] |
| Mean gross / net exposure | 2.0x / 0.0x |
| Mean daily turnover including terminal close | 0.545x |
| Maximum single-name weight | 1.5625% |

Annualized arithmetic mean is a linear scaling of the daily mean, not a compounded annual return. Validation uncertainty is descriptive because this period was previously exposed.

### Main portfolio cost sensitivity

| Slippage / side | Development price/cost only | Fully funded development | Validation |
|---:|---:|---:|---:|
| 0 bp | -41.84% | -17.48% | -31.78% |
| 2.5 bp | -46.53% | -20.55% | -33.74% |
| 5 bp | -51.21% | -23.61% | -35.70% |
| 10 bp | -60.59% | -29.75% | -39.63% |

### Validation controls at 5 bp slippage

| Portfolio | Additive net return |
|---|---:|
| Long winners / short losers | **-35.70%** |
| Long-only winners | -32.62% |
| Short-only losers | -3.08% |
| 1x daily-rebalanced cohort | -5.47% |
| Passive equal-weight price-only HODL | -17.42% |

The strategy underperformed the 1x cohort by approximately 30.23 percentage points.

### Leg attribution at 5 bp

| Component | Long | Short | Combined |
|---|---:|---:|---:|
| Price P&L | -35.37% | +4.42% | -30.96% |
| Realized funding | +7.57% | -2.12% | +5.46% |
| Fees | -2.97% | -3.31% | -6.28% |
| Slippage | -1.85% | -2.07% | -3.92% |
| **Net** | **-32.62%** | **-3.08%** | **-35.70%** |

Both legs are net-negative in validation. The long-winner leg accounts for most of the loss; the short-loser leg also loses after funding and costs.

## Decision and limitations

Reject this frozen replication for this cohort. Validation is negative at every slippage scenario, including zero slippage after the fixed fee assumption; fully funded development is also negative; both legs lose net; and the portfolio materially underperforms the 1x cohort benchmark. Do not tune the horizon, sort width, holding period, universe, weighting, cost assumptions or sample split to rescue it. This is not a universal rejection of crypto momentum.

The 256 symbols are a current-catalogue survivor cohort, not a historically accepted MEXC universe. Funding settlement timestamps are not publication timestamps. Fees/slippage are assumptions; daily OHLC does not establish historical fills, depth, impact, margin or liquidation behavior.

Full machine-readable metrics and cost scenarios: `RESULTS_FULL.json.gz`. Compact metrics: `RESULTS.json`. Main-strategy daily validation series with exact signal/entry/exit dates and leg-level attribution: `VALIDATION_DAILY.csv.gz`.

Seven deterministic tests passed. Two full replays were byte-identical for result JSON, daily CSV and source manifest. No new MEXC requests, final-segment outcomes, paper trading, live orders, capital deployment, future-data capture, workflow or scheduler changes occurred.
