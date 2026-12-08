# Next-agent continuation — pair research, development/validation only

**Task ID:** `MEXC-PAIR-RESEARCH-REMEDIATION-2026-12-08`  
**Parent task:** issue #52 — `MEXC-ALL-PAIRS-SYSTEMATIC-LONG-SHORT-OOS-2026-12-08`  
**Priority:** HIGH  
**Status:** PREPARED — NOT STARTED  
**Input:** the exact 256-contract MEXC cohort and panels already committed under `data/mexc/strategy_inputs/20261207-data-eligible-crypto-usdt-perps/`.

## Required first actions

1. Reconcile the exact latest `main` HEAD; do not assume the previous agent's checkpoint SHA is still current.
2. Read the README, `research/PAIR_CONSTRUCTION_POLICY.md`, the parent task, the prior BTC/ETH pilot, the December 8 dispersion report, and `research/reports/2026-12-08-pair-research-continuation-checkpoint.md`.
3. Verify source-manifest SHA-256 `f481853abf61364959b835c7ea42c8d69760b1f1b5d137e2ee532b7088ce7c5f` and candle-panel SHA-256 `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24`.
4. Preserve the 256-symbol current-catalogue survivor-cohort limitation. Do not claim a historically representative MEXC universe.
5. Keep parent issue #52 open until its deliverables are complete or it is honestly closed as INCONCLUSIVE.

## Critical holdout restriction

The nominal 20% final holdout was exposed by an earlier exploratory pass that computed and displayed results from a signal applied at the same open as its completed-close signal. That timing was look-ahead. A corrected pass shifted execution one open later, but the holdout's untouched status cannot be restored.

**Do not use the nominal final holdout for selection, tuning, candidate promotion, or confirmatory reporting.** Mark it `COMPROMISED — EXPLORATORY ONLY`. No confirmatory result can be claimed from it. The current task can be completed only as a development/validation exploratory study; a future confirmatory test requires genuinely new observations under a separately identified experiment and a separately authorized data-acquisition decision.

## Required work

### A. Reproducible universe/pair accounting
- Enumerate all 32,640 unordered pairs from the exact 256 symbols.
- Preserve deterministic pair IDs and report pair eligibility, exclusions and reasons.
- Do not use a familiar-asset list, market-cap/volume top-N, or performance-based prefilter.
- Validate aligned bars and pair-level availability without silently dropping records.

### B. Relative-strength family
- Use trailing 50-day close-to-close log momentum.
- Rebalance every five sessions.
- Signal is formed only from completed close t; execute no earlier than open t+1.
- Equal-dollar long stronger / short weaker. Label dollar-neutral at entry only, not beta-neutral.
- Compare pair against both single legs, the stronger-leg long-only comparator, weaker-leg short-only comparator and matched gross-exposure baseline.
- Include both legs' fees and turnover. Report 0, 2.5, 5 and 10 bps per-side slippage scenarios.
- Use only development for ranking and validation for rejection. Do not inspect or report compromised holdout values.

### C. Cointegration/residual family
- Keep the 120-day rolling hedge-ratio/residual specification from the parent task.
- Estimate only from trailing information available at each decision point.
- Fail closed on invalid estimates and non-stationary/stability failures; document the exact test and thresholds before calculating strategy outcomes.
- Apply entry z-score ±2, exit inside ±0.5 and 20-session maximum holding period exactly as frozen.
- Do not substitute a single development-fitted hedge ratio for the required rolling specification and call it complete.
- Compare against both standalone legs and a no-signal baseline.

### D. Statistical controls
- Separate development and validation chronologically using the parent task's 60/20 split; record exact UTC boundaries and purge warm-up/holding overlaps.
- Report all 32,640 tested pairs and both rule families.
- Correct for pairwise multiple testing. The preliminary 1,460 Engle–Granger BH discoveries at q=0.05 are a screen only; explain dependence and common-factor limitations.
- Do not promote a candidate merely because its development return is high or its validation return is positive.
- Treat validation as exploratory because the panel and hypotheses have prior repository exposure.

### E. Costs, funding and exposure
- Separate price-only from funding-observed windows. Funding availability time is unknown; never use funding as a predictor and never assume missing funding is zero.
- Report both legs' turnover, gross/net exposure, hedge-ratio drift, beta/factor exposure where estimable, funding asymmetry, drawdown and tail losses.
- Disclose missing order-book depth, market impact, historical fee schedule, margin and liquidation evidence. If implementability is unresolved, say so.

### F. Engineering
- Implement deterministic source and focused tests for pair enumeration, timing, split isolation, rolling hedge estimation, residual stationarity/stability gates, position sizing, costs, missing funding and reproducibility.
- Independently regenerate every committed result byte-for-byte.
- Run the appropriate deterministic CI against the actual result commit and verify the final `main` HEAD.
- Do not create a new workflow solely for this task if a local deterministic script/test path suffices. Do not invent an issue-comment dispatch command or bypass an existing owner-only authorization bridge.

## Completion rule

If the development/validation evidence cannot support a candidate under the frozen rules, close parent issue #52 as `INCONCLUSIVE` with a clear explanation. Do not claim that a pair was validated. Prepare a future confirmatory task only if a candidate survives and only for a new, genuinely future observation block. Keep source acceptance and historical-universe acceptance `NOT_ESTABLISHED`.

## Prohibited actions

No new MEXC market-data requests, other-venue substitutions, cohort reselection, future-data capture, paper/mock trading, live trading, capital deployment, credentials, or external ChatGPT/app schedule changes.
