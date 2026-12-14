# Pre-outcome freeze — idiosyncratic-volatility long/short portfolio validation

**Experiment:** 2026-12-14-idiosyncratic-volatility-ls-validation  
**Parent:** issue #126  
**Frozen before portfolio outcome calculation.**  
**Source:** MEXC run 48133793141 / artifact 16212166674 / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.

## Question and claim boundary

Does the previously advanced 60-session leave-one-out idiosyncratic-volatility signal yield positive net returns in a simple low-volatility-long/high-volatility-short portfolio after conservative fees, slippage and observable realized funding? This is a new investability test. The prior rank-IC result is not a return estimate and is not reused as a portfolio outcome.

## Frozen signal and portfolio

- Rebuild the exact predictor from the parent preregistration: daily log returns only across consecutive UTC 86,400-second bars; contemporaneous leave-one-out peer return within raw `typeLabel × quoteCoin`, requiring at least 9 peers; residual = own return minus peer return; signal = sample standard deviation of the latest 60 consecutive residual returns (ddof=1). Lower signal is long, higher signal short.
- Rank only within raw `typeLabel × quoteCoin × settleCoin` sleeves. A sleeve/date is eligible only with at least 20 names in each half (at least 40 names total). Long the lowest 50%, short the highest 50%; equal-dollar weights within each leg. No overlap between legs. Each sleeve is a separate NAV stream; never aggregate incompatible denominations.
- Catalogue readiness screen (outcome-blind): 697 names in `0|USDT|USDT`, 396 in `2|USDT|USDT`, 36 in `0|USDC|USDC`, 15 in `0|USD1|USD1`, and all other sleeves below 20 names. Thus only the two USDT/USDT sleeves can satisfy the 40-name minimum before history readiness; all other 74 contracts remain in membership/readiness accounting and are not combined or silently dropped.
- Form after close on each fifth eligible common UTC date, enter at next available open, hold five consecutive daily sessions, exit at the open after the fifth holding session. Use non-overlapping decision intervals. A symbol with a gap in its required signal/holding path is ineligible for that sleeve/date; do not bridge or interpolate. No symbol substitution after formation.
- Daily open-to-open price return is calculated from entry open to exit open. For short leg, negate the underlying return. Weights are fixed at formation; use arithmetic weighted leg returns and explicitly report if a symbol's path is incomplete.
- Gross portfolio return is 1.0x long leg plus 1.0x short leg (2.0x gross, zero net at formation). No leverage escalation.

## Costs, funding and benchmarks

- Fee = 8 bp per traded notional per side; slippage = 5 bp per traded notional per side. Apply 13 bp to full entry notional and full exit notional. With 2.0x gross, the initial round-trip cost is 52 bp of sleeve NAV per holding interval before any turnover change; calculate actual position changes at each rebalance and do not use half-turnover.
- Use funding files only after verifying every eligible symbol's funding-file hash, row count and manifest's all-pages-reconciled status. Include settled events strictly after entry and at/before exit. Positive funding rate means long pays and short receives. For each event use entry notional as a conservative fixed-notional approximation; disclose that intra-interval mark-to-market notional is unavailable at event timestamp. If funding units/contract mechanics cannot be justified for a sleeve, report no-funding and adverse 1x absolute-funding sensitivity; do not label it fully net.
- Funding cash flow per position = `-direction × funding_rate × entry_notional`, with direction +1 long and -1 short. Keep each settlement-compatible sleeve separate.
- Benchmarks frozen before outcome inspection: (1) same-sleeve equal-weight long-only all eligible names; (2) same-sleeve zero-net equal-weight long/short with random deterministic split by symbol hash, seed 20261214. Both use identical dates, holding periods and costs.
- Report per sleeve and combined eligible sleeve-weighted result: long, short, gross, fees, slippage, funding, net, turnover, concentration, beta to the same-sleeve equal-weight cohort, Sharpe, Sortino, max drawdown, win rate and profit factor. Combined weighting is equal across eligible sleeves, not pooled notional; no cross-currency NAV aggregation.

## Sample, uncertainty and frozen decision rule

- Use only archive observations through 2026-12-08; funding starts later than candles, so the common funding-audited portfolio window is 2025-01-01 through 2026-12-03. Target/holding windows must end by 2026-12-08.
- Before outcome calculation, record per-sleeve date counts, signal-ready names, complete holding-path names, funding coverage and effective number of non-overlapping five-session blocks. Minimum detectable effect is reported from the pre-outcome standard deviation of block-level net spread if available from a non-outcome pilot; otherwise state that the design is descriptive/underpowered and do not fabricate power.
- Use a circular moving-block bootstrap over non-overlapping five-session portfolio observations, 5,000 draws, seed 20261214, block length 2 portfolio observations (10 sessions). No symbol-IID inference.
- **Advance only** if the combined equal-sleeve mean net spread is positive, its 95% block interval is entirely above zero, both eligible sleeves have positive net spread, and no leg/symbol concentration or benchmark comparison indicates a pathological single-name result.
- **Reject** if the 95% interval is entirely below zero or combined mean net spread is non-positive and the upper interval is not positive.
- Otherwise **inconclusive**. If the frozen sleeve/date readiness or funding evidence cannot support the design, mark infeasible/inconclusive without weakening thresholds.
- Cost sensitivity: 0, 5, 10, 13 and 20 bp per side; primary remains 13 bp.

## Integrity, boundaries and required audit

- Verify archive SHA-256, ZIP CRC, exact 1,180 catalogue / 1,167 active cross-margin predicate, all 1,167 candle-member hashes, and all 1,167 funding-member hashes plus page reconciliation. Preserve two zero-candle symbols, six quarantined OHLCV rows, every category, denomination and reason-coded gap.
- Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. Current active survivors are not a point-in-time historical universe.
- Do not access protected separate 256-panel indices 584–730. No new MEXC requests, workflow dispatch/edit, future capture, trading/capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes.
- Required outputs: deterministic primary runner, materially independent reproduction, tests, machine-readable per-sleeve results, full report, registry/leaderboard/scorecard/README updates, offline state validator, closure of issue #126 and one bounded successor task.


## Explicit task deviation frozen before outcome inspection

The parent task's stated nominal start was 2025-01-01. The retained funding artifact is left-censored: the earliest funding event in the full 1,180-contract catalogue is 2025-06-17 and symbol-specific first-settlement dates vary substantially. To avoid representing earlier intervals as funding-audited, the pre-outcome portfolio sample was narrowed to signal dates beginning 2025-06-20. This is a documented deviation from the parent task, chosen before calculating portfolio outcomes. The no-funding price-only series was not separately extended to 2025-01-01; this experiment therefore makes no claim about that earlier period. The pre-outcome block-level MDE was not estimable without an outcome-blind pilot standard deviation and is explicitly not claimed.
