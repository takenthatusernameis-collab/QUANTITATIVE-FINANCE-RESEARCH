# Research preference: evidence-qualified long/short pairs

**Status:** Soft research-selection preference, not a mandatory strategy architecture.

## Purpose

When deciding which systematic research candidate to investigate or advance, prefer constructing and deeply testing long/short pairs from the complete viable MEXC asset-data universe when there is a defensible economic or statistical reason to pair the assets. The preference is earned by evidence; it must never be used to manufacture a short leg, suppress a stronger standalone strategy, or imply that a pair is validated before it passes the applicable evidence gates.

This policy guides research prioritization and comparison. It does not create a trading mandate, deployment permission, paper-simulation requirement, or automatic portfolio construction rule.

## Universe and eligibility

1. Use MEXC as the sole authority for instrument identity, product type, listing state, price/funding observations and exchange-native market data.
2. Start from the complete set of assets that satisfy the frozen study's necessary data conditions. Apply only prespecified, performance-independent exclusions justified by instrument identity, data coverage/quality, tradability, legal constraints or economic comparability. Quantify all exclusions and retain reason-level coverage.
3. Do not cap the universe to familiar assets or an arbitrary top-N for convenience. If full pair enumeration is computationally infeasible, use a documented, deterministic, performance-independent staged search and quantify the coverage lost. Do not use the test-period outcome to shortlist pairs.
4. Distinguish current-catalogue survivor cohorts from accepted point-in-time historical universes. Pair results inherit the limitations of their constituent histories and cannot be generalized beyond the evidence-supported cohort.
5. A pair requires two correctly identified, concurrently eligible instruments with enough aligned history. Similar tickers do not establish economic identity or comparability.

## Candidate generation

Consider distinct, preregistered mechanisms rather than only correlation screens or cosmetic parameter variants. Examples include:

- Relative-strength / cross-sectional momentum: long the stronger asset and short the weaker asset under a frozen ranking rule.
- Cointegration or equilibrium-spread models: estimate hedge ratios and spread behavior using development data only; test stability and re-estimate only according to a frozen walk-forward rule.
- Residual mean reversion: model a pair's residual or spread deviation and test whether convergence is repeatable after costs, not merely whether prices are correlated.
- Factor-, sector- or market-neutral pair construction: use an economically defensible common exposure model and measure residual neutrality.
- Lead/lag and conditional relationships: only where timestamp alignment and predictor availability are established.
- Regime-conditional pair rules: admit only when regime labels are information-time safe and the conditioning rule is fixed before evaluation.

Pair formation must be symmetric or directionally justified in advance. Test both long-A/short-B and long-B/short-A only when that comparison is part of the preregistered candidate set. Avoid data-mined pair identities, hedge ratios, entry thresholds, holding periods or stop rules.

## Backtest and validation requirements

For a pair to receive a positive preference, the evidence should support all relevant items below:

- **Point-in-time integrity:** both instruments are eligible at the simulated decision time; features use only then-available data; no survivorship, look-ahead, target leakage or future constituent selection.
- **Chronological validation:** separate model development from later validation. Use walk-forward evaluation and purge/embargo overlapping labels when appropriate. Keep the final holdout untouched by pair selection, parameter choice and reporting decisions. If a truly independent holdout is unavailable, label the result exploratory and do not call it validated.
- **Pair-specific controls:** compare the pair against both legs separately, a credible market/beta baseline, and a simple non-pair alternative. Report whether pairing adds value beyond simply holding the stronger leg or shorting the weaker leg.
- **Economic neutrality:** state whether the pair is dollar-neutral, beta-neutral, volatility-neutral or factor-neutral. Measure residual exposures and their drift; do not treat equal dollars as proof of market neutrality.
- **Realistic costs:** include both legs' fees, spread, slippage, order-book depth, market impact, turnover, funding/financing, borrow or short availability where relevant, minimum sizes, leverage, margin and liquidation constraints. Use measured or defensibly bounded inputs; disclose uncertainty. If a required cost or shortability input is unavailable, narrow the claim or mark implementation feasibility unresolved.
- **Robustness:** examine parameter sensitivity, subperiods/regimes, structural breaks, hedge-ratio stability, pair correlation/cointegration decay, drawdowns, tail losses, turnover, concentration and capacity. Correct for multiple testing when many pairs or model variants are searched; consider Deflated Sharpe, Reality Check/SPA, block bootstrap or another method proportionate to the search.
- **Reproducibility:** pin source/data/code/config hashes, pair identity, experiment ID, decision and execution timing, exclusions, seeds and all results including failed candidates.

A high in-sample Sharpe, high correlation, a single cointegration p-value, or a favorable short recent window is not sufficient. Statistical association is not a tradable edge.

## Soft preference and decision rule

Use the following evidence-aware ordering when selecting research priorities:

1. Prefer a long/short pair when the pair itself demonstrates stable, net-of-cost improvement over relevant single-leg and baseline alternatives on the validation evidence, with acceptable residual exposures and implementability.
2. Prefer a pair candidate for further study (not deployment) when its mechanism is plausible and the development evidence is promising, but validation or cost evidence remains incomplete. State exactly what is missing.
3. Prefer a validated standalone strategy when pairing degrades performance, increases fragility/costs, creates unmanageable exposure, or lacks a defensible second leg.
4. Reject or park both pair and standalone candidates when evidence is weak, data is insufficient, the result is unstable, or required constraints cannot be established.

The preference is deliberately soft: no numerical score, mandatory pair quota, forced hedge, or fixed pair-count is imposed. Researchers should record why pairing was or was not favored for a candidate. Negative and inconclusive pair tests remain useful evidence.

## Operating boundaries

- Historical backtests and appropriate OOS validation only. Do not build forward paper portfolios, prospective mock trades, live position ledgers or strategy-decision loops for this policy.
- No live orders, capital deployment, broker/account APIs, credential creation or changes to external ChatGPT/app schedules.
- Keep the existing MEXC-only venue constraint and all README scientific-integrity and cybersecurity rules.
- This policy does not relax source acceptance, universe acceptance, data-quality, cost, legal or validation gates.

## Agent checklist

Before advancing a pair, answer: Why these two assets? Why this direction? What data made each eligible? What exact model/rule was frozen? What is the development/validation/holdout boundary? What costs and shortability assumptions apply? What are the paired and single-leg comparators? Does the pair add robust net value out of sample? What evidence would falsify the pairing rationale?
