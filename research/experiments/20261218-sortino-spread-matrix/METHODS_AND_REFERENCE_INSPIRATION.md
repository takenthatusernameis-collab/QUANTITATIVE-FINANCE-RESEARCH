# Research method, agentic-finance references, and safety boundary

## What was borrowed from public institutional-style research practice

This experiment applies a small set of broadly used, non-proprietary quantitative-research controls: frozen economic rules; explicit signal and execution timestamps; point-in-time historical inputs; complete parameter enumeration; source-file hashes; deterministic portfolio accounting; risk/exposure reporting; a raw leaderboard separated from a minimum-evidence leaderboard; an independent implementation; and a machine-readable audit of results. It does not claim to reconstruct any financial institution's confidential process, models, data, or systems.

The user asked for inspiration from frontier agentic-finance research. The following public work was reviewed as methodological context only:

1. **FinanceHarness (2026)** — https://arxiv.org/abs/2607.27853. This work argues that finance-oriented agent evaluation needs reproducible tasks, verifiable evidence, explicit operational constraints, and expert review rather than relying on fluent narrative alone. Applied here as hash-pinned input data, deterministic tests, independent arithmetic reproduction, and explicit status labels.
2. **Hard to Fool: A Bounded LLM Research Loop for Quantitative Finance (2026)** — https://arxiv.org/abs/2611.06607. Its public proposal motivates bounded research loops, immutable data, deterministic evaluators, explicit experiment records, and a high bar for accepting discovered effects. Applied here as a fixed implementation contract, full trial retention, a deterministic evaluator, and an inconclusive rather than promotional conclusion.
3. **QuantModelBench (2026)** — https://arxiv.org/abs/2612.22068. This benchmark reports meaningful gaps between agent-generated financial workflows and simpler baselines, including errors in execution constraints and reproducibility. Applied here as a reason to compare an independently written scalar simulator against the primary implementation and to verify the generated files, ranks, and equity math instead of trusting an agent-produced report.
4. **Deflated Sharpe Ratio (Bailey and López de Prado)** — https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2460551. The paper motivates accounting for selection bias and multiple trials. This experiment enumerates 133,956 parameter combinations but does not calculate a Deflated Sharpe Ratio; the report therefore explicitly states that the selected maximum is in-sample and vulnerable to multiple testing.
5. **Probability of Backtest Overfitting (Bailey et al.)** — https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2326253. This motivates evaluating selection stability rather than assuming an in-sample winner persists. PBO/CSCV was not run here, so no such robustness claim is made.

## Existing repository quant-research reference library

The repository already vendors 49 static ML4T quantitative-research skill documents from https://github.com/ml4t/skills, with the upstream Apache-2.0 license and NOTICE retained. Its local index documents the security screening: no upstream scripts, executables, installers, workflows, credentials, or agent-autonomy tools were imported; selected material is static documentation only and remains untrusted reference text. The relevant general ideas are risk metrics, inverse-volatility position sizing, experiment registries, walk-forward validation, and backtest-selection controls. No upstream code was copied into this experiment.

## MEXC contract mechanics

The inverse-contract accounting convention follows MEXC's public calculation guide: https://www.mexc.com/support/article/mexc-futures-calculation-guide-312060306409668608. The guide expresses coin-margined inverse P&L in the settlement coin; converting the amount at the exit mark gives the quote-normalized price-ratio P&L used here. That conversion does not model collateral FX spreads, margin tiers, or liquidation mechanics. The experiment excludes funding and costs and clearly labels those omissions.

## Safety, licensing, and boundaries

- Only a pre-existing, hash-pinned public MEXC acquisition artifact was used. No new exchange requests were made.
- No account endpoint, credential, secret, trading/order endpoint, capital, transfer, live strategy, paper-trading loop, or private market data was used.
- No proxy, VPN, IP rotation, alternate identity, or access-control workaround was used.
- No confidential or proprietary institutional material was accessed or reproduced.
- Public papers and documentation were read as references; no protected text, proprietary implementation, or upstream executable code was copied.
- This is a research-only historical backtest. The findings do not establish profitability after costs or execution feasibility.
