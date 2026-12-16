# Pre-outcome execution plan — idiosyncratic-volatility long/short portfolio

**Experiment:** 20261214-idiosyncratic-volatility-premium  
**Parent:** issue #126  
**Frozen before portfolio outcome inspection:** 2026-12-16  
**Input:** MEXC run 48133793141 / artifact 16212166674 / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`  
**Status:** DESIGN_FROZEN; no portfolio outcome results inspected at freeze.

## Execution and evidence standard

Follow the user-authorized practical offline standard: use the exact pinned archive, verify its hash and ZIP CRC, reconstruct the cohort and data path, and execute focused offline code. A genuine local Git clone and the repository-wide validator are not prerequisites. Any locally authored/reconstructed implementation must be identified as such, with exact source refs/blob SHAs for the frozen signal definition and raw inputs. Connector snapshots are not execution evidence. No new MEXC request, future capture, live trading, capital, credential, proxy/VPN, protected-panel access or schedule change.

## Cohort and predictor

- Rebuild the eligible universe from raw `contract_detail.json`: `futureType == 1`, `positionOpenType in {2,3}`, `state == 0`, `apiAllowed is not false`, and non-empty symbol. Expected 1,167 of 1,180.
- Retain all categories, quote coins and settlement coins. Keep zero-candle symbols and six quarantined OHLCV rows explicit; never repair or interpolate them.
- Use only rows whose member hashes reconcile to `coverage.csv`. A daily return is valid only when the prior observed candle is exactly 86,400 seconds earlier.
- At each close, calculate leave-one-out peer return within raw `typeLabel × quoteCoin`; require at least nine other valid peers. Residual return is own close-to-close log return minus peer return.
- Signal is sample standard deviation (ddof=1) of exactly 60 consecutive residual returns, using the frozen 60-session signal. Lower idiosyncratic volatility ranks long; higher ranks short. Do not tune the signal.

## Portfolio formation and execution

- Form each sleeve by raw `typeLabel × quoteCoin × settleCoin`; a sleeve/date is eligible with at least 20 signal-ready names.
- Long the lowest-idiosyncratic-volatility quintile and short the highest quintile; use `k = floor(0.20 × N)` names on each side, minimum one. Stable lexical symbol ordering breaks ties. Equal dollar weight within each leg; each leg is 1.0x NAV, gross exposure 2.0x, net exposure zero.
- Signal is observed at close t; enter at the open of t+1 and exit at the open of t+6 (five daily holding sessions). Any missing/non-consecutive daily bar in the holding path invalidates that symbol/trade; no interpolation or replacement using future path knowledge. Invalid selected trades contribute zero return and zero trading cost; their planned capital remains in cash.
- Rebalance on a single global five-calendar-session cadence anchored at 2025-01-01. Use only signal dates in 2025-01-01 through 2026-12-03 with full forward path available. The final archive date is 2026-12-08.
- Compute each settlement-compatible sleeve independently. Do not convert or combine unlike settlement assets into a common NAV.

## Costs, funding and benchmarks

- Apply 13 bp per traded notional on each side (8 bp fee + 5 bp slippage), on full entry and exit notional. With 1x long and 1x short, a fully traded round trip costs 52 bp of sleeve NAV per five-session block. Also report gross returns and 0/5/8/13/20 bp per-side sensitivity.
- Funding is realized cash flow only: include events with settlement timestamps strictly inside (entry, exit). Positive funding means long pays and short receives. Apply `-direction × funding_rate` to the position's notional as a percentage-return sensitivity only where quote and settlement denomination are identical; otherwise mark funding conversion unsupported and show no-funding results separately. Never use funding as a predictor.
- Long-only benchmark: equal-weight all signal-ready sleeve names, same open-to-open interval, invalid paths held as cash, same round-trip cost.
- Zero-net equal-weight benchmark: deterministic SHA-256 parity split of symbol names into long and short sides, equal dollar exposure per side, 1x/1x, same execution, invalid-path and cost rules. The split is outcome-independent and frozen by symbol hash.
- Report every sleeve separately. An equal-weight average of sleeve percentage returns is descriptive only, not a common-currency investable NAV.

## Inference and disposition

- Primary statistic: date-first equal-weight mean of sleeve net long-minus-short returns at 13 bp/side, with each eligible sleeve equally weighted on each rebalance date. Also report per-sleeve results.
- Use non-overlapping five-session rebalance blocks as independent units. Use a circular moving-block bootstrap of seven rebalance observations, 5,000 replications, fixed seed 20261216. Report the 95% percentile interval, independent block count and the empirical date-level SD. MDE is reported from the observed SD, not used as a post-outcome admission gate.
- Report long and short leg attribution, gross spread, costs, funding sensitivity, turnover, concentration, beta/exposure, Sharpe, Sortino, max drawdown, win rate and profit factor where estimable.
- Advance only if the 13 bp/side net composite is positive, its 95% block interval is above zero, positive performance is not concentrated in one sleeve/name, and the long-only/market-neutral benchmarks do not explain the result. Otherwise classify as REJECT or INCONCLUSIVE. This is exploratory absent an untouched future period and historical point-in-time universe.
- No parameter search, alternate lookbacks, category/quote filters, post-outcome changes, or alpha promotion.

## Reproduction

The primary calculation will be reproduced through a separately implemented path with independently coded rank/tie handling and return aggregation. Both paths must consume the exact same hash-verified raw archive. Record all hashes, row counts, excluded/invalid reasons and output hashes. Do not call this independent reproduction if it merely reruns the same function or imports the primary calculation.

## Handoff

Persist the frozen design before calculating portfolio returns. Then commit or otherwise preserve primary and independent code, machine-readable results, a readable report and focused regression tests. Keep source and historical-universe acceptance NOT_ESTABLISHED.