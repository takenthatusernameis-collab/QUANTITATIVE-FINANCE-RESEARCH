# MEXC institutional long/short comparison — results

**Task:** MEXC-INSTITUTIONAL-LS-2026-12-08  
**Decision:** INCONCLUSIVE for 6–1 momentum; INCONCLUSIVE for cohort-proxy BAB; INCONCLUSIVE for the comparison. Neither candidate advances.  
**Data mode:** offline historical replay; no new MEXC requests.

## Executive finding

Neither fixed long/short specification produced positive validation-period net returns. Both were negative before transaction costs, remained negative across every slippage scenario, and underperformed the 1x equal-weight rebalanced cohort benchmark on cumulative net return and weekly Sharpe. The 20-observation validation segment is too short to establish that the underlying effects are absent, so the scientific decision is inconclusive rather than a universal rejection. The tested specifications are not admitted as strategies.

## Input integrity and scope

- Recovery artifact 16097339015; SHA-256: 901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6.
- ZIP integrity test passed; 2,376 unique members; root manifests manifest.json and catalogue_snapshot_manifest.json were inspected.
- Coverage manifest SHA-256: e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f.
- Reconstructed deterministic cohort: 256 USDT perpetual symbols; sorted-symbol-set SHA-256: 79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0.
- All 512 per-symbol compressed source files (256 candle + 256 funding) matched their coverage-record SHA-256 values. The panel contains 347,594 candle rows and 679,301 funding rows. All 256 symbols have the common 731-bar UTC calendar, positive finite OHLC inputs, and complete funding timestamp/count reconciliation under the frozen selection rules.
- The source manifest retrieved from main records expected compact-panel SHA-256 values: candles 82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24; funding f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed. **Deviation:** the compact-panel byte hashes themselves were not recomputed in this runtime. The calculation instead used the original recovery archive after verifying the archive hash and every raw per-symbol member hash. The source manifest's exact 256-symbol list was checked against the deterministic cohort; the compact-panel expected hashes are preserved as references, not represented as independently rehashed.
- This is a current-catalogue survivor cohort, not a historically representative MEXC universe. Historical listing/delisting acceptance and complete historical-universe acceptance remain NOT_ESTABLISHED.
- Funding is attributed only to settlement events within open positions. Settlement time is not treated as publication time. Daily-open notional is an explicit proxy, not an intraday settlement mark.

## Frozen design

- Shared calendar: 2024-12-07 through 2026-12-07, 731 daily bars.
- Development: first 438 bars; 41 non-overlapping weekly signal/holding observations.
- Exploratory chronological validation: next 146 bars; 20 observations. The boundary-crossing week was omitted. The final 147 bars were not read by the strategy outcome engine; a regression test replaces them with NaNs and confirms unchanged outcomes.
- 6–1 momentum: log(C[t-21]/C[t-147]), top/bottom 51, equal dollar 1x per leg.
- BAB: 126-day close-to-close log-return OLS against the leave-one-out equal-weight simple-return proxy of the other 255 assets; bottom/top 51 beta quintiles; each leg scaled to unit proxy beta before a common proportional 2x gross cap.
- Signal at close t, enter at open t+1, exit/rebalance at open t+8.
- Fee assumption: 8 bps per traded notional side; slippage: 0, 2.5, 5 and 10 bps per side. These are research assumptions, not verified current MEXC fee/spread schedules. Entry, rebalance and terminal-close turnover are charged.
- Funding sign: cashflow = - signed_position_notional × funding_rate; positive rates debit longs and credit shorts. Daily-open notional proxy is used for settlement events.
- Uncertainty: Newey–West/HAC lag 2 and circular moving-block bootstrap, block length 2, 5,000 replicates, seed 20261208. Holm adjustment applied to the two primary validation comparisons.

## Validation results at 5 bps slippage

All cumulative figures below are additive fractions of initial NAV, not compounded CAGR. Annualized mean is arithmetic weekly mean × 365/7.

| Portfolio | Net cumulative | Annualized mean | Annualized vol | Weekly Sharpe | Max drawdown | Weekly win rate |
|---|---:|---:|---:|---:|---:|---:|
| 6–1 momentum long/short | -12.31% | -32.09% | 25.25% | -1.27 | -17.55% | 55% |
| BAB, beta-scaled / 2x gross-capped | -12.86% | -33.53% | 22.69% | -1.48 | -17.96% | 40% |
| Momentum long-only winners | -11.39% | -29.70% | 47.13% | -0.63 | -29.66% | 55% |
| Momentum short-only losers | -0.92% | -2.39% | 57.80% | -0.04 | -36.87% | 45% |
| Equal-weight 1x cohort, weekly rebalanced | -6.78% | -17.67% | 53.28% | -0.33 | -34.34% | 55% |
| Passive equal-weight cohort HODL, price-only | -17.77% | -46.32% | 52.40% | -0.88 | -37.47% | 55% |

