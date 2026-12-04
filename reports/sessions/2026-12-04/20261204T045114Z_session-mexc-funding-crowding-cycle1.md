# Session report — MEXC funding-crowding candidate, Cycle 1

Recorded UTC: 2026-12-04T04:51:14Z
Hard deadline: 2026-12-06T04:51:14Z
Starting main: 39a12e6c9bb62ee5c37233adf88b1275004fe71d
Candidate: QFR-2026-12-04-MEXC-PERP-FUNDING-CROWDING-SHOCK-01
Cycle: 1 of 2; consumed
Disposition: IDEA — NOT ADMITTED; source acceptance NOT ESTABLISHED

## Reconciliation
README points to this task as the sole next-session assignment. Active queue had no executing task. Latest 30 Actions runs had no queued/in-progress run; latest was successful admission guard #47255053881. PR #15 remains open/draft; its inspected allowlist has no MEXC command.

## Evidence
Official contract-info docs specify futureType=1 perpetual and state=0 enabled, with quote/settlement coins and create/open timestamps. Funding-history docs require symbol/page_num/page_size (max 1,000) and return fundingRate, settleTime and collectCycle; example BTC_USDT has 1,619 records. OHLCV is capped at 2,000 candles/request; ticker provides current bid/ask, turnover and open interest only.

Latest located API fees are 0.06% maker / 0.08% taker effective 2026-06-01 08:00 UTC, excluding Innovation Zone pairs. Four executions for two-leg open/close imply 0.24% maker or 0.32% taker per leg notional before spread, impact and funding.

Literature already studies crypto-futures basis/momentum, broad perpetual predictor sets, and funding-rate dynamics/cross-venue integration. Generic funding-rate ranking is insufficiently novel; admission needs a sharper incremental MEXC-specific question.

Direct opens of the public API endpoints returned internal access errors before HTTP response. This is not an MEXC status code. No raw MEXC response, contract inventory, funding history or candle was obtained. No MEXC runner workflow or allowlisted PR #15 command exists in the inspected control surface.

## Cycle and boundaries
Cycle 1 consumed by official docs, fee/literature review and execution-route investigation. Cycle 2 reserved only for a materially different owner-authorized exact-SHA runner route. If unavailable by deadline, close INCONCLUSIVE/INFEASIBLE for execution/access. No source rejection, model, backtest, preregistration, performance inspection, ranking, PnL, live order or capital deployment. Daily empirical KPI not met; no admitted experiment is authorized.

Safest next action: determine whether a fixed, least-privilege, exact-SHA MEXC public-source workflow can be added to the PR #15 allowlist and invoked through an owner-authenticated command within this timebox. Do not bypass the bridge.
