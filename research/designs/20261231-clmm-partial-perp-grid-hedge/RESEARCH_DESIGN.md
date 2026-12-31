# Research design: concentrated liquidity with a partial perpetual hedge and short-grid overlay

**Document date:** 2026-12-31  
**Status:** DESIGN ONLY — NOT PREREGISTERED, NOT BACKTESTED, NOT VALIDATED, NOT A LIVE-TRADING AUTHORIZATION  
**Reference implementation:** Uniswap v3/v4-style concentrated liquidity; linear perpetual futures as the initial hedge instrument; MEXC Futures Grid documentation used as a concrete example of short-grid mechanics.  
**Repository boundary:** This repository's standing contract is MEXC-only for exchange-native market data. This document records external protocol mechanics and a proposed cross-venue research design; it does not ingest DEX market data, change the MEXC-only policy, or admit a DEX/perpetual strategy result into the experiment registry.

---

## 1. Executive conclusion

The proposed system should be researched as a **coupled portfolio**, not as two independently profitable bots:

1. A concentrated-liquidity (CLMM) position produces a price-dependent inventory of the two pool assets and earns fees only while the current price is inside its selected range.
2. A perpetual position changes portfolio delta, but introduces funding, trading costs, mark/index basis, margin, liquidation, venue, and collateral risks.
3. A short grid changes its own inventory as price moves. Its position path is not a fixed hedge ratio and can move in the wrong direction relative to the CLMM's changing inventory.

**Most important finding:** a conventional short grid is directionally misaligned with the natural delta-hedging requirement of a token0/token1 concentrated-liquidity position. For a common short-grid implementation, rising prices add shorts and falling prices close shorts. Inside the CLMM range, rising prices reduce token0 inventory (and therefore reduce the short needed); falling prices increase token0 inventory (and therefore increase the short needed). Without an external controller that constrains the actual filled perpetual position, the grid can overhedge a rally and underhedge a decline.

Therefore:

- The first baseline should be unhedged CLMM.
- The second should be a static partial short hedge.
- The third should be a deterministic, inventory-aware partial delta hedge.
- A short grid should initially be evaluated as a separate trading overlay, not presumed to be a hedge.
- Only then should a **grid plus delta governor** be compared. The governor must reconcile actual fills and pending orders against the desired hedge and be allowed to cancel, reduce, or rebuild the grid inventory.
- AI may help estimate regimes, forecast range exits, suggest range/hedge parameters, and prioritize research. It must not bypass deterministic position, margin, or loss controls.

The objective is not maximum fee APR or maximum gross grid profit. It is robust **net portfolio utility after fees, funding, execution costs, gas, rebalancing, and tail risk**, with capital and liquidation constraints.

## 2. Scope, assumptions, and exclusions

### 2.1 Strategic assumptions adopted

Because no chain, pool, asset pair, fee tier, perpetual venue, contract, leverage, account type, or capital allocation was specified, this design uses the following assumptions only as a research starting point:

- Use a Uniswap v3/v4-style CLMM as the mathematical reference. Confirm the selected pool's exact contract/version, fee logic, hooks, tick spacing, tokens, and chain before implementation.
- Denote token0 as the volatile/risky asset X and token1 as the quote asset Y. Define P as units of Y per X. This fixes price orientation for the equations; token order and decimal scaling must be verified from the actual pool.
- Use a linear, quote-margined perpetual on the same underlying asset as the initial hedge reference. A coin-margined contract or a contract with a different multiplier requires a separate P&L and sizing adapter.
- Treat MEXC's documented short-grid behavior as a concrete example, not as a universal property of every grid bot. Re-check the current venue implementation, margin mode, contract specification, order behavior, and settlement rules before using any other provider.
- Initially use one pool position and one perpetual contract to make attribution understandable. Multi-pool and multi-contract diversification is a later research stage.
- Keep the hedge ratio h as a frozen research parameter in [0,1] for the first tests. This is a design constraint for interpretable partial hedging, not a recommended live setting.
- Keep DEX collateral and centralized-exchange margin in separate risk silos. Do not assume LP principal can be transferred to rescue a stressed perpetual account quickly or reliably.
- Do not infer live profitability from academic results, protocol examples, or exchange AI parameter suggestions.

### 2.2 Repository-policy boundary

The current repository's README, autonomous backtesting policy, and data workflow skill constrain exchange-native research data to MEXC and prohibit unapproved data acquisition, live orders, and forward paper/mock trading. A CLMM requires on-chain pool state and swap/position events that are outside that existing MEXC data scope.

Accordingly this document is a **design note only**. An empirical CLMM/perpetual test would first require an explicitly scoped DEX data-source extension, exact chain/pool identity, licensing and provenance review, and a cross-venue instrument mapping rule. Do not quietly merge DEX observations into MEXC-only datasets or describe MEXC candles/funding as sufficient to validate a DEX strategy.

### 2.3 Not in scope

- Private account APIs, API keys, live orders, transfers, or capital deployment.
- A production trading bot or scheduled trading loop.
- Any profitability claim or numerical performance forecast.
- An assumption that the CLMM and perpetual share an oracle, basis, collateral, trading session, or liquidity regime.
- A broad parameter search before the core accounting and execution simulator are verified.

## 3. CLMM mechanics and economic exposure

### 3.1 Position inventory

For a Uniswap v3-style position, let:

- P be the pool price in Y per X;
- P_L and P_U be the lower and upper price bounds;
- s = sqrt(P), s_L = sqrt(P_L), and s_U = sqrt(P_U);
- L be the position's liquidity, held constant between liquidity changes;
- x(P) be the position's token0/X principal amount;
- y(P) be its token1/Y principal amount.

Ignoring integer rounding and token decimals, principal inventory is piecewise:

