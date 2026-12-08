# Next-agent task — full-universe systematic long/short pair research

**Task ID:** `MEXC-ALL-PAIRS-SYSTEMATIC-LONG-SHORT-OOS-2026-12-08`  
**Priority:** HIGH — implements the repository's new soft pair-research preference  
**Difficulty:** HIGH  
**Prerequisite:** First reconcile and finish issue #51 (cross-sectional dispersion / forward market RV3). Do not run this task until its evidence is committed and the current `main` state is reconciled.  
**Input cohort:** `data/mexc/strategy_inputs/20261207-data-eligible-crypto-usdt-perps/`

## Objective

Investigate whether systematic MEXC long/short pairs can deliver robust, net-of-cost improvement over their individual legs and credible non-pair baselines when pairs are formed from the complete viable dataset asset cohort.

This task operationalizes a **soft preference**, not a requirement to construct pairs. A pair receives priority only when the evidence supports the pairing; a stronger validated standalone strategy remains preferred to a weak or forced pair.

## Reconciliation and fixed boundaries

1. Read the current README, `research/PAIR_CONSTRUCTION_POLICY.md`, the prior BTC/ETH pilot and all relevant pair/relative-strength/cointegration experiments.
2. Fetch the exact latest `main` HEAD. The task creation SHA is only a reference.
3. Reuse the committed hash-verifying 256-symbol cohort and candle/funding panels. Verify the source-manifest SHA-256 `f481853abf61364959b835c7ea42c8d69760b1f1b5d137e2ee532b7088ce7c5f` and candle-panel SHA-256 `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24`.
4. The 256 symbols are a pinned current-catalogue survivor cohort, not a historically accepted MEXC universe. No claim may generalize beyond this cohort and observed history.
5. No new market-data requests, other-venue substitution, cohort reselection, future-data capture, paper/mock trading, portfolio simulation beyond historical backtesting, live trading, credentials, or external ChatGPT/app schedule changes.
6. If the dispersion study or another newly committed result materially overlaps a proposed pair signal, record the overlap and avoid duplicative variants.

## Research design

### Universe and pair enumeration

- Use every unordered pair among the 256 cohort assets (32,640 possible pairs) for which both price histories align and all prespecified data-quality checks pass.
- Do not use a familiar-asset list, market-cap top-N, volume top-N or outcome-derived prefilter.
- Preserve deterministic pair identifiers and report total possible pairs, data-eligible pairs, excluded pairs and reason-level exclusions.
- Any staged computation reduction must be deterministic and performance-independent, preserve pair coverage accounting and be justified before viewing pair strategy outcomes.
- Pair membership is frozen for each evaluation block using only information available in its training/development block.

### Candidate rule families

Preregister exactly these two distinct candidate families; do not add a third family or tune arbitrary grids after outcome inspection.

1. **Relative-strength pair:** calculate each leg's trailing 50-day close-to-close log momentum using only completed bars. At each five-day rebalance, long the stronger leg and short the weaker leg; execute at the next daily open. Use equal absolute dollar notionals at entry, and report that this is dollar-neutral rather than beta-neutral. Compare with long-only stronger leg, short-only weaker leg, and a matched gross-exposure baseline.
2. **Cointegration / residual mean-reversion pair:** use a 120-day rolling development window to estimate the hedge ratio and residual distribution from past observations only. The frozen entry/exit rule is residual z-score beyond +/-2.0 for entry, convergence inside +/-0.5 for exit, and a 20-day maximum holding period. Re-estimation is allowed only at the fixed rebalance boundary using trailing observations. Validate residual/hedge-ratio stability and fail closed on invalid or non-stationary estimation windows. Compare with both standalone legs and a no-signal baseline.

For each family, test both pair directions only where direction is part of the frozen rule. Do not select direction using the holdout. State the economic rationale and expected failure mode.

### Chronology and selection control

