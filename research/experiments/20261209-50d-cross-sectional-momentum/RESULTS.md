# MEXC 50-day cross-sectional momentum long/short replication

**Decision: REJECTED for this frozen 256-contract MEXC current-catalogue survivor cohort.** This corrected publication applies the frozen full close/re-open turnover rule. It is not a result about the complete historical MEXC universe or a universal rejection of crypto momentum.

## Source verification

Only pinned Actions artifact 16097339015 from run 47902763003 was used. The offline source gate was rerun and passed:

| Item | SHA-256 / count |
|---|---|
| Recovery ZIP | 901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6 |
| Coverage | e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f |
| Raw contract detail | 53ad457038f46ef703fd1dbcb0f327ac342645cd59233d839ae688c29b257f51 |
| Catalogue snapshot | 8b6aee4664dcf624119e179942233de3975dad40b55e62af5b0784a22c17ac50 |
| Sorted 256-symbol cohort | 79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0 |

The gate verified 1,184 raw contract records, 256 unique selected USDT perpetual identities, 347,594 candle rows, 679,301 funding rows and all 512 selected candle/funding member hashes. The shared calendar has 731 daily bars from 2024-12-07 through 2026-12-07 UTC. Funding settlement history begins 2025-06-16T16:00:00Z; funding publication availability is not provided. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.

## Frozen rule and chronology

At completed close t, rank all 256 contracts by close[t] / close[t-50] - 1. Long the 64 strongest and short the 64 weakest, equal weights +1/64 and -1/64, 2.0x gross and 0.0x initial dollar net. Signal at close t, enter at open t+1, exit at open t+2; ties break by ascending symbol.

| Segment | Signal indices | Observations | Funding |
|---|---:|---:|---|
| Development | 50–435 | 386 | Price/cost only; incomplete earlier funding excluded, not treated as zero |
| Fully funded development | 191–435 | 245 | Settled funding included |
| Exploratory validation | 438–581 | 144 | Settled funding included; previously exposed, not pristine OOS |
| Excluded final segment | 584–730 | 147 bars | No outcomes used |

**Correct turnover:** charge a full close plus a full open on every one-day interval. Each 1.0x long or short leg therefore incurs 2.0x turnover; the combined 2.0x-gross long/short portfolio incurs 4.0x. A 1.0x long-only, short-only or equal-weight cohort book incurs 2.0x. There is no separate terminal-close charge. Passive HODL has zero turnover.

Funding is included only for settlement events strictly inside the open-position interval (entry < settlement < exit). Millisecond settlement timestamps are converted before comparison to UTC nanosecond timestamps. Positive rates debit longs and credit shorts. Daily-open notional is a proxy, not a publication-availability claim.

Costs are assumptions: 8 bp fee and 0/2.5/5/10 bp slippage per traded notional side. Returns are additive on fixed initial NAV, not compounded. Daily OHLC does not establish historical fills, spread, depth, impact, borrow, margin or liquidation paths.

## Corrected validation: 8 bp fee + 5 bp slippage per side

| Metric | Result |
|---|---:|
| Additive net return | **-1.0038059514 initial-NAV units** |
| Mean daily net | -0.0069708747 |
| Annualized arithmetic mean | -2.5443692519 |
| Annualized volatility | 0.2442788643 |
| Daily Sharpe | -10.4158387 |
| Additive maximum drawdown | -1.0351959370 |
| Win rate | 27.78% |
| HAC/Newey–West lag-7 t | -6.5448089 |
| HAC p-value | 5.96e-11 |
| Circular block-bootstrap 95% CI for daily mean | [-0.00907953, -0.00485981] |
| Mean gross / net exposure | 2.0x / 0.0x |
| Mean turnover | 4.0x |
| Maximum single-name weight | 1.5625% |

Annualized arithmetic mean is a linear scaling, not a compounded return. Losses greater than initial NAV are possible in this additive accounting because margin and liquidation are not modelled; these are not executable account returns.

### Validation cost sensitivity

| Slippage per side | Additive net |
|---:|---:|
| 0 bp | -0.7158059514 |
| 2.5 bp | -0.8598059514 |
| 5 bp | -1.0038059514 |
| 10 bp | -1.2918059514 |

Fully funded development LS at 5 bp slippage: -1.3507189200. Development price/cost-only LS at 5 bp: -2.2756981371.

### Validation controls at 5 bp

| Portfolio | Additive net |
|---|---:|
| Long winners only | -0.6524212288 |
| Short losers only | -0.3513847226 |
| 1x equal-weight daily-rebalanced cohort | -0.4207035207 |
| Passive equal-weight price-only HODL | -0.1742188461 |

The 1x benchmark is not beta-matched. The LS portfolio underperformed it by 0.5831024308 initial-NAV units. Both legs are net-negative.

### Long/short attribution at 5 bp

| Component | Long | Short | Combined |
|---|---:|---:|---:|
| Price P&L | -0.3537449788 | +0.0441832618 | -0.3095617171 |
| Realized funding | +0.0757237500 | -0.0211679844 | +0.0545557656 |
| Fees | -0.2304000000 | -0.2304000000 | -0.4608000000 |
| Slippage | -0.1440000000 | -0.1440000000 | -0.2880000000 |
| **Net** | **-0.6524212288** | **-0.3513847226** | **-1.0038059514** |

## Row reconciliation and reproducibility

The superseded CSV was 18,176 bytes with SHA-256 777cdba1b8f5be59a165c2515a8c94210369562b189899d3517a89179f1e8a3a. All 144 signal/entry/exit dates and long/short price/funding fields matched the regenerated series after six-decimal normalization; no row discrepancy was found. The normalized seven-column comparison fingerprint is c06b34a1e973a9b7. Turnover, fees, slippage and net intentionally differ because the old implementation undercharged the frozen full round trip.

Two full local replays were byte-identical for RESULTS.json, RESULTS_FULL.json.gz and the full-precision local VALIDATION_DAILY.csv. The checked-in VALIDATION_DAILY.csv is a precision-normalized reconciliation export: it preserves all 144 legacy dates and underlying long/short price/funding inputs at six decimal places, then recomputes the frozen fees, slippage, net and 4.0x turnover. It therefore agrees with the full-precision local replay after six-decimal normalization but is not byte-identical to the 12-significant-digit local CSV; its actual published byte size and Git blob are recorded in SOURCE_MANIFEST.json. The compressed archive contains metrics across all frozen segments, five portfolios and four slippage cases. The checked-in CSV contains 144 long/short daily observations with dates and leg-level price, funding, fee and slippage attribution. Every validation exit is below index 584; a masking test proves indices 584–730 do not affect results.

## Conclusion and limits

Reject this frozen rule for the fixed 256-contract current-catalogue survivor cohort. Correct full close/re-open costs make the already negative validation substantially worse; fully funded development is negative, both legs lose net and the LS portfolio underperforms the 1x cohort control. Do not tune the horizon, sort width, weights, universe, funding treatment, costs or sample split to rescue it.

Validation is exploratory, not pristine OOS. Source and historical-universe acceptance remain NOT_ESTABLISHED. The cohort is survivor-biased, funding publication availability is unknown, and execution costs are assumed rather than measured. No new MEXC requests, final-segment outcomes, parameter searches, paper trading, live orders, capital deployment, future-data capture, workflow changes or external schedule changes occurred.

Artifacts: RESULTS.json, RESULTS_FULL.json.gz, VALIDATION_DAILY.csv and SOURCE_MANIFEST.json.