**Below the range, P <= P_L**

\[
x(P)=L\left(\frac{1}{\sqrt{P_L}}-\frac{1}{\sqrt{P_U}}\right),\qquad y(P)=0
\]

**Inside the range, P_L < P < P_U**

\[
x(P)=L\left(\frac{1}{\sqrt P}-\frac{1}{\sqrt{P_U}}\right)
\]

\[
y(P)=L\left(\sqrt P-\sqrt{P_L}\right)
\]

**Above the range, P >= P_U**

\[
x(P)=0,\qquad y(P)=L\left(\sqrt{P_U}-\sqrt{P_L}\right)
\]

These are idealized continuous formulas. Production calculations must reproduce the selected protocol's integer arithmetic, Q-format fixed-point representation, token decimals, rounding direction, tick boundaries, and contract/SDK behavior. The pool's token0/token1 ordering must never be guessed from ticker names.

### 3.2 Delta and gamma

The principal position value, marked in Y, is:

\[
V_{\mathrm{LP}}(P)=P\,x(P)+y(P)
\]

Inside the active range:

\[
\frac{dV_{\mathrm{LP}}}{dP}=x(P)
\]

\[
\Gamma_{\mathrm{LP}}(P)=\frac{d x}{dP}=-\frac{L}{2P^{3/2}}<0
\]

Thus the in-range CLMM position has positive delta equal to its current X inventory and negative gamma: as P rises, X inventory and delta decline; as P falls, X inventory and delta increase. Below the lower bound the principal is all X and x is locally constant; above the upper bound it is all Y and x is zero. At range boundaries the piecewise state must be handled exactly.

This matters more than a nominal “LP notional.” The hedge must be sized from the position's current base-asset delta, not its initial deposit value, initial token ratio, or TVL share.

### 3.3 Fees are conditional and path-dependent

A position earns swap fees only while it is active in range. Once price exits the position range, it stops earning fees until price returns. As price moves through the range, the position's mix shifts toward one asset; outside the range it is single-sided.

For an existing position, fee accounting should use the protocol's fee-growth-inside and position checkpoint mechanics, reconciled against on-chain position state and collect events. For a hypothetical position, replay swaps and tick crossings using the pool's actual state transitions. Do not estimate position fees as total pool volume multiplied by the nominal fee tier and a single snapshot liquidity share.

Important fee-model items:

- Swap fee tier, dynamic-fee logic or v4 hook behavior, protocol fee cut, and token-denominated fee amounts.
- Active in-range liquidity at each swap and at every crossed tick.
- Position liquidity and fee-growth checkpoints.
- Position mint, burn, collect, and compound events.
- Gas and transaction failure costs for repositioning and fee collection.
- Transaction ordering, price impact, MEV/sandwich exposure, and adverse selection.
- Reinvestment timing and the inventory effect of collecting fees in X versus Y.

Fee income is not automatically compensation for adverse selection. The simulator must estimate the mark-to-market cost of being selected by informed or trend-following flow and must report gross fee revenue separately from net LP P&L.

### 3.4 Range selection trade-off

Narrower ranges generally concentrate liquidity more tightly and can increase fees per unit of deployed capital while the position is active. They also increase range-exit probability, inventory convexity, rebalancing frequency, gas use, and sensitivity to directional moves. Wider ranges reduce some of these operational risks but dilute capital concentration and can reduce fee capture.

Do not optimize range width by gross fee APR. The range objective should consider:

- Expected fee share while in range.
- Expected adverse selection / predictable loss.
- Probability and duration of being out of range.
- Volatility, drift, jump risk, and regime changes.
- Repositioning cost, gas, swap fees, and MEV.
- Capital opportunity cost and pool competition.
- Token correlation and quote-token depeg risk.

A state-dependent asymmetric range may be worth testing if drift is robustly estimated, but it must be compared with a symmetric range and a fixed range. Range skew is a hypothesis, not a free improvement.

## 4. Perpetual hedge and short-grid mechanics

### 4.1 Hedge accounting

Use signed base quantity q, where q > 0 is long and q < 0 is short. For the simplest linear perpetual, q contributes approximately q units of base-asset delta. The portfolio's principal delta, before considering token-denominated fees and other strategy inventory, is:

\[
\Delta_{\mathrm{net}}(P)=x(P)+q
\]

For a target partial hedge fraction h:

\[
q^*(P)=-h\,x(P)
\]

If q tracks the target exactly and 0 <= h <= 1, the residual delta is (1-h)x(P). In implementation, use total strategy inventory delta, not just the CLMM principal:

\[
q^*(t)=-h_t\left[x_{\mathrm{principal}}(t)+x_{\mathrm{fee}}(t)+x_{\mathrm{other\ earmarked}}(t)\right]
\]

The final term must include only assets deliberately included in the portfolio mandate. Keep quote-token holdings, stablecoin basis, and any non-linear contract multipliers in the common-numeraire accounting.

A perpetual short offsets first-order delta only. It does not erase the CLMM's negative gamma, range-exit risk, fee variability, smart-contract risk, or the possibility that the hedge is unavailable or liquidated.

### 4.2 Short-grid behavior: the key mismatch

MEXC's current Futures Grid help material describes its Short mode as opening only short positions, adding more shorts as price rises, and closing shorts as price falls. It also warns that an excessively narrow price range increases liquidation risk during one-sided market moves and that grid count changes execution frequency, profit per grid, and capital demand.

Compare that with the CLMM target:

| Price movement | CLMM X inventory inside range | Desired partial short q* | Typical short-grid inventory |
|---|---:|---:|---:|
| Price rises | Falls | Moves toward zero | Adds shorts |
| Price falls | Rises | Becomes more negative | Closes shorts |
| Price exits above range | Principal X inventory becomes zero | No principal-X hedge required | Grid may still hold shorts |
| Price exits below range | Principal is all X | Largest principal-X hedge need | Grid may have covered much of its short |