- Use a chronological 60% development / 20% validation / 20% final holdout split, with exact UTC boundaries recorded before calculating strategy outcomes.
- Use only development data to estimate pair relationships, rank candidates, choose any candidate basket, and set all model state.
- Freeze pair identities, weights, rules and parameters before validation. Validation may reject candidates but must not be used to tune parameters.
- Freeze the final candidate set before the holdout. Evaluate the final holdout once, with no pair substitution, parameter adjustment or post-hoc subgroup selection.
- Flatten positions at split boundaries; do not carry P&L or open positions across evaluation partitions. Respect feature warm-up and purge overlapping target/holding intervals around boundaries.
- Because 32,640 pairs and two rule families create a large multiple-testing burden, report the number of tested hypotheses and apply appropriate multiplicity controls (e.g. false-discovery control plus a deflated-Sharpe or block-bootstrap assessment). Explain dependence among pairs and why the chosen correction is defensible.
- The panel has prior repository exposure. Even an untouched pair-specific holdout must be described as hypothesis-specific exploratory validation, not pristine independent market history.

### Costs, exposure and feasibility

- Use the repository's MEXC product and instrument rules. Include both legs' fees, turnover, assumed slippage sensitivity (0, 2.5, 5 and 10 bps per side), and realized funding cash flows only where the committed funding data supports them.
- Funding publication/availability time is unknown. Do not use funding as a predictive feature. Do not assume missing historical funding is zero; separate price-only results from funding-observed results and do not call a candidate fully net-of-cost where funding is unavailable.
- Report pair short/long exposures, gross/net exposure, hedge-ratio drift, realized beta/factor exposure where estimable, funding asymmetry, turnover, drawdown and tail loss. Equal-dollar legs do not prove market neutrality.
- Disclose that order-book depth, market impact, historical fee schedules, margin and liquidation mechanics are not fully available in this daily panel. Apply conservative bounds where defensible; otherwise mark implementability unresolved rather than claiming a tradable edge.
- No live or prospective simulated positions. All P&L is a historical backtest under explicit assumptions.

## Promotion logic

A pair is a research candidate only if it:
- passes the data and instrument-identity gates for both legs;
- has a frozen, reproducible mechanism and valid chronology;
- improves on both legs and the relevant baseline on validation, after the stated costs;
- remains stable across reasonable cost scenarios and subperiods;
- has acceptable pair/portfolio concentration and residual exposure;
- survives the declared multiple-testing adjustment.

Only candidates meeting the predeclared validation gate may enter the frozen holdout set. Holdout results determine whether the candidate is **validated for further research**, not deployed. A failed pair is not rescued by changing its direction, hedge ratio, threshold or sample after seeing holdout results.

If no pair passes, report that honestly and retain standalone strategies as preferred where evidence supports them. Do not weaken the gates to produce a positive pair.

## Deliverables

- A concise preregistration with exact dates, pair enumeration, candidate rules, validation gates, costs and multiplicity treatment.
- Deterministic implementation and focused tests for timing, pair identity, complete-universe enumeration, split isolation, hedge-ratio fitting, entry/exit logic, costs, missing funding and reproducibility.
- Machine-readable pair-level development/validation/holdout results, rejected-pair reason counts and a human-readable research report.
- Independent byte-for-byte regeneration and final-HEAD verification.
- Update `research/PAIR_CONSTRUCTION_POLICY.md` only if a durable clarification is justified; do not turn it into a diary.

## Interpretation

This is research prioritization and historical backtesting only. Do not recommend deployment, imply guaranteed performance, or claim a complete historical MEXC universe. The outcome may be that no long/short pair is sufficiently robust; that is a valid result.

## Handoff

Report the exact audited commit, CI run, verified input hashes, pair counts, candidates surviving each stage, multiplicity correction, OOS metrics versus both legs/baselines, cost sensitivity, exposure/stability diagnostics, funding limitations, and whether the soft pair preference was earned or whether standalone research remains preferable. Prepare the next distinct research task without automatically starting it.
