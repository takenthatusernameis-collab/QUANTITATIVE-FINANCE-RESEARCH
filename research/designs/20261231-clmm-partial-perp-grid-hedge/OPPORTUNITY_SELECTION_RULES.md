# Systematic opportunity-selection rules: concentrated-liquidity pools with partial perpetual hedges and short-grid overlays

**Rule set:** 1.0  
**Decision date:** 2026-12-31  
**Status:** RESEARCH DESIGN — NOT EMPIRICALLY VALIDATED, NOT A LIVE TRADING RULEBOOK, NO CAPITAL AUTHORIZATION  
**Companion design:** [RESEARCH_DESIGN.md](RESEARCH_DESIGN.md)  
**Decision philosophy:** Institutional market-making discipline: price flow toxicity, inventory, adverse selection, liquidity competition, capacity, execution, funding, and tail risk. Do not optimize headline APR.

---

## 1. Decision in one page

The system must select **pool-position-perpetual configurations**, not rank token pairs or pools by headline APR.

A candidate is a tuple:

\[
c=(chain,\ protocol,\ pool,\ tokens,\ fee/hook,\ range,\ size,\ perp,\ hedge\ rule,\ grid\ rule)
\]

The same pool can contain many economically different opportunities because price range, tick-level liquidity, fee settings, LP competition, and position size materially change its realized fees and risk.

### 1.1 Rules adopted

1. **Reject first.** Smart-contract, token, source-integrity, market-data, execution, or risk failures are hard exclusions. No attractive APY compensates for a failed hard gate.
2. **Measure the exact hypothetical position.** Reconstruct fee accrual using each swap's active tick and position share; use exact token inventory and fee-growth accounting. Do not extrapolate pool fee APR from TVL or headline volume.
3. **Estimate toxic-flow costs.** Measure synchronized external-reference markouts / loss-versus-rebalancing (LVR), realized spread, and inventory mark-to-market. Track LP competition separately (FLAIR-like liquidity-adjusted fee competitiveness).
4. **Calculate the whole balance sheet.** Include CLMM principal and fees, perpetual P&L and funding, gas, swaps, rebalances, execution, collateral, stablecoin basis, and idle/reserve capital.
5. **Use a direct delta hedge as the reference hedge.** A partial hedge targets actual portfolio inventory delta, not the initial deposit.
6. **Do not call an ordinary short grid a hedge.** In the documented MEXC short mode, rising prices add shorts and falling prices close shorts. A standard CLMM's token0 inventory generally declines as price rises and increases as price falls. This mismatch can overhedge a rally and underhedge a decline. A short grid is an independent countertrend overlay unless a deterministic delta governor constrains its filled and pending exposure.
7. **Rank by conservative out-of-sample net yield.** The primary ranking statistic is the lower confidence bound of annualized net excess return on all-in committed capital. A quality score is a tie-breaker and diagnostic, never a substitute for positive net economics.
8. **Size by risk and capacity, not equal dollars or advertised APY.** Diversify across independent risk clusters and cap positions by realistic market impact, available liquidity, venue margin and stressed loss.
9. **AI may forecast and prioritize, not authorize risk.** Use bounded predictions and independent review. Hard limits, state reconciliation, liquidation safeguards and circuit breakers remain deterministic.

### 1.2 What counts as a selected opportunity

A candidate may be called **QUALIFIED FOR FURTHER RESEARCH** only after all hard gates pass, and the 95% confidence lower bound for out-of-sample net excess yield is positive after costs, compared with a matched benchmark and the simpler no-grid / direct-hedge alternatives. This is still not authorization for live capital.

Use these distinct statuses:

- REJECTED_HARD_GATE — a critical security, identity, data, execution, or risk failure.
- EXPLORATORY_ONLY — promising enough to investigate, but insufficient history or incomplete cost evidence.
- WATCHLIST — hard gates pass but conservative net edge or confidence is not yet sufficient.
- QUALIFIED_FOR_FURTHER_RESEARCH — all research gates pass and out-of-sample evidence supports positive net excess utility.
- INCONCLUSIVE — data or estimates cannot distinguish the candidate from noise or the benchmark.
- REJECTED_ECONOMICS — sufficiently strong evidence that the net economics fail the hurdle.
- BLOCKED_POLICY_OR_SOURCE — the required data source or scope is not authorized.

No single aggregate status may collapse source validity, strategy validity, venue execution, and alpha acceptance.