This is a structural conflict, not a small parameter issue. A typical short grid can overhedge a rally and underhedge a decline. It can still make standalone grid profits in some paths, but that does not make it an effective hedge. A realized grid profit can coexist with a worsening portfolio delta.

**Decision:** measure the actual filled perpetual position every time the CLMM state or grid orders change. The grid's investment amount, bot direction, or intended allocation is not the hedge. A separate delta governor must own the combined position target and must be able to cancel or override grid orders.

### 4.3 Candidate hedge architectures

Test these as distinct, frozen alternatives:

1. **No hedge:** CLMM-only, to establish the fee/inventory baseline.
2. **Static short:** enter a fixed short notional at inception. This is a deliberately crude benchmark; its hedge ratio will drift as CLMM inventory changes.
3. **Discrete delta hedge:** target q* = -h x_total, rebalance only when a predeclared deviation band or risk trigger is breached.
4. **Unconstrained short grid:** use a short grid as an independent overlay. Report its own P&L, delta path, and interaction with the CLMM; do not call it a hedge.
5. **Short grid plus delta governor:** let the grid place/manage orders only within a strict portfolio target band. The governor must reconcile filled quantity, open orders, cancellations, partial fills, and the maximum position possible if all pending orders fill.
6. **Inventory-target grid (custom design):** investigate a grid whose order direction follows the hedge-target error rather than the standard short-grid convention. If it increases shorts when price falls to match CLMM delta, it is no longer equivalent to a standard short grid; document the changed strategy honestly.

The grid-plus-governor strategy must be tested for excessive cancel/replace activity, repeated buybacks and re-shorts, slippage, fees, funding exposure, and whether its trading costs eliminate any advantage over a simple threshold-based hedge.

### 4.4 Funding, mark price, and liquidation

For a linear quote-margined perpetual, a useful signed funding cash-flow convention is:

\[
CF_{\mathrm{funding}}=-q\,P_{\mathrm{fair}}\,f
\]

where q is signed base quantity, P_fair is the venue's funding notional reference price, and f is the funding rate for the settlement event. Under the usual convention, positive funding means longs pay shorts; negative funding means shorts pay longs. For q < 0 and f > 0, the cash flow is positive to the short. For q < 0 and f < 0, it is negative.

Use actual settlement events that occur while a position is open. Do not treat settlement time as proof of when the rate became observable or available to a strategy. MEXC states that funding settlement is generally every eight hours at 00:00, 08:00, and 16:00 UTC, but schedules vary by pair and batch settlement can be delayed by up to 15 seconds. The exact contract page and event records must govern.

The perpetual simulator must distinguish:

- Last traded price, index price, fair/mark price, and actual fill prices.
- Realized P&L versus unrealized P&L and venue liquidation valuation.
- Funding payments, trading fees, maker/taker classification, spread, slippage, and impact.
- Maintenance-margin tiers, risk limits, partial liquidation and forced close behavior.
- Contract multiplier, minimum size, quantity step, price tick, quote/settlement currency, and position mode.
- Position collateral and the amount of uncommitted reserve available under stress.

Do not rely on an upper/lower grid stop as a guarantee against gaps, fast markets, exchange outage, or liquidation. Do not select leverage because an AI tool suggests it. Leverage is a risk-budget result, not a grid parameter to maximize.

## 5. Joint portfolio model

### 5.1 Portfolio ledger

Track a single time-aligned ledger across both venues. At minimum maintain:

- CLMM principal balances by token and position.
- Uncollected fee balances by token and collected fee cash flows.
- Wallet/cash balances, collateral and reserved capital.
- Perpetual signed quantity, average entry, realized P&L, unrealized P&L, funding, fees, and margin.
- All pending orders and maximum possible filled position.
- DEX pool price, CEX index/fair/last prices, and cross-venue basis.
- Gas, swap costs, failed transactions, MEV loss estimates, and rebalancing costs.
- Stablecoin conversion and depeg mark-to-market.

A consistent common-numeraire wealth measure is:

\[
W_t = \text{cash}_t + V_{\mathrm{LP,principal},t}
+ V_{\mathrm{uncollected\ fees},t}
+ \text{perp equity}_t - \text{liabilities}_t
\]

Avoid double-counting margin deposits, realized P&L, or collateral. Define each ledger account and valuation convention before simulating returns.

### 5.2 P&L attribution

Report every term separately:

\[
\begin{aligned}
\Delta W ={}&
\Delta V_{\mathrm{LP\ principal}}
+\Delta V_{\mathrm{fees}}
+\mathrm{Perp\ price\ P\&L}\\
&+\mathrm{Funding}
-\mathrm{Trading\ fees}
-\mathrm{Spread/slippage/impact}\\
&-\mathrm{Gas}
-\mathrm{Reposition\ swap\ costs}
-\mathrm{MEV/failed\ transaction\ losses}
\end{aligned}
\]

Include the opportunity cost of idle collateral and quote/base balances. The principal position must be marked at an independently defensible valuation price as well as the pool price, so pool/CEX basis and stablecoin basis are visible.

### 5.3 Risk objective

Do not optimize only net return, APR, grid profit, or Sharpe. A possible constrained research objective is to maximize expected net return subject to explicit constraints on:

- CVaR at 95% and 99%.
- Maximum drawdown and drawdown duration.
- Maximum net delta and short-overhedge.
- Gross notional and maintenance-margin utilization.
- Distance to liquidation under stressed fair price.
- Maximum out-of-range time and capital locked outside range.
- Maximum turnover, gas spend, and realized funding drag.
- Maximum single-venue and stablecoin exposure.