### Cost sensitivity

| Slippage per side | Momentum cumulative net | BAB cumulative net |
|---:|---:|---:|
| 0 bps | -11.27% | -12.21% |
| 2.5 bps | -11.79% | -12.53% |
| 5 bps | -12.31% | -12.86% |
| 10 bps | -13.35% | -13.52% |

Both primary portfolios are negative even at zero slippage, so transaction-cost assumptions do not explain away the failure to show positive validation performance.

### Leg attribution at 5 bps

**6–1 momentum:** long-winner price contribution -11.43%; short-loser price contribution +6.47%; long funding +1.37%; short funding -6.01%; total price P&L -4.96%; net funding -4.64%; fees 1.67%; slippage 1.04%; net -12.31%. The long leg loses materially and the short leg's price gain is mostly offset by negative funding. Mean portfolio cohort-proxy beta is -0.241, so this is not market-beta neutral.

**BAB:** low-beta long price contribution -21.35%; high-beta short price contribution +5.01%; low-beta long funding +6.50%; high-beta short funding -1.31%; total price P&L -16.34%; net funding +5.19%; fees 1.05%; slippage 0.66%; net -12.86%. Mean low/high leg betas are 0.632/1.343. Theoretical uncapped gross averages 2.33x and is proportionally scaled to 2.0x. Mean dollar net exposure is +0.720x NAV; the portfolio is beta-neutral to the specified cohort proxy, not dollar-neutral.

### Statistical uncertainty

- Momentum HAC two-sided p = 0.385; weekly-mean 95% HAC CI [-2.00%, +0.77%]; 2-week circular block-bootstrap CI [-2.18%, +0.74%].
- BAB HAC two-sided p = 0.398; weekly-mean 95% HAC CI [-2.14%, +0.85%]; 2-week circular block-bootstrap CI [-2.07%, +0.67%].
- Holm-adjusted primary p-values: 0.771 for both.

The validation sample has only 20 weekly observations. The confidence intervals include zero and economically meaningful negative values. No positive validation edge is established, but low power prevents a strong claim that the effects are universally absent.

## Tests and reproducibility

Nine deterministic tests passed, including: exact 256-symbol cohort digest and all 512 raw member hashes; 126/21 momentum timing; deterministic ties; future-information invariance; leave-one-out beta; non-positive beta fail-closed behavior; beta neutrality and 2x gross cap; signed funding direction; next-open execution; turnover/terminal close costs; final-147-bar non-use; deterministic block-bootstrap output. Two independent full regenerations produced byte-identical RESULTS.json and VALIDATION.csv outputs: SHA-256 df5015f1fd56281f46ffe679d5f5d81e86564fb20fdd5a23dd09f450d49432ed and 5b9048d42e0608dc4d1d8297639547c3a12a960e3d10175a16da82db2e7564c8.

## Decision and next step

- **6–1 momentum:** INCONCLUSIVE — NOT ADVANCED. Negative in both development and validation; short leg near flat after funding; long leg materially negative.
- **BAB:** INCONCLUSIVE — NOT ADVANCED. Development was positive (+10.88%) but exploratory validation reversed to -12.86%; no evidence of stability.
- **Comparison:** INCONCLUSIVE. Neither beat the equal-weight rebalanced cohort baseline on validation net return or weekly Sharpe.

Do not retune either recipe on this validation segment. The next agent should evaluate one materially different mechanism: a MEXC-only replication of the published cross-sectional salience factor, with its published 30-day window and fixed behavioral parameters, while explicitly treating it as a replication rather than a novel anomaly. See the next-agent task file.

## Limitations

No historical delisting/eligibility history, funding publication availability, order-book depth, spread, impact, borrow availability, actual fills, margin/liquidation path or exact current fee schedule is established. Daily bars cannot validate intraday execution. The cohort has survivorship limitations. The validation segment has already been exposed by prior research and is exploratory, not pristine OOS. This is historical research only; no paper positions, live trading or capital deployment were performed.