---

## 2. Scope and strategic assumptions

### 2.1 Initial reference system

- CLMM: Uniswap v3/v4-style concentrated liquidity, with exact deployed protocol and chain mechanics verified for every pool.
- Perpetual: linear quote-margined contract on the same underlying asset as the CLMM risky token, unless a separately tested conversion / basis model proves another mapping.
- Price convention: P is quote units per one unit of the risky/base token X; the position token order and decimals must be read from contract state, never inferred from ticker labels.
- Hedge: signed quantity q, where positive is long and negative is short.
- Initial hedge fractions for a compact, preregistered sensitivity set: h in {0, 0.25, 0.50, 0.75, 1.00}. These are comparison cases, not recommendations. A later policy may set a state-dependent ratio only after independent evidence.
- Grid: an exchange-native short grid is treated as a separate strategy component unless the delta governor enforces the portfolio hedge envelope.
- Capital: DEX principal, CEX margin, stablecoin reserves, and operating buffers are separate capital silos until proven transferable under stress.

### 2.2 Repository boundary

The research repository's governing contract is MEXC-only for exchange-native market data and does not authorize unapproved DEX acquisition or prospective/live trading. This rules document is a research specification only. A CLMM dataset or cross-venue experiment requires an explicitly authorized DEX data-source scope, provenance plan and policy update before acquisition. Do not mix DEX observations into MEXC-only datasets or imply MEXC candles/funding establish DEX position economics.

### 2.3 What the system is not

- Not a ranking of current APY, APR, TVL, or volume.
- Not a token-picking model based on social popularity or ticker recognition.
- Not a presumption that a stablecoin pair is risk-free.
- Not a presumption that a perpetual market provides a reliable hedge just because the symbol looks similar.
- Not a bot that lets an AI or grid implementation choose leverage and collateral without deterministic constraints.
- Not a live deployment mandate.

---

## 3. Candidate discovery and identity normalization

### 3.1 Candidate identity

Store a canonical record for every candidate with at least:

- Chain ID, finalized block range, protocol name/version, factory/deployment address, pool address.
- Token0/token1 contract addresses, decimals, exact symbol/name metadata, verified implementation/proxy status.
- Fee tier or dynamic fee configuration, tick spacing, hook address and hook code hash/permissions for v4.
- Current tick, sqrtPrice, active liquidity, initialized tick state, and liquidity distribution across the proposed range.
- Candidate lower/upper ticks, equivalent human prices, position liquidity, notional and token deposit mix.
- Reference price sources, quote conversion and stablecoin used as numeraire.
- Exact perpetual venue, contract symbol and ID, product type, base/quote/settlement currency, multiplier, price/quantity precision and margin model.
- Grid product and mode, order semantics, grid range/spacing/count, maximum filled short, pending order exposure and stop/recovery behavior.
- Data interval, hashes, timestamps, missingness, parser/code version and point-in-time availability.

A candidate's unique key must include pool plus proposed range plus intended capital size and hedge implementation. Do not treat different ranges or hedges as duplicate observations of the same strategy.

### 3.2 Pool / protocol discovery

Use a broad protocol- and chain-specific catalogue for discovery; do not rank from a top-N website list. Uniswap's v3 subgraph documentation identifies pool state, swaps, positions, ticks, and hourly/daily entities as useful discovery/indexing data, but financial acceptance must reconcile indexed data to on-chain state and events.

For v4, inspect each pool's hook address, code, permissions and dynamic-fee/custom-accounting behavior. Hooks can alter swap, fee, liquidity and accounting logic; an unknown or unreviewed hook is not a routine standard CLMM pool.

---

## 4. Hard eligibility filters — in this exact order

Any hard-gate failure rejects or blocks the candidate before its yield is scored.

### Gate A — policy, identity and source authority

Pass only if:

- The data source and intended research scope are authorized.
- Chain, protocol version, factory, pool and token addresses are canonical and verified.
- Token order, decimals, price orientation, fee configuration and tick spacing are independently checked.
- The pool's state and event history can be reconciled to finalized chain data with a documented reorg/finality policy.
- Reference-price sources have timestamps, known methodology and enough independent observations to estimate basis and adverse selection.
- The exact perpetual contract is identified from official venue specifications; ticker-only mapping is prohibited.

Reject/hold if the pool or token identity is ambiguous, event history is incomplete in economically material periods, the price source is unreliable, or a required source is outside the authorized scope.