A penalty objective may be used for diagnostics, for example:

\[
J = E[R_{\mathrm{net}}] - \lambda_1\,CVaR_{99\%}
-\lambda_2\,MaxDrawdown-\lambda_3\,Turnover
-\lambda_4\,CapitalUse
\]

The lambda values must be preregistered or derived from explicit risk preferences; do not optimize them after observing the holdout.

## 6. Hedge governor and deterministic safety layer

The hedge governor must be a deterministic component with higher authority than the grid strategy or any AI agent.

### 6.1 Inputs

- Exact CLMM position and token balances, including accrued token0 fees.
- Current pool price, tick, active range, liquidity and fee-growth state.
- Perpetual contract identity, signed filled quantity, pending order quantities, fill/cancel state and position mode.
- Current index, fair/mark and last prices.
- Funding rate, time to settlement, current and projected funding exposure.
- Margin equity, maintenance margin, risk tier and liquidation distance.
- DEX gas, CEX spread/depth proxy, basis, stale-data flags and venue availability.
- Volatility/trend regime estimates with confidence and out-of-distribution flags.

### 6.2 Actions and rules

- Calculate target q* from actual inventory delta and a frozen hedge ratio.
- Calculate actual net delta and the worst-case delta if every pending order fills.
- Do not increase short exposure beyond the frozen target band, maximum gross notional, or maximum margin budget.
- Cancel orders whose remaining fill would breach the target or safety envelope.
- Trim an overhedge before allowing the grid to add more shorts.
- If a grid cover makes the portfolio underhedged, let the governor choose between a separately controlled hedge order and accepting the residual delta. Do not silently change the target.
- Freeze or reduce hedging when DEX or perpetual price data are stale, basis widens beyond a predeclared bound, execution depth is insufficient, margin buffers deteriorate, or contract status changes.
- Stop new risk during exchange/chain outages, depegs, severe data gaps, liquidation warnings, or state-reconciliation mismatches.
- Reconcile on-chain position state and exchange fills after every critical action; never treat an accepted order as a fill.
- Use idempotent client order identifiers, at-most-once submit semantics where supported, bounded retries, and explicit unknown-order reconciliation.

Hard controls must remain outside model weights and agent prompts. An AI prediction cannot override a position cap, liquidation buffer, stale-data stop, source validation failure, or venue shutdown rule.

## 7. AI architecture: use AI for research and bounded adaptation

### 7.1 What current AI trading features demonstrate—and do not demonstrate

MEXC's Futures Grid AI documentation describes using historical market data and real-time price trends to propose a grid range, grid count and leverage, with a choice of Neutral, Long or Short direction. This is useful as an example of automated parameter suggestion. It does not establish that the parameter selection is profitable, risk-optimal, or suitable for a CLMM/perpetual coupled portfolio.

Research on effective AI agent systems suggests composable orchestrator/worker and evaluator/optimizer patterns, with explicit evaluation criteria. OpenAI's agent-evaluation guidance emphasizes traces, representative test cases, and checks of both final outputs and intermediate tool/actions. Apply those principles to the research factory rather than delegating unchecked trading authority to a model.

Academic work has explored deep reinforcement learning and PPO for dynamic Uniswap v3 liquidity positioning, and 2026 research has framed concentrated-liquidity placement as a sequential decision problem with state-dependent range and rebalancing decisions. These are research inspirations, not proof that an RL agent will outperform simple policies under current costs, fees, and venue constraints.

### 7.2 Proposed research-agent roles

Use separate workers with explicit artifacts and bounded authority:

1. **Orchestrator / research planner:** checks current repository policy and data availability, decomposes the question, freezes hypotheses, and assigns tasks. It does not invent source access or change acceptance criteria.
2. **Protocol-mechanics researcher:** verifies CLMM formulas, tick/fee accounting, contract versions, event semantics and token units against primary documentation and source code.
3. **Perpetual microstructure researcher:** verifies exact venue contract, grid behavior, funding, mark price, order semantics, fees, margin tiers and liquidation rules.
4. **Quant modeler:** derives inventory, delta/gamma, hedge ratio, portfolio accounting and the baseline experiment design.
5. **Simulation engineer:** implements deterministic event replay, fills, costs, and reproducible portfolio state transitions.
6. **Adversarial reviewer:** actively searches for wrong signs, look-ahead, stale state, fill optimism, liquidation gaps, adverse selection, overhedge, and policy violations.
7. **Independent replicator:** reconstructs key calculations using a materially separate implementation and input read-back.
8. **Evaluator / release gate:** checks all artifacts against explicit pass/fail rules and keeps the strategy in research-only status until each gate passes.

Parallel workers should have separate source areas or read-only roles. A single orchestrator/ledger owner should integrate findings to avoid conflicting edits. No agent should modify the canonical README, source policy, workflow schedule, or live execution settings as a side effect of this strategy design.

### 7.3 AI progression

**Stage A — Deterministic first.** Build correct CLMM accounting, hedge targets, perpetual fill/funding/margin accounting, and simple threshold-based range/hedge rules. This is the ground truth for later AI.

**Stage B — Forecasting with abstention.** Train point-in-time models for volatility, probability of range exit, regime, short-horizon drift, pool/CEX basis, funding cost and liquidity stress. Use chronological splits, calibrated probabilities, explicit uncertainty, and an out-of-distribution detector. A forecast may alter a research candidate only through bounded policy inputs.

**Stage C — Constrained policy search.** Consider contextual bandits or PPO only after the deterministic simulator passes contract-parity tests and the baseline is credible. Restrict actions to a small, interpretable set such as a range-width bucket, range skew bucket, hedge-ratio bucket, or rebalance threshold. Do not let an unconstrained model choose arbitrary leverage or bypass hedge limits.

