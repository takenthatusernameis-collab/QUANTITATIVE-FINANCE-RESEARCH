# Research-efficiency scorecard — 2026-12-19

**Overall internal process score: 7.5/10.** This is a reviewer-assigned operating assessment, not an external GitHub rank, performance claim or probability of discovering alpha. Global repository ranking is **NOT MEASURED** because no comparable peer set or common benchmark has been defined.

## Empirical learning throughput

The experiment registry currently contains **47 entries**: **46 completed tests** and **1 infeasible attempt**.

| Completed disposition | Count | Share |
|---|---:|---:|
| TEST_COMPLETED_ADVANCE | 7 | 15.2% |
| TEST_COMPLETED_INCONCLUSIVE | 20 | 43.5% |
| TEST_COMPLETED_REJECT | 19 | 41.3% |
| **Total completed** | **46** | **100.0%** |

The frozen rules produced a decisive advance-or-reject disposition in **56.5%** of completed tests; **43.5%** remained inconclusive. These are research dispositions, not a trading-strategy hit rate. An advance can be a forecast, descriptive event study or feasibility result and must not be interpreted as positive net trading alpha.

## Weighted process assessment

| Dimension | Score / 10 | Weight | Evidence-based interpretation |
|---|---:|---:|---|
| Research throughput and continuity | 9 | 20% | 47 registry entries across the current research cycle: 46 completed dispositions and one infeasible attempt; completed user-directed work is closed without creating a successor by default. |
| Data integrity and reuse | 9 | 20% | Recent work reuses the pinned MEXC archive, verifies archive and per-symbol candle hashes, and preserves the 1,167-member cohort, categories, quote/settlement denominations and ragged history. |
| Independent reproducibility | 8 | 20% | Recent experiments include materially separate standard-library/NumPy reproductions; no repository-wide reproduced-test denominator is yet maintained. |
| Preregistration and inference discipline | 8 | 15% | Outcome-specific freezes and explicit uncertainty rules are increasingly used; some earlier exploratory previews and non-estimable HC3 designs show remaining weaknesses. |
| Hypothesis diversity | 6 | 15% | The registry spans forecasting, event studies, portfolio tests and operational diagnostics, but many recent candidates still cluster around OHLCV, volatility and exchange metadata. |
| Conversion to validated strategy alpha | 2 | 10% | The current strategy-alpha board explicitly reports no validated/promotable trading alpha; forecast and descriptive advances are kept separate. |
| **Weighted total** | **7.5/10** | **100%** | **Strong research operations; no validated strategy alpha yet.** |

Formula: sum of each dimension score multiplied by its weight. Dimension scores are transparent reviewer judgments, not metrics derived from return data.

## What is working

- The factory completes empirical tests instead of treating literature review, code changes or task creation as research output.
- The same pinned MEXC archive is reused, with archive integrity, symbol identity and per-candle hashes checked in recent work.
- The 1,167-contract observed active cross-margin cohort, all available categories, quote/settlement denominations and ragged-history reasons are retained instead of silently shrinking the universe.
- Independent reproductions and pre-outcome freezes increasingly accompany completed experiments.
- Rejections and inconclusive findings remain visible, and the next agent receives explicit exclusions and a bounded task.

## Main bottlenecks and implemented process changes

1. **Too many inconclusive results.** Before outcome calculation, record model rank, leverage/influence, effective number of independent dates/contracts, missingness, dependence structure and an approximate detectable-effect / uncertainty assessment. Select inference consistent with the unit of dependence; do not fix a weak design after viewing outcomes.
2. **Mechanism-family crowding.** Each new candidate must identify its economic channel and nearest prior experiment. A new lookback, threshold, estimator or metadata proxy alone is not a new mechanism. Screen no more than three candidates and document why the selected mechanism is genuinely distinct.
3. **Forecast-to-alpha gap.** A forecast advance remains forecast-only. Strategy promotion requires a separate point-in-time signal, chronological out-of-sample portfolio, credible benchmark, full turnover, realistic fees/slippage/funding, leg attribution, concentration and date/block-aware uncertainty.
4. **Board drift.** The README, registry, human alpha board and machine boards now distinguish the latest overall repository experiment from the latest predictive-board entry. User-directed tracker issues #141 and #142 are completed; no new successor is implied by closure.

## Current evidence status