### Gate B — contract, token and hook safety

Immediate exclusion unless specifically reviewed and approved:

- Honeypot behavior, transfer restrictions, unknown transfer taxes, unexpected rebasing or non-standard token accounting.
- Unverified or unexplained proxy implementation / administrator privileges that can materially change balances, transfers, or trading.
- Unknown blacklist, freeze, mint, pause, seize, or upgrade privileges.
- Contract code or ownership behavior that can prevent exit, confiscate value, or change fees without transparent controls.
- v4 hook code or permissions that have not been independently reviewed; custom accounting or fee behavior that cannot be reproduced.
- Exploit, depeg, bridge, oracle, governance, custody or security incidents with unresolved material exposure.

An audit is evidence, not proof of safety. Verify deployed bytecode, implementation, admin keys, upgrade paths, timelocks, pause powers, known incidents and actual contract behavior. For v4, a hook is part of the strategy's contract risk, not optional metadata.

For stablecoins, record issuer, redemption mechanism, collateral, liquidity, depeg history, chain-specific risks and conversion source. Stablecoin/stablecoin pools are not automatically low risk.

### Gate C — data integrity and sample length

Required for a ranked candidate:

- At least **180 calendar days** of complete, finalized, position-relevant pool events and a synchronized external reference price. This is the initial screening standard, not a claim that 180 days captures every regime.
- A preferred **365-day or longer** history for a stronger selection claim, including at least one chronological holdout period.
- Full swap ordering within blocks by transaction/log index; all relevant tick crossings and liquidity changes; validated fee-growth and position state.
- Complete or explicitly reconciled Mint/Burn/Collect and pool fee configuration / hook changes.
- No unresolved missing-event gap that could materially change the simulated position's inventory or fees.
- Synchronized perpetual index/mark/last prices, trades, funding settlements and contract rules for a hedged candidate.
- Data availability timestamps separated from event/settlement timestamps. A funding settlement timestamp does not prove that the rate was observable before settlement.

Use 30-day histories only for preliminary discovery and anomaly detection, 90-day histories for exploratory screening, 180-day histories for ranked research candidates, and 365-day+ histories for stronger out-of-sample claims. If the required chain, price, funding or execution history does not exist, classify the candidate honestly as EXPLORATORY_ONLY, INCONCLUSIVE or BLOCKED_POLICY_OR_SOURCE.

A short sample must not be annualized into a persuasive headline yield. Require rolling subperiod reporting; if all observations represent one calm or one trending regime, report regime coverage as incomplete.

### Gate D — position and execution capacity

Capacity is assessed relative to the intended capital, not by an arbitrary global TVL or volume cutoff.

For each proposed range and size, calculate:

- The position's share of active liquidity in each relevant tick interval.
- The impact of the new position on its own fee share and other LPs' liquidity.
- Liquidity and executable depth around the current price and both range boundaries.
- Expected price impact and slippage for entry, hedge, rebalancing, and exit.
- Perpetual depth at the intended order size and during stress; notional capacity must include pending grid orders.
- Gas and expected transaction inclusion / failure cost.
- Whether the candidate can be exited or risk-reduced with the available venues and collateral.

Initial conservative capacity guardrail: do not advance a candidate if its proposed addition would exceed **5% of active liquidity** across a material part of its intended earning range, unless a specific depth/impact replay demonstrates that the resulting fee dilution and market impact remain acceptable. This 5% value is a provisional review trigger, not a universal market law. Report the full position-size versus net-yield curve and choose the largest size that remains within frozen impact, drawdown and liquidation limits.

No universal minimum TVL, 24-hour volume or token age is used as a sufficient condition. These metrics can be manipulated and do not establish executable liquidity.

### Gate E — perpetual / hedge eligibility

A candidate can remain on the unhedged LP research list if it has no suitable perpetual; it cannot be described as a paired or hedged opportunity.

For the paired strategy, require:

- Verified base-asset identity and contract multiplier.
- A defensible historical index/mark series and actual funding settlement records.
- Adequate spot/perpetual depth and spread for the expected rebalance size.
- Position reporting, fills, partial fills, pending orders, cancel confirmation and margin state.
- Known fees, margin tiers, maintenance requirements, liquidation/forced-reduction and outage behavior.
- Basis stability sufficient for the required stress budget.
- Separate margin/collateral reserve sufficient for stressed moves without assuming DEX capital can be transferred.