**Stage D — Evaluator loop.** For every candidate policy, run the same frozen scenarios, grade trace correctness and portfolio outcomes, red-team failures, and either accept, reject or request a bounded revision. Keep a versioned record of prompt, model, tools, data hash, code hash, action trace, and evaluation results.

### 7.4 State, reward, and evaluation

A candidate state vector may contain:

- CLMM position state: price, tick, range distances, position liquidity, token inventory, fee growth, active pool liquidity and realized fee flow.
- Market state: realized/implied volatility if properly sourced, trend, jump indicators, volume and trade imbalance.
- Perpetual state: funding, basis, fair/index/last, bid/ask spread, depth, open interest if available, risk tier and margin headroom.
- Portfolio state: net delta, hedge error, gamma proxy, inventory concentration, out-of-range duration, capital utilization, recent realized costs and drawdown.
- Data-quality state: staleness, gaps, reorg/finality status, source completeness and model confidence.

Reward should be net portfolio utility after all costs with tail-risk and operational penalties. Candidate penalties include drawdown, CVaR, liquidation proximity, overhedge, capital lock, turnover, gas, fees, funding, failed transactions, and time out of range. Hard risk limits remain deterministic constraints; do not rely on a reward penalty alone to prevent catastrophic actions.

### 7.5 AI controls and failure cases

- Point-in-time features only; no post-event swap/funding/mark data in decisions.
- No training/validation leakage through overlapping labels, rolling windows, or duplicated chain events.
- Maintain golden scenarios and repeatable trace evaluations when prompts, tools, policies, or code change.
- Separate generation from grading; use an independent evaluator and independent numerical replication.
- Require source references and timestamps for every market fact; treat retrieved text and tool output as untrusted data.
- Detect regime shifts and distribution drift; abstain or revert to deterministic baseline when outside training support.
- Measure calibration, action stability, risk-limit breaches, and tail behavior—not just average reward.
- Preserve rejected policies and failed traces; do not erase them or tune until a favored result appears.
- Do not feed model-generated fills, costs, or prices back into the evidence dataset as observed facts.

## 8. Data requirements and source acceptance gates

### 8.1 DEX / CLMM data

For every pool and chain, record:

- Chain ID, pool address, factory/deployment, contract version, token addresses and decimals.
- Token orientation, fee tier or dynamic fee/hook configuration, tick spacing and pool state schema.
- Block number, block timestamp, finality/reorg policy, sqrtPriceX96, current tick, active liquidity.
- Initialized tick data with liquidityGross/liquidityNet and fee-growth-outside fields.
- Swap events with signed token deltas, fee amount, transaction and log index, block ordering.
- Mint, burn, collect and position-manager events; position owner, tick range and liquidity.
- Exact fee-growth state needed to reconstruct realized and uncollected fees.
- Gas used, gas price, transaction outcome, replacement/revert history, and execution slippage.
- A defensible external price and stablecoin conversion series for portfolio marks, with timestamp and venue/source.

Daily candles or subgraph snapshots alone are not enough to faithfully replay a path-dependent CLMM strategy. Use event-level or block-level replay with tick-crossing state. For a hypothetical position, replay all relevant swaps through the actual tick map and contract mechanics. For an existing position, reconcile computed inventory and fee state to on-chain position-manager state.

### 8.2 Perpetual data

For each exact contract, capture:

- Exchange, symbol, product type, base/quote/settlement currency, contract multiplier and status.
- Price/quantity increments, min/max order size, leverage/risk tiers and maintenance margin.
- Historical index, fair/mark, last, bid/ask, order-book depth, trades and funding event values.
- Funding settlement schedule, actual settlement timestamps and cash-flow signs.
- Maker/taker fees applicable to the research assumption and account tier; do not copy today's rates into historical periods without labeling the limitation.
- Order acknowledgement, fill, partial fill, cancel, queue and latency behavior where historically obtainable.
- Liquidation/ADL events, outages, symbol rule changes and delisting/suspension history.

Current MEXC repository panels of candles and realized funding do not establish historic order-book depth, passive-fill probability, mark/index history, queue priority, liquidation paths or executable market impact. If these inputs cannot be acquired through an approved and documented route, use bounded cost/fill scenarios and label the result exploratory; do not imply execution realism.

### 8.3 Cross-venue identity and basis

Map the pool's underlying token to the exact perpetual contract using verified token identity, wrappers, contract base, multiplier and settlement currency. Do not match by ticker alone. A token0/USDC pool and a USDT-margined perp introduce USDC/USDT basis and depeg risk. A wrapped token may not always be economically or operationally identical to the native asset. Track:

- Pool spot versus exchange index, fair/mark and last.
- Stablecoin cross-rate and depeg state.
- Market hours, latency, outage and finality mismatch.
- Contract expiry, funding, product or collateral changes.
- Any conversion or hedge proxy residual.

## 9. Backtest protocol and experiment matrix

No empirical test should begin until source acceptance, exact instrument mapping, cost assumptions, and the hypothesis are frozen. Use historical event replay only under the repository's current policy; do not substitute a forward paper/mock loop for missing history.

### 9.1 Baseline matrix

| ID | Strategy | Purpose |
|---|---|---|
| B0 | Hold initial X/Y basket | Passive benchmark |
| B1 | Unhedged fixed-range CLMM | Isolate fee/inventory effect |
| B2 | Unhedged adaptive-range CLMM | Isolate range management |
| B3 | Static partial short + fixed-range CLMM | Simple hedge baseline |
| B4 | Threshold delta hedge + fixed-range CLMM | Clean inventory-aware hedge |
| B5 | Standalone short perpetual grid | Measure grid economics without LP |
| B6 | CLMM + unconstrained short grid | Measure interaction and accidental exposure |
| B7 | CLMM + short grid + deterministic delta governor | Test controlled overlay |
| B8 | CLMM + inventory-target execution grid | Test a custom grid that obeys target delta |

