# Next task — mandatory new MEXC hypothesis test after turnover-surprise forecast

**Task ID:** MEXC-NEXT-HYPOTHESIS-AFTER-VOLUME-SURPRISE-2026-12-10  
**Status:** READY FOR NEXT AGENT  
**Priority:** HIGH — mandatory empirical test in the next session  
**Difficulty:** MEDIUM  
**Timebox:** maximum 4 substantive cycles or 5 calendar days from exact UTC start, whichever expires first  
**Mode:** existing repository data only; no new MEXC market-data requests

## Mandatory session minimum

Execute at least one genuinely new, falsifiable quantitative-finance hypothesis test during the next session. A candidate list, literature review, data-frontier audit, preregistration, code change, source probe or successor task does not satisfy this requirement. The test must compute an empirical result against a credible predeclared baseline and finish as TEST_COMPLETED_ADVANCE, TEST_COMPLETED_REJECT or TEST_COMPLETED_INCONCLUSIVE.

If the first candidate cannot be tested with available data, choose another distinct mechanism that can. Source or historical-universe acceptance being NOT_ESTABLISHED is not a reason to omit the test; use an explicitly caveated fixed-cohort design where necessary.

## Current evidence to reconcile

The completed turnover-surprise → five-day forward realized-variance experiment is at:
- Results: research/experiments/20261210-volume-surprise-forward-rv/RESULTS.md
- Machine-readable results: research/experiments/20261210-volume-surprise-forward-rv/results.json
- Reproduction: research/experiments/20261210-volume-surprise-forward-rv/analyze.py
- Frozen plan: research/experiments/20261210-volume-surprise-forward-rv/PLAN.md

Its disposition is TEST_COMPLETED_ADVANCE. It found 101 model-ready instruments, 14,241 paired OOS observations over 141 decision dates, and a mean date-level QLIKE reduction of 0.016155; the four-date moving-block 95% interval for augmented-minus-baseline loss was approximately [-0.024041, -0.008359]. This is a forecast diagnostic, not a trading strategy or causal claim.

Do not reopen or cosmetically vary this turnover-surprise hypothesis. Do not repeat any prior tested mechanism or alter lookbacks, thresholds, horizons, model form, date grid, asset subset or cost assumptions to manufacture a new identity.

## Data and scope

Prefer the committed all-category MEXC cross-margin panel:
data/mexc/research_universes/20261208-active-cross-margin-all-categories/

Its manifest records 1,167 active cross-margin perpetuals across 776 crypto, 162 equity, 22 commodity, 6 FX and 201 unclassified labels. The panel has 619,271 candle rows and 1,808,234 funding settlement rows. It is a current-catalogue snapshot, not an accepted point-in-time historical universe. Source acceptance, catalogue exhaustiveness and historical-universe acceptance remain NOT_ESTABLISHED.

Do not impose a crypto-only, USDT-only, familiar-assets-only or arbitrary top-N filter. Keep category, quote/settlement, source availability, history readiness and model eligibility separate. If the hypothesis is cross-sectional, preserve the complete eligible set and quantify model-specific readiness. Funding settlement time is not publication/availability time; do not use funding as a predictor without independent point-in-time evidence.

The separate pinned 256-contract cohort is also available, but its protected candle indices 584–730 must not be accessed, summarized, used for feature/target construction or used for selection. Prefer the broader panel when it supports the hypothesis. Do not use any new MEXC or alternate-venue market data.

## Required workflow

1. Reconcile current main HEAD, README, open issues, completed experiment inventory and the turnover-surprise result before choosing a candidate.
2. Identify at most two materially distinct economic mechanisms, review primary literature and prior repository results, then select one that is testable with already-committed data.
3. Before evaluating candidate outcomes, freeze the economic mechanism, directional prediction, predictor/target/horizon, exact sample and information cutoff, cohort, baseline, primary metric, missing-data/cost treatment and proportionate uncertainty procedure.
4. Execute the test and report sample counts, effect size, baseline comparison, uncertainty, data exclusions, timestamp/leakage checks and cohort limitations.
5. Independently reproduce the primary result from the committed inputs. Keep the implementation and result artifacts small and deterministic.
6. Only after the empirical test is complete, optionally assess no more than four MEXC data-frontier families: instrument lifecycle history; open-interest/liquidation/positioning; aggressor-side trades/order-book depth; funding publication and schedule metadata. Verify historical retention, exact fields, pagination, product/category coverage, timestamp semantics and practical access from authoritative evidence. Do not acquire data in this task.
7. Update README and the hypothesis registry with the actual test disposition. Close this task only after results and reproducibility evidence are committed to main.

## Prior mechanisms that must not be repeated

At minimum, exclude: pair/relative-value screens; cross-sectional momentum; daily reversal; Daily MAX; low-volatility/BAB; Amihud/illiquidity; salience; close-location pressure; volatility compression; cohort breadth; cross-sectional dispersion; downside-shock/forward-volatility; leave-one-out peer-volatility forecasting; OHLC range-information forecasting; price-pressure-to-future-funding; turnover-surprise-to-forward-RV; and cosmetic variants of any of these. Reconcile newer entries in the current registry before selecting.

## Boundaries

No new MEXC or other-venue market-data requests, workflows, workflow dispatches/edits, future-data capture, paper/mock trading, live orders, capital deployment, credentials, schedule/cron changes, wake-up app/prompt changes or external automation changes. Do not modify the existing scheduled automation. No protected 256-panel indices 584–730.

The next session must execute a new empirical hypothesis test even if all optional data-frontier work is skipped.