If the actual bot/venue does not expose filled position and open/pending order quantities reliably, it is ineligible for a controlled hedge. A dashboard's intended investment amount is not a position ledger.

### Gate F — short-grid-specific eligibility

A standard short grid must never pass the hard gate as a primary LP hedge on its own.

It may be considered in one of two ways:

1. COUNTERTREND_OVERLAY: independent strategy with explicit risk budget; no claim that its position tracks the LP hedge target.
2. GOVERNED_HEDGE_EXECUTION: grid orders are subordinate to a deterministic controller that caps filled plus worst-case pending exposure within the actual hedge target envelope.

A controlled grid must permit the system to:
- Read actual filled signed quantity and average entry.
- Read every working order, remaining quantity and possible fill.
- Cancel or amend orders and reconcile uncertain acknowledgements.
- Enforce a maximum short even if every pending order fills.
- Reduce an overhedge and prevent the grid from rebuilding the disallowed inventory.
- Halt new exposure on stale data, venue/chain outage, basis stress or margin deterioration.

If those conditions cannot be demonstrated in a deterministic test, classify the short grid as an uncontrolled overlay and exclude it from the hedge-qualified strategy.

---

## 5. Economics: calculate the real position, not proxy APR

### 5.1 Exact position-level fee replay

For each candidate range and size:

1. Reconstruct the tick liquidity active for every swap.
2. Apply the actual pool fee configuration, protocol fee and v4 hook behavior at that time.
3. Calculate the position's share of fees only when its liquidity is active.
4. Reconcile fee-growth-inside accumulators and fee collection to the position's actual state.
5. Track fees by token and convert at a synchronized, defensible mark.
6. Include uncollected fees, collection cadence, gas, swaps required to rebalance and any compounding transaction costs.

A pool's total fee divided by current TVL, or volume multiplied by the nominal fee tier, is not a position-level yield estimate. In v3/v4, only liquidity active at the swap earns the fee, and per-position share varies with tick liquidity and competing positions. v4 dynamic fees and hooks make static fee-tier assumptions especially unsafe.

### 5.2 Flow toxicity, realized spread and LVR

Estimate adverse selection against an external reference price synchronized to each block/swap. At minimum report:

- Signed swap direction and price movement at several predeclared post-trade horizons, chosen to match data granularity and hedge latency.
- Realized spread / post-trade markout by side, time of day where meaningful, volatility and flow regime.
- Loss-versus-rebalancing or a carefully specified predictable-loss measure.
- Fee income net of the estimated adverse-selection cost.
- Competition among LPs / fee liquidity-adjusted returns. A FLAIR-style metric is useful as a supplementary diagnostic of how competitively a position's liquidity is deployed; it does not replace full P&L.

The theoretical LVR literature describes stale AMM prices being picked off by better-informed arbitrageurs. This cost can remain after market-price delta is hedged. Do not assume a perpetual short eliminates LVR.

**No double counting:** the total portfolio ledger must be computed from actual position inventory, fees, perp cash flows and costs marked to a common reference. LVR is then a decomposition/diagnostic of adverse selection relative to a rebalancing benchmark. Do not subtract LVR again from a portfolio P&L that already includes the same inventory/markout loss. A separate fees-minus-LVR measure may be reported as a diagnostic only when its accounting perimeter is explicit.

### 5.3 Net yield on all-in capital

Define the period portfolio wealth change:

\[
\begin{aligned}
\Delta W ={}&
\Delta V_{\mathrm{LP\ principal}}
+\Delta V_{\mathrm{fees}}
+\mathrm{Perp\ realized/unrealized\ P\&L}
+\mathrm{Funding}\\
&-\mathrm{DEX\ gas}
-\mathrm{LP\ rebalancing\ swaps}
-\mathrm{perp\ trading\ fees}
-\mathrm{spread/slippage/impact}\\
&-\mathrm{MEV/failed\ transaction\ losses}
-\mathrm{financing/collateral\ opportunity\ cost}
\end{aligned}
\]

The all-in capital denominator includes:
- Maximum or average deployed CLMM capital under the tested policy.
- Perpetual initial/maintenance margin and prudent variation-margin reserve.
- Idle quote and base inventory required to operate.
- Gas and transaction buffer.
- Any additional collateral or conversion reserve.