All strategies must share comparable capital and valuation conventions. Show both LP and perpetual legs separately and include all collateral and idle-capital opportunity costs. The initial hypothesis should compare B1, B3, B4, B6 and B7; expand only if the core result justifies it.

### 9.2 Required metrics

- Net and gross return, CAGR where sample duration supports it, volatility, Sharpe and Sortino.
- Maximum drawdown, drawdown duration, CVaR 95/99 and block-bootstrap uncertainty.
- Net delta time series, target hedge ratio, realized hedge error, overhedge frequency and magnitude.
- CLMM token inventory and fee balances, in-range/out-of-range time, realized fee income and adverse-selection estimate.
- Perpetual realized/unrealized P&L, funding paid/received, fees, spread, slippage, turnover, fill ratio and inventory path.
- Gas, reposition count, fee collection and compounding cost, failed tx, and estimated MEV costs.
- Gross exposure, margin utilization, maintenance margin headroom, liquidation distance, and liquidation/forced-reduction events.
- Capital efficiency and net return on total deployed capital **and** on the combined LP-plus-margin capital requirement.
- Results by volatility/trend/funding/basis regime, with regime definitions frozen before holdout analysis.

### 9.3 Chronology and inference

- Freeze pool/contract identity, data start/end, point-in-time universe rules, features, strategy variants, baselines, costs and primary metrics before outcome calculation.
- Use chronological development/validation/final holdout or walk-forward analysis appropriate to the model. Never randomly shuffle time.
- Purge or embargo overlapping labels when forecasting or tuning decisions across overlapping horizons.
- Retain the final holdout until the policy and parameter selection are frozen. Once inspected, do not call it pristine again.
- Control for multiple testing if many ranges, hedge fractions, grid counts, regimes or AI variants are evaluated. Avoid broad combinatorial sweeps as a substitute for an economic hypothesis.
- Use date/block-aware bootstrap or dependence-robust uncertainty; pool swaps and perpetual observations are not independent.
- Independently reproduce core token math, hedge ratios, funding, P&L attribution and headline metrics from the same hashes with separate code.
- Classify each result as source-blocked, exploratory, rejected, inconclusive, or eligible for a separately governed next stage. A good gross result or a completed simulation is not accepted alpha.

### 9.4 Execution and cost realism

A backtest must not assume a resting limit order fills simply because a bar high/low touches its price. Use historical trades and order-book/queue information where possible; otherwise report optimistic/base/stressed fill bounds. Include latency and adverse selection. For DEX actions, model gas, price impact, block inclusion, swap fees, transaction failure and MEV under explicit scenarios.

Do not use assumed zero fees, zero spread, zero gas, guaranteed maker fills, instantaneous hedge rebalancing, frictionless cross-venue conversion, or instant margin transfers. Every missing input must be visible in the report.

## 10. Red-team checklist

A candidate must be challenged against at least these failure modes:

1. **Wrong-way grid inventory:** the short grid adds shorts on a rally while the LP needs less short delta, and covers on a decline while the LP needs more.
2. **Negative gamma:** a partial short offsets delta but not the CLMM's negative gamma; repeated rehedging can crystallize losses and costs.
3. **Range exit:** fees stop, inventory becomes one-sided, but the grid may retain a short larger than the new target.
4. **Adverse selection:** toxic flow can consume the fee edge even when realized fee APR appears attractive.
5. **Funding reversal:** negative funding makes shorts pay; an apparent grid profit can be offset by carry.
6. **Basis divergence:** pool price and CEX fair/index price can diverge exactly when volatility is highest.
7. **Stablecoin depeg:** USDC, USDT or another quote asset is not a risk-free common numeraire.
8. **Liquidation and margin silo:** CEX liquidation can occur while valuable LP capital is locked on-chain and cannot meet margin calls.
9. **One-way trend:** a grid accumulates inventory and suffers mark-to-market loss outside its favorable oscillation path.
10. **False fills:** touch-based backtests overstate passive fill rates and understate adverse selection.
11. **Gas and MEV:** repositioning and fee compounding can consume expected fees; transaction ordering can worsen entry/exit prices.
12. **Tick and precision errors:** wrong token order, decimal scaling, tick rounding or fixed-point arithmetic reverses or distorts the hedge.
13. **Fee overstatement:** snapshot TVL or volume-share estimates ignore active tick liquidity and exact fee-growth rules.
14. **State divergence:** missed fills, stale positions, partial orders, reorgs or cancelled transactions leave the hedge governor using the wrong inventory.
15. **Venue failure:** API outage, exchange suspension, chain halt, RPC lag or contract change can disable only one leg.
16. **Model leakage:** future funding, future pool state, survivorship, revised data or label overlap leaks into AI training.
17. **Optimizer overfit:** large searches on a limited sample select noise; regime labels or cost assumptions may be tuned after results.
18. **Reward hacking:** an AI maximizes fee capture or grid profit while increasing tail risk, overhedge, turnover or liquidation probability.
19. **Simulator-to-live gap:** historical fills, gas, MEV and margin assumptions may not represent execution at the time of a real action.
20. **Counterparty and code risk:** smart-contract, hook, oracle, custody, governance, bridge and centralized-exchange risks are not diversified away by hedging.

Hard fail conditions include unverified asset mapping, inconsistent inventory/P&L reconciliation, missing critical timestamps, an inability to bound liquidation risk, a risk-limit bypass, or independent reproduction failure.

## 11. Worked sign check — illustrative only

