# Next task — MEXC category/quote-group trading-activity concentration and forward volatility

**Task ID:** MEXC-CATEGORY-QUOTE-GROUP-ACTIVITY-CONCENTRATION-FORWARD-RV-2026-12-11  
**Status:** READY FOR NEXT AGENT  
**Priority:** HIGH — mandatory new empirical test  
**Difficulty/timebox:** MEDIUM; maximum 4 substantive cycles or 5 calendar days  
**Mode:** exact existing MEXC Futures archive only; no new market-data requests

## Reconcile first
Read current README, latest main, experiment inventory, alpha leaderboard and frozen exclusions. Do not tune/reopen cross-asset lagged-return diffusion (rejected 2026-12-11), HAR-RV multi-horizon volatility memory (inconclusive), turnover surprise → forward RV (forecast-only advance; no cosmetic volume-surprise variants), or any other frozen prior mechanism.

## Hypothesis
Test whether cross-sectional concentration of traded notional within explicit MEXC asset-category × quote-currency groups predicts next-five-session group realized variance beyond a trailing group-variance baseline.

Mechanism: activity concentrated in fewer instruments within a comparable category/quote-denomination group may indicate fragility to common shocks. This is a cross-sectional allocation/concentration mechanism, not a per-symbol turnover-surprise signal.

Prediction: higher within-group daily notional HHI predicts higher subsequent realized variance after controlling for trailing 20-session group realized variance.

## Data and scope
- Only existing run 48133793141 / artifact 16212166674; SHA-256 eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de.
- Exact Trend Quality eligibility: futureType==1, positionOpenType in {2,3}, state==0, apiAllowed is not False, non-empty symbol.
- Preserve all 1,167 eligible contracts and all categories/quote/settlement denominations in the universe ledger.
- Calculate concentration only within same explicit metadata category and same quoteCoin; never sum unlike denominations. Groups below 10 active observations on a date are not model-ready for that date, not removed from universe membership.
- Use candle amount as reported in its quote denomination; do not convert currencies or imply USD comparability.
- No funding predictor.

## Freeze before outcomes
Record sample, information cut-off, HHI definition, group rule, target aggregation, baseline, primary metric, missingness, group readiness, category coverage and block-bootstrap method before outcome calculation.

Suggested design:
- Daily share s(i,t)=amount(i,t)/sum_j(amount(j,t)) within category × quote group.
- HHI=sum_i s(i,t)^2; predeclare any group-size normalization.
- Target: next-five-session group mean member squared close-to-close log returns, requiring five consecutive returns and a predeclared minimum member count.
- Baseline: trailing-20-session group mean realized variance, estimated on training only.
- Augmented: baseline plus lagged HHI.
- Chronological train/OOS split; purge overlapping forward targets at boundary.
- Date/group-first QLIKE or MSE with block-aware uncertainty; choose one primary metric.

## Required work
1. Compare at most two genuinely distinct formulations; score six 0–2 priority components and explain selection.
2. Check group sizes/readiness across all categories and quote denominations without inspecting future targets.
3. Freeze the design before target calculation; mark the in-session freeze exploratory, not confirmatory.
4. Execute the smallest useful chronological OOS test against baseline.
5. Independently reproduce from the exact pinned archive, verifying ZIP SHA/CRC and deterministic outputs.
6. Report all-category input coverage and model-ready coverage separately.
7. Update predictive-mechanism leaderboard only if forecast-only; never add forecast results to realized strategy alpha.
8. Update candidate-priority ranking, experiment inventory/README and timestamped report. Keep prior rejected/inconclusive results visible.
9. Prepare one successor only after actual test and reproduction.

## Boundaries
Disposition must be TEST_COMPLETED_ADVANCE, TEST_COMPLETED_REJECT or TEST_COMPLETED_INCONCLUSIVE. Forecast-only is never trading alpha. State explicitly if no validated/promotable trading alpha exists. No new MEXC/other-venue requests, workflows/dispatches/edits, future capture, paper/mock trading, live trading, capital deployment, credentials, schedule/cron or external automation changes. Do not access protected separate 256-panel indices 584–730. Keep source and historical-universe acceptance NOT_ESTABLISHED.