Use the portfolio's time-weighted average committed capital and also report peak committed capital. Do not divide by LP principal alone when the hedge requires material margin or reserves.

Primary annualized net excess yield is relative to a frozen, economically matched benchmark and is estimated only for sufficiently long samples. Report fees, LP inventory P&L, hedge price P&L, funding, costs and collateral opportunity cost separately.

### 5.4 Grid economics

For every grid level and completed round trip, calculate expected net profit after:
- Maker/taker fees actually applicable.
- Realistic fill probability and queue position.
- Spread crossing, partial fills, slippage and market impact.
- Funding accrued while the position is open.
- Basis and mark-price effects.
- Inventory mark-to-market and margin cost.

A level touch is not a fill. A candle high/low touch cannot be treated as a guaranteed passive execution. If order-book/queue data are missing, report conservative, base and optimistic fill bounds and keep results exploratory.

A grid step is viable only if its expected gross round-trip edge exceeds all-in round-trip frictions by a predeclared safety margin. Initial screening rule: expected gross cycle edge must be at least **2× measured/bounded round-trip execution costs** before the grid can proceed to a full stress test. This is a conservative design hurdle to prevent fee-churning grids; sensitivity-test 1.5× and 3× without selecting whichever looks best after results.

Model the short inventory path under one-way rallies and gaps. Grid range endpoints and stop orders do not guarantee protection from jumps, outages or liquidation. Funding must be tested through adverse sign reversals and upper-tail magnitudes, not extrapolated from the current funding rate.

---

## 6. Range, hedge and grid rule selection

### 6.1 Range candidate generation

Generate a small, explainable set of price ranges, for example:

- Symmetric log-price ranges around the reference price.
- Volatility-scaled ranges using only lagged realized volatility.
- Asymmetric ranges only where a frozen directional-drift hypothesis justifies the skew.

Use tick-aligned boundaries and exact pool conventions. Do not test hundreds of arbitrary widths against one holdout.

For each candidate range, replay:
- Fraction of time in range.
- Expected time to first exit and out-of-range duration.
- Fee capture by tick and regime.
- Inventory/delta path and ending single-sided inventory.
- Re-entry behavior and any repositioning/compounding costs.
- Sensitivity to volatility jumps, drift changes and basis shocks.

Do not choose a range solely to maximize in-sample fee capture. Use the same frozen range-selection procedure on each historical decision date and test it chronologically.

### 6.2 Direct hedge first

Let x_t be the actual total portfolio delta in base units, including principal X and any X-denominated fee inventory intended to remain in the strategy. For a simple linear perpetual:

\[
q_t^{*}=-h_t x_t
\]

where q_t* is the target signed perpetual base quantity. The exact formula must incorporate contract multiplier, quote conversion, and cross-venue basis where relevant.

Compare five fixed fractions h = {0, 0.25, 0.50, 0.75, 1.00} as a compact baseline. Choose among them using chronological out-of-sample net utility and risk constraints. Do not select the hedge fraction by maximizing gross P&L in the full sample.

A partial hedge offsets first-order delta only. It does not remove CLMM gamma, LVR, basis, stablecoin, smart-contract or liquidation risk.

### 6.3 Short grid is an overlay unless governed

For a common CLMM orientation where X is token0 and P is quote per X:
- Price rises → the CLMM's X inventory / delta falls → required short hedge should move toward zero.
- Price falls → X inventory / delta rises → required short hedge becomes more negative.
- A documented standard short grid adds shorts as price rises and closes shorts as price falls.

Therefore a conventional short grid moves opposite to the desired hedge-inventory adjustment. Its mark-to-market may sometimes offset LP P&L along a particular path, but it does not reliably maintain the desired hedge ratio. Measure its portfolio risk contribution, not its label or standalone realized grid profits.

Decision:
- Prefer a deterministic threshold delta hedge as the primary hedge.
- Allow a short grid only as a small, independently budgeted countertrend overlay, or as a subordinate order-placement tool constrained by the hedge governor.
- Do not let grid orders move the filled-plus-pending short outside the governor's target envelope.
- Reject the combined strategy if the grid reduces headline volatility but increases stress CVaR, liquidation probability, or net losses after costs.

### 6.4 Hedge performance tests

A candidate hedge must demonstrate all of:

- Lower out-of-sample portfolio CVaR / expected shortfall than the unhedged LP under the same scenarios.
- Controlled maximum and tail net delta, including pending-order worst case.
- Positive or acceptable net utility after funding, fees, spread, slippage, collateral and rebalancing.
- Robustness when funding becomes negative, basis widens, and the underlying trends one way.
- No greater probability of forced liquidation or operational desynchronization.
- Improvement over a much simpler direct delta hedge if the grid complexity is retained.

A grid that adds negative delta but fails to reduce the relevant left-tail risk is not a hedge, even if its own backtest has positive realized grid profit.

---

## 7. Ranking and scorecard

### 7.1 Primary ranking statistic

Rank only candidates that pass all hard gates and risk constraints.

Primary ordering:
1. Higher **95% block-bootstrap lower confidence bound** of annualized net excess yield on all-in capital.
2. Lower 99% CVaR / expected shortfall and lower maximum drawdown.
3. Lower adverse-selection cost and less dependence on a single volatile week/regime.
4. Better hedge effectiveness after costs (for paired strategies).
5. Greater robust capacity / lower impact and less capital tied up.
6. Simpler implementation and fewer external failure points.

The 95% lower confidence bound should use date/block-aware resampling, not independent-swap assumptions, because market shocks and pool/perpetual observations are serially and cross-sectionally dependent. If the holdout cannot support an estimate, the candidate cannot be ranked as a validated yield opportunity.

### 7.2 Supporting quality score (0–100)

Use this fixed score only to prioritize research among hard-gate survivors and as a tie-breaker when primary net-yield evidence is statistically indistinguishable. Score each subcomponent on a within-peer-set 0–100 scale using frozen, robust transformations; do not compare unrelated protocols, chains or token-risk classes without normalization.

| Component | Weight | What earns a high score |
|---|---:|---|
| Net economic edge and stability | 35 | Positive after-cost net excess yield, strong lower confidence bound, consistent rolling blocks, low reliance on one outlier period |
| Tail risk and capital resilience | 20 | Lower CVaR/drawdown, safer out-of-range behavior, robust liquidation buffer, low stress losses |
| Fee quality / flow toxicity | 15 | Fees materially cover LVR and operating costs, favorable markouts/realized spread, limited toxic-flow concentration |
| Range and inventory robustness | 10 | High expected active time without extreme concentration, controlled one-sided inventory, low reposition churn |
| Hedge effectiveness | 10 | Measured reduction in portfolio tail risk and delta error after all hedge costs; no hidden overhedge |
| Capacity and LP competition | 5 | Low self-dilution, stable active depth, robust fee share, realistic execution capacity |
| Protocol / operational resilience | 5 | Verified code and hooks, source integrity, venue reconciliation, simple recovery and no single-point failure |

**Selection threshold:** a score of **70/100** is the initial research-priority threshold, not a profitability claim. A score above 70 can never rescue a failed hard gate, negative lower confidence bound, liquidation breach or unverified source. Freeze score definitions and weights before each evaluation; do not tune them to pick a favorite pool.

### 7.3 Peer groups

Score within meaningful peer sets:
- Same protocol/version and chain.
- Same or economically comparable token-risk class.
- Comparable stablecoin / volatile-asset orientation.
- Comparable fee/hook type.
- Comparable range width and size/capacity band.
- Same hedge type and perpetual venue risk class.

Do not rank a stablecoin pair directly against a volatile altcoin pair using raw APY. Report absolute metrics and peer-relative ranks together.

---

## 8. Portfolio allocation rules

Only after a strategy becomes QUALIFIED_FOR_FURTHER_RESEARCH may a separate capital-allocation study begin.

1. Size each candidate to a predeclared portfolio CVaR / drawdown budget, not by equal dollars or score alone.
2. Cluster common risks: same underlying token, correlated assets, same stablecoin, same chain/bridge, same perpetual venue, common oracle, same hook developer/admin, and shared collateral.
3. Apply concentration limits to each risk cluster, not just the number of pools.
4. Account for simultaneous pool depegs, cross-venue basis dislocation, chain congestion, exchange outage and funding shock.
5. Maintain independent CEX margin and DEX transaction buffers. Do not assume instant transferability.
6. Scale size against empirical depth, market impact and the position's own active-liquidity share. Recompute the net-yield curve at multiple sizes because larger LP capital dilutes fee share and larger hedges worsen fills.
7. Reject allocations whose marginal risk-adjusted net yield becomes non-positive or breaches a tail / liquidity constraint.
8. Keep capital unallocated when no candidate passes. A mandate to deploy is not a reason to lower standards.