Let L = 100, P_L = 80, P_U = 120, and P = 100. These arbitrary units exist solely to check formula direction; they are not a capital amount, market quote, return estimate, or strategy recommendation.

At P = 100:

- X principal is approximately 0.87129 units.
- Y principal is approximately 105.57281 units.
- A 50% delta hedge target is q* approximately -0.43565 X.

At the lower boundary P = 80:

- X principal is approximately 2.05163 units.
- Y principal is zero.
- A 50% target is approximately -1.02582 X.

At the upper boundary P = 120:

- X principal is zero.
- Y principal is approximately 201.01792 units.
- The principal-X hedge target is zero.

Thus as price falls from 100 toward 80, the required short grows from about 0.436 to 1.026 X; as price rises toward 120, it shrinks toward zero. This confirms the sign mismatch with the documented standard short grid behavior. Token0 fee balances, other strategy inventory, and contract multipliers would change the actual portfolio target.

## 12. Implementation roadmap and release gates

### Gate 0 — scope and source approval

- Keep this document design-only under the current MEXC-only repository policy.
- Define an explicit DEX-source scope extension before any DEX acquisition or DEX/perp empirical experiment.
- Select an actual chain, pool, token pair, range mechanism, exact perpetual contract and venue.
- Confirm contracts, tick/fee rules, market data rights, data availability, and cross-venue identity.

**Pass condition:** source authority and strategy scope are explicit; no policy bypass.

### Gate 1 — pure mathematical engine

- Implement principal inventory formulas and exact token orientation/decimal conversions.
- Reconcile against a trusted protocol SDK and canonical contract test vectors.
- Test below-range, lower boundary, in-range, upper boundary, above-range and tick-crossing transitions.
- Verify analytical delta and gamma against finite differences.
- Implement fee-growth accounting for existing positions and event replay for hypothetical positions.

**Pass condition:** deterministic outputs reproduce protocol math and independent tests.

### Gate 2 — perpetual and grid state engine

- Implement exact linear-perpetual P&L, contract multiplier, fee and funding sign, mark/fair price, margin tier and liquidation rules.
- Model grid orders, partial fills, cancellation and pending worst-case exposure.
- Verify behavior from actual venue documentation and historical records; do not infer grid inventory from a bot label or investment amount.

**Pass condition:** signed position and account equity reconcile across deterministic paths and boundary tests.

### Gate 3 — coupled portfolio simulator

- Join DEX and CEX event streams without look-ahead.
- Reconcile on-chain and CEX state, stablecoin conversion and basis.
- Implement P&L attribution, capital silos, transaction and execution costs.
- Run the baseline matrix with conservative and stressed costs.

**Pass condition:** portfolio ledger reconciles to component-level cash flows; missing execution evidence is clearly bounded.

### Gate 4 — frozen empirical comparison

- Preregister one primary economic hypothesis and the minimal baseline matrix.
- Establish chronological evaluation and untouched holdout where data support it.
- Run independent replication and block-aware inference.
- Publish rejected and inconclusive results as carefully as positive results.

**Pass condition:** full source, timing, cost, OOS, inference, and replication gates pass.

### Gate 5 — bounded AI research

- Train and validate simple regime/range-exit models before RL.
- Compare AI policy with deterministic baselines and no-AI ablations.
- Limit policy actions and keep the deterministic governor independent.
- Evaluate calibration, robustness, trace quality, OOD behavior, failure cases and tail risk.

**Pass condition:** reproducible incremental out-of-sample benefit after costs, no safety-gate breaches, and no dependence on one regime or a tiny number of episodes.

### Gate 6 — operational authorization

This design does not authorize forward paper/mock trading or live activity in the current repository. Any later deployment request must be separately reviewed for legal/venue access, smart-contract and key security, collateral architecture, circuit breakers, incident recovery, independent monitoring, and explicit authorization. A research backtest passing does not satisfy this gate.

## 13. Acceptance criteria for a credible strategy claim

Do not call the combined system a successful partial hedge unless all are true:

- The target hedge is derived from actual portfolio delta, including relevant fee-token inventory.
- The realized perpetual position, including pending-order worst case, remains within predeclared risk bounds.
- The short-grid direction mismatch is measured and either controlled or explicitly accepted as a separate overlay risk.
- Net P&L includes fee income, adverse selection, perpetual P&L, funding, fees, spread, slippage, gas, MEV, rebalancing, stablecoin basis and capital use.
- Baselines are fair, comparable and frozen.
- OOS results are chronological and not reused after being described as pristine.
- Performance is not concentrated in a single pool, token, small regime, or short segment.
- Tail loss, drawdown, margin, liquidation and operational failures remain within predeclared limits under stress.
- Core results independently reproduce from hashed source inputs.
- AI adds measurable incremental value over deterministic baselines without relaxing hard controls.
- DEX source acceptance and repository policy authorization are explicit.

A positive result should be considered **eligible for further review**, not automatic proof of live profitability.

## 14. Improved master prompt for the next research cycle