- Latest overall repository experiment: [MEXC Sortino spread matrix](experiments/20261218-sortino-spread-matrix/RESULTS.md), **TEST_COMPLETED_INCONCLUSIVE**; exploratory full-sample ranking, not validated alpha. The current RESULTS.md/RESULTS.json report best evidence-eligible lookback 2 / holding 267, geometric Sortino 3.404996, 1,800 realized position-days and zero exposure-guard exits. However, the registry and older handoff summaries still report lookback 201 / holding 328, Sortino 4.11018 and only seven invested days. This is a material lineage conflict, not a basis to choose whichever result looks better; issue #147 is auditing exact output lineage and independent reproduction.
- Latest predictive-board entry: [Cross-market typeLabel lead-lag](experiments/20261214-type-label-cross-market-lead-lag/RESULTS.md), **TEST_COMPLETED_REJECT**; forecast only.
- Realized strategy alpha: **NO VALIDATED OR PROMOTABLE TRADING ALPHA ESTABLISHED**.
- Source acceptance: **NOT_ESTABLISHED**.
- Historical-universe acceptance: **NOT_ESTABLISHED**.

## Canonical next task

[Issue #147](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/147) — [Sortino result-lineage audit](tasks/QFR-SORTINO-RESULTS-LINEAGE-AUDIT-2026-12-19.md). The task must reconcile current machine/human summaries to the exact primary and independent outputs without changing the experiment disposition. No schedule, cron or workflow automation changes are authorized by this scorecard.

Machine-readable companion: [RESEARCH_EFFICIENCY_SCORECARD.json](RESEARCH_EFFICIENCY_SCORECARD.json).


## Latest overall experiment — 2026-12-13

The latest experiment is [MEXC index-origin breadth → trailing RV30](experiments/20261213-index-origin-breadth-rv30/RESULTS.md), **TEST_COMPLETED_REJECT**. The distinct `indexOrigin` count coefficient was +0.175949 (HC3 95% CI [+0.116608,+0.235289]), opposite the frozen negative prediction. Independent pandas/statsmodels reproduction passed. This is a current-snapshot descriptive association only; no forecast, causal or trading-alpha claim.

## Canonical successor

[Issue #124](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/124) — [fresh MEXC hypothesis after index-origin breadth rejection](tasks/MEXC-NEXT-HYPOTHESIS-AFTER-INDEX-ORIGIN-BREADTH-REJECTION-2026-12-13.md). Source and historical-universe acceptance remain NOT_ESTABLISHED; no validated/promotable trading alpha is established.


Scorecard reconciliation after the 2026-12-13 index-origin breadth rejection: **37 entries**, **36 completed**, **1 infeasible**; dispositions are 6 ADVANCE, 15 INCONCLUSIVE and 15 REJECT. The advance/reject counts are process dispositions, not a trading hit rate.

## Latest overall experiment — 2026-12-14

The latest experiment is [MEXC idiosyncratic-volatility premium](experiments/20261214-idiosyncratic-volatility-premium/RESULTS.md), **TEST_COMPLETED_ADVANCE (forecast-only)**. Mean low-volatility rank IC +0.06538693; 95% seven-date block interval [+0.04623573,+0.08408392], above predeclared MDE +0.042. The conditional log-idiosyncratic-volatility coefficient is −0.00379480 (95% interval [−0.00599598,−0.00166279]); independent reproduction passed. This is not a portfolio backtest or trading alpha.

Registry reconciliation: **38 entries**, **37 completed**, **1 infeasible**; dispositions are 7 ADVANCE, 15 INCONCLUSIVE and 15 REJECT. These are research dispositions, not a trading hit rate. Source and historical-universe acceptance remain NOT_ESTABLISHED; no validated/promotable trading alpha is established.

## Canonical next task

[Issue #126](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/126) — [cost-aware long/short validation of the idiosyncratic-volatility premium](tasks/MEXC-IDIOSYNCRATIC-VOLATILITY-PREMIUM-PORTFOLIO-VALIDATION-2026-12-14.md). It must freeze the portfolio design before outcomes, test next-open execution with full turnover and realistic costs, keep settlement-compatible sleeves separate, include realized funding only when reconciled, independently reproduce, and update the canonical research state.


## Latest portfolio validation — 2026-12-14

The idiosyncratic-volatility low/high long-short test is **INCONCLUSIVE**: combined no-funding net mean −0.7876% per five-session block; 95% two-block interval [−1.6343%, +0.1207%]. The conditional independent accounting audit passed for frozen holdings, but full independent signal/rank reproduction and the offline validator remain outstanding. This result is not validated alpha. Canonical successor: issue #127.


## Latest overall experiment — 2026-12-14

The latest experiment is [lower-tail peer beta → five-session forward downside semivariance](experiments/20261214-lower-tail-peer-beta-forward-downside-semi/RESULTS.md), **TEST_COMPLETED_REJECT**. Baseline date-first QLIKE 5.80535324; augmented 281927.77703545; augmented-minus-baseline +281921.97168; 95% circular seven-date interval [+107.5904,+851113.9201]. The augmented loss is highly unstable and 99.77% is contributed by STRK_USDC. Independent standard-library/NumPy reproduction passed. This is forecast-only, not alpha. The model-ready sample was 404 symbols, all raw typeLabel 0.

Reconciled registry: **42 entries**, **41 completed**, **1 infeasible**; dispositions are 7 ADVANCE, 17 INCONCLUSIVE and 17 REJECT. Source and historical-universe acceptance remain NOT_ESTABLISHED; no validated/promotable trading alpha is established.

## Canonical successor

[Issue #130](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/130) — [real-checkout validator, #126 integration and fresh MEXC test](tasks/MEXC-NEXT-HYPOTHESIS-AFTER-LOWER-TAIL-PEER-BETA-REJECTION-2026-12-14.md). Issue #126 remains open because the exact validator has not yet been run in a genuine Git checkout.


## Latest overall experiment — 2026-12-16

The daily extreme-perpetual winners/losers event study is [TEST_COMPLETED_INCONCLUSIVE_DESCRIPTIVE](experiments/20261216-daily-extreme-perpetual-event-study/RESULTS.md): 2,162 dates, no significant winner-minus-loser spread at any horizon after 30-date block inference and Holm correction. The revised idiosyncratic-volatility portfolio validation is [TEST_COMPLETED_REJECT](experiments/20261214-idiosyncratic-volatility-premium/PORTFOLIO_RESULTS.md): no-funding net −0.933% per five-day block; 95% block interval [−1.409%, −0.426%]. Neither result establishes trading alpha.

The registry contains **46 entries**: **45 completed dispositions** (7 ADVANCE, 19 INCONCLUSIVE, 19 REJECT) and one infeasible attempt. The daily extreme-perpetual event and coverage ledgers are committed with SHA-256 checksums; the pure-Python independent raw-archive checker reproduced 2,162 events and 12,918 selected forward outcomes. The 13 focused tests, portfolio parity comparison and exact research-state validator passed in Actions run [49897702546](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/49896963482). Canonical handoff issue #139 is complete. Issue #140 was completed as NO_GO; see [decision report](tasks/ISSUE-140-NO-GO-2026-12-16.md). The user-directed descriptive tracker [issue #141](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/141) and durable-integration continuation [issue #142](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/142) are complete. The tracker is descriptive, not predictive alpha. Source/historical-universe acceptance remains NOT_ESTABLISHED; no validated/promotable alpha.


## Canonical state reconciliation — 2026-12-20

The registry contains **47 entries**: **46 completed** (7 ADVANCE, 20 INCONCLUSIVE, 19 REJECT) and one INFEASIBLE attempt. The reviewer-assigned process score remains 7.5/10; the rubric was not changed.

The latest overall experiment remains `20261218-sortino-spread-matrix`, **TEST_COMPLETED_INCONCLUSIVE**. The exact December 20 pinned-archive replay and independent reconstruction confirm lookback 2 / holding 267, geometric Sortino 3.4049960971124182, CAGR 0.5988510768270479, cumulative return 9.117672458944579, 1,800 realized position-days across seven scheduled blocks, zero exposure-guard exits, and maximum observed gross/current-NAV exposure 1.2399579584407139. The earlier 201/328 exposure-guard result is superseded and retained as historical evidence only. Full-sample selection across 133,956 configurations has no pristine OOS and excludes execution costs/funding/margin/liquidation; no validated trading alpha is established.

The primary/independent replay passed [Actions run 50665764778](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50665764778). The full offline state validator passed [run 50666570615](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50666570615).

Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.

## Canonical successor

[Issue #154](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/154) — [conditional Sortino walk-forward retry](tasks/QFR-SORTINO-WALK-FORWARD-CONDITIONAL-RETRY-2026-12-20.md). This task is parked until an already-authorized pinned archive contains at least 1,830 consecutive daily observations and passes exact cohort/member-hash coverage checks. No new MEXC requests are authorized.