No fixed number of pools or universal per-pool weight is specified without capital, chain, pair and correlation data. The correct cap is the stricter of the position capacity curve, portfolio risk budget, venue margin limit and operational recovery limit.

---

## 9. Research execution and AI decision governance

### 9.1 Deterministic research pipeline

1. Discover pools and candidate ranges.
2. Normalize exact identities and token/hook risk.
3. Validate finalized pool events, tick states and reference prices.
4. Build candidate position state and exact fee replay.
5. Calculate adverse selection, LVR diagnostics and LP competition.
6. Join perpetual prices, fills, funding and margin.
7. Evaluate unhedged, static hedge, threshold hedge, short grid overlay, and governed-grid alternatives.
8. Apply hard risk gates.
9. Produce net-yield lower confidence bound and 0–100 quality score.
10. Independently reproduce top-candidate accounting and red-team worst cases.
11. Publish qualified/watch/rejected outcomes and one bounded next experiment.

### 9.2 AI use

AI may:
- Summarize pool/contract documentation with source links and confidence.
- Detect abnormal fee/volume/liquidity bursts, event gaps, suspicious tokens and hook changes.
- Forecast volatility, range-exit probability, funding distributions and cross-venue basis with point-in-time features.
- Suggest candidate ranges or bounded hedge fractions for evaluation.
- Explain why a candidate score changed and generate adversarial scenarios.

AI may not:
- Invent or impute missing pool state, fills, prices, funding or fee records.
- Treat a subgraph/aggregator snapshot as definitive contract truth.
- Change hard gates, score weights, risk budgets or holdout boundaries after seeing outcomes.
- Set leverage, waive margin requirements, override stops, or submit live orders.
- Promote a candidate from narrative reasoning, generated code, or a high in-sample APY.

Use a separate evaluator and independent numerical replicator. Store data hashes, code and prompt versions, model identity, candidate inputs, action traces, score components, and reviewer decisions. Abstain to the deterministic baseline when data are stale, missing, out-of-distribution or conflicting.

---

## 10. Red-team requirements

Before any candidate can pass, explicitly test:

1. Fee APR illusion: high fees coincide with toxic flow and net LP loss.
2. Tick concentration illusion: current snapshot active liquidity does not represent the historical tick path.
3. Fee-share dilution: the proposed position or competing LPs materially alter realized fee share.
4. One-sided trend: price exits the range and stays out; fees stop while inventory becomes single-sided.
5. Short-grid wrong-way inventory: grid builds shorts as the LP needs fewer and closes shorts as the LP needs more.
6. Grid inventory accumulation: every short level fills during a one-way rally; model maximum position and margin.
7. Funding regime flip: negative funding turns a short from a carry receiver into a payer.
8. CEX/DEX basis shock: hedge price diverges from pool price and breaks hedge effectiveness.
9. Stablecoin depeg: pool numeraire and perp collateral lose parity.
10. Liquidation silo: the CEX position liquidates while DEX principal is locked or chain transactions are congested.
11. Bad passive fills: bar-touch logic fills orders that would not execute in queue.
12. Gas / MEV / revert: high congestion makes repositioning unprofitable or dangerous.
13. Contract/token privilege: an admin, hook or token implementation changes transfer/fee/accounting behavior.
14. Oracle / reference corruption: a manipulated or stale reference price corrupts LVR, risk and hedge calculations.
15. Event ordering / reorg: a missing, duplicated or reordered event creates false liquidity or fee accounting.
16. Model leakage: swap, mark, funding or state data enter a feature before they were available.
17. Multiple testing: many pools, ranges, hedge ratios and grid settings create a false winner.
18. Regime concentration: the entire result comes from one month, one asset or a single funding/volatility state.
19. Portfolio correlation: nominally many pools share the same token, stablecoin, chain or venue risk.
20. State divergence: accepted order is assumed filled, cancel is assumed successful, or on-chain and exchange inventory drift.
21. Capacity collapse: stress liquidity disappears and the exit/hedge becomes much more expensive.
22. Reward hacking: AI maximizes fee capture or grid churn while worsening tail loss, turnover or liquidation probability.

Any unexplained hard-limit breach, unreconciled ledger, source failure, incorrect sign, or independent replication failure blocks advancement.

---

## 11. Initial operating defaults and what is deliberately not hard-coded