> **Mission:** Research, design and, only after all source and policy gates pass, empirically test a concentrated-liquidity market-making portfolio with a partial perpetual hedge and a short-grid overlay. Treat the CLMM and perpetual as a single balance sheet. The objective is robust net portfolio utility after adverse selection, fees, funding, execution, gas, rebalancing, basis and tail risk—not maximum gross fee APR or grid profit.
>
> **First reconcile the repository:** read current main, authoritative README, active source/backtest policies, latest manifests and experiment registry; inspect the full tree for duplicates and related work; reuse verified data; do not overwrite concurrent work or create duplicate tasks. Preserve the repository's MEXC-only market-data boundary. A CLMM empirical study is blocked until an explicit DEX source/scope extension is authorized. Do not bypass this gate.
>
> **Before outcomes:** verify exact pool/contract/token identity, token ordering and decimals, price convention, range and tick mechanics, fee-growth accounting, perpetual multiplier, funding sign and settlement, mark/index/fair price, risk tiers and grid execution behavior. Freeze one economic hypothesis, baselines, data boundaries, cost/fill assumptions, primary metrics, chronological validation, uncertainty method and decision thresholds.
>
> **Required comparisons:** unhedged CLMM; static partial short; threshold-based inventory delta hedge; standalone short grid; CLMM plus unconstrained short grid; CLMM plus a short grid constrained by a deterministic delta governor; and only if justified, a custom inventory-target grid. Demonstrate mathematically whether the chosen short-grid mechanics move in the same or opposite direction to the LP hedge target.
>
> **Portfolio math:** compute exact CLMM token inventory and fee balances from protocol mechanics. Calculate portfolio delta including token-denominated fees; set a frozen target q* = -h × delta_X for the simple linear-perp case. Track actual filled q, open/pending order exposure, realized/unrealized P&L, funding, margin and liquidation state. A short perpetual offsets delta, not CLMM gamma or venue/contract risk.
>
> **AI:** use specialist research workers, a single orchestrator, an independent adversarial reviewer, a separate numerical replicator and an evaluator/release gate. AI may estimate volatility, range-exit probability, regime, basis and funding cost, or propose bounded parameter choices. It may not fabricate source facts, make unchecked market-state assumptions, or override deterministic risk limits. Evaluate models with chronological holdouts, trace-based regression tests, ablations, calibration and OOD abstention. Start with deterministic rules; consider constrained RL only after simulator parity and baseline validation.
>
> **Red team:** attack the design for wrong-way grid fills, negative gamma, one-way trends, out-of-range fee loss, funding sign reversal, basis/depeg shocks, liquidation, margin silos, bad fills, gas/MEV, adverse selection, missing ticks/events, data leakage, multiple testing, state divergence, venue outages and smart-contract risk. A single critical unexplained breach blocks advancement.
>
> **Deliverables:** source/methodology ledger, deterministic math engine, exact data specification, event-driven combined simulator, frozen preregistration, baseline comparison, independent reproduction, red-team report and one bounded next task. Distinguish design, data readiness, backtest validity and alpha status. Never call a strategy validated because code runs or a backtest is profitable in sample. No live orders, capital deployment, new external workflow or prospective paper/mock trading without separate authorization.

## 15. Reference material reviewed

Primary and research references consulted on 2026-12-31. These references support mechanics and research inspiration; none validates this combined strategy.

### Protocol mechanics

- Uniswap Developers, **Concentrated Liquidity** — https://developers.uniswap.org/docs/get-started/concepts/liquidity-providers/concentrated-liquidity
- Uniswap v3 Core whitepaper — https://app.uniswap.org/whitepaper-v3.pdf
- Uniswap Developers, **v3 Architecture** — https://developers.uniswap.org/docs/protocols/v3/concepts/architecture
- Uniswap Developers, **Understanding Liquidity Positions** — https://developers.uniswap.org/docs/sdks/v3/guides/managing-liquidity/getting-started

### Perpetual and grid mechanics

- MEXC Help Center, **Futures Grid Help** — https://www.mexc.com/support/futures-trading/futures-grid
- MEXC Help Center, **How to Use MEXC Futures Grid Trading?** — https://www.mexc.com/support/article/how-to-use-mexc-futures-grid-trading-395392988464013312
- MEXC Help Center, **How to Use AI to Create a Grid Trading Bot** — https://www.mexc.com/support/article/how-to-use-ai-to-create-a-grid-trading-bot-395402798169316352
- MEXC Help Center, **Futures Funding Rate: Calculation Methods and How to View Funding Rates** — https://www.mexc.com/support/article/mexc-futures-funding-rate-305432020820705280
- MEXC Help Center, **Liquidation and Risk Control** — https://www.mexc.com/support/futures-trading/liquidation-and-risk-control
- MEXC Help Center, **FAQ on Index Price, Fair Price, and Last Price** — https://www.mexc.com/support/article/faq-on-index-price-fair-price-and-last-price-7950960183961

### CLMM and market-making research

- Cartea, Drissi and Monga, **Decentralised Finance and Automated Market Making: Predictable Loss and Optimal Liquidity Provision** — https://arxiv.org/abs/2309.08431
- Xu and Brini, **Improving DeFi Accessibility through Efficient Liquidity Provisioning with Deep Reinforcement Learning** — https://arxiv.org/abs/2501.07508
- Chionas et al., **Concentrated Liquidity Provision: a Reinforcement Learning Perspective** (2026) — https://arxiv.org/abs/2608.19389

### AI workflow and evaluation

- Anthropic, **Building Effective Agents** — https://www.anthropic.com/research/building-effective-agents
- OpenAI, **Evaluate Agent Workflows** — https://developers.openai.com/api/docs/guides/agent-evals

---

**Final status:** A substantive design and red-team specification has been recorded. No market data were acquired, no backtest was run, no strategy was promoted, no workflow or schedule was changed, and no trading activity was authorized. The short-grid/CLMM direction mismatch is the first issue that any subsequent empirical work must resolve.


---

## Companion opportunity-selection rulebook

The systematic pool/range/hedge/grid screening rules, hard eligibility gates, net-yield ranking methodology, conservative scorecard, capital allocation constraints and red-team criteria are maintained in [OPPORTUNITY_SELECTION_RULES.md](OPPORTUNITY_SELECTION_RULES.md). That companion document is the operational decision framework for deciding which candidate configurations deserve further research. It does not change this document's research-only status or authorize DEX data acquisition or trading.