| Decision | Initial rule |
|---|---|
| Discovery lookback | 30 days for discovery only; not enough to qualify |
| Exploratory history | At least 90 days |
| Ranked research history | At least 180 days of position-relevant event data |
| Stronger evidence | Prefer 365 days+ with chronological holdout |
| Candidate position identity | Pool + exact range + capital size + hedge/grid design |
| Hedge comparison | h = 0, 0.25, 0.50, 0.75, 1.00 |
| Position share guardrail | 5% of active liquidity is a provisional review trigger |
| Grid execution hurdle | Expected gross round-trip edge at least 2× all-in friction for initial screen |
| Score threshold | 70/100 to receive higher research priority only |
| Primary rank | 95% block-bootstrap lower bound of net excess yield / all-in capital |
| Main hedge | Inventory-aware deterministic partial delta hedge |
| Short grid role | Separate overlay or governor-constrained execution; never presumed hedge |
| Live deployment | Not authorized by this rulebook |

Not hard-coded globally:
- Minimum TVL or daily volume.
- Minimum token price, market capitalization, or token age.
- One universal volatility range.
- One universal hedge fraction.
- One universal leverage or grid count.
- A fixed number of pools or fixed capital weights.
- An automatic AI score-to-capital mapping.

Those quantities depend on capital, expected execution size, pool structure, token and venue risk, and the full cost/risk distribution. They must be derived from capacity and risk budgets or frozen as hypotheses before a test—not silently assumed.

---

## 12. Primary references and interpretation

1. **Uniswap Developers — Concentrated Liquidity:** explains range-specific liquidity, ticks and position behavior. Use to validate protocol mechanics; not as a yield forecast.  
   https://developers.uniswap.org/docs/get-started/concepts/liquidity-providers/concentrated-liquidity
2. **Uniswap Developers — Fees:** fees are earned by liquidity active at the time of a swap; v3/v4 fees accrue to positions and require position-specific accounting.  
   https://developers.uniswap.org/docs/get-started/concepts/fees
3. **Uniswap Developers — v3 Queries:** documents indexed pool, tick, swap, position and time-series entities. A subgraph is an index, not a substitute for reconciliation to finalized on-chain state.  
   https://developers.uniswap.org/docs/ecosystem/subgraphs/concepts/v3/queries
4. **Milionis, Moallemi, Roughgarden and Zhang — Automated Market Making and Loss-Versus-Rebalancing** (initial 2022, current version May 2024): formalizes adverse-selection cost from stale AMM quotes.  
   https://anthonyleezhang.github.io/pdfs/lvr.pdf
5. **Milionis, Adams and Wan — FLAIR: A Metric for Liquidity Provider Competitiveness in Automated Market Makers:** motivates measuring LP fee competitiveness separately from flow toxicity/LVR.  
   https://uniswap.org/flair.pdf
6. **MEXC Futures Grid Help:** documents short-grid behavior (more shorts on rises, closing shorts on falls), grid parameters and liquidation considerations. Treat as venue-specific documentation and re-verify before any implementation.  
   https://www.mexc.com/support/futures-trading/futures-grid
7. **Uniswap v4 Hooks:** custom pool behavior and dynamic fees require review of the exact hook implementation.  
   https://developers.uniswap.org/docs/protocols/v4/concepts/hooks

These references ground the mechanics and research design. They do not prove that any candidate pool or combined LP/perpetual/grid strategy is profitable.

---

## 13. Final decision

The preferred selection architecture is:

**Safety and data gates → exact position-level fee replay → LVR/markout and LP-competition analysis → full LP/perpetual portfolio accounting → direct partial-delta hedge benchmark → constrained short-grid overlay test → 95% lower-confidence-bound net-yield ranking → tail-risk allocation.**

The system should prefer:
- A lower-APR pool with stable, verifiable, non-toxic, adequately diversified fee flow and robust net yield over a high-APR pool whose fees are overwhelmed by LVR or range exits.
- A simple direct delta hedge over a short grid that cannot maintain the required inventory hedge.
- A smaller position with credible exit capacity over a larger apparent yield that dilutes its own fee share or cannot be unwound.
- No position when no candidate beats the frozen hurdle.

**Final status:** this is a systematic research decision rule set, not a validated trading strategy. No pool has been selected, no candidate score has been calculated, no market-data acquisition or backtest has been run, and no capital deployment is authorized.
