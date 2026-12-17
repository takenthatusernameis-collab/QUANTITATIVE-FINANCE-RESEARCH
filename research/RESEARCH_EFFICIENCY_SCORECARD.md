# Research-efficiency scorecard — 2026-12-17

**Overall internal process score: 7.5/10.** This is a reviewer-assigned operating assessment, not an external GitHub rank, performance claim or probability of discovering alpha. Global repository ranking is **NOT MEASURED** because no comparable peer set or common benchmark has been defined.

## Empirical learning throughput

The experiment registry currently contains **46 entries**: **45 completed tests** and **1 infeasible attempt**.

| Completed disposition | Count | Share |
|---|---:|---:|
| TEST_COMPLETED_ADVANCE | 7 | 15.9% |
| TEST_COMPLETED_INCONCLUSIVE | 19 | 42.2% |
| TEST_COMPLETED_REJECT | 19 | 42.2% |
| **Total completed** | **45** | **100.0%** |

The frozen rules produced a decisive advance-or-reject disposition in **57.8%** of completed tests; **42.2%** remained inconclusive. These are research dispositions, not a trading-strategy hit rate. An advance can be a forecast, descriptive event study or feasibility result and must not be interpreted as positive net trading alpha.

## Weighted process assessment

| Dimension | Score / 10 | Weight | Evidence-based interpretation |
|---|---:|---:|---|
| Research throughput and continuity | 9 | 20% | 46 registry entries across the current research cycle: 45 completed dispositions and one infeasible attempt; completed user-directed work is closed without creating a successor by default. |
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

- Latest overall repository experiment: [Multi-window extreme gainer/loser tracker](experiments/20261216-multi-window-extreme-gainer-loser-tracker/RESULTS.md), **TEST_COMPLETED_INCONCLUSIVE_DESCRIPTIVE**. Across 36 formation/forward-horizon cells, no gainer-minus-loser spread survives 5% Holm correction; the strongest raw cell (L30/H30) has adjusted p=0.072. Independent raw-archive reproduction, L1 compatibility, compressed ledgers and exact Actions validator passed. Descriptive only; not predictive alpha or a trading strategy.
- Latest predictive-board entry: [Amihud-style illiquidity → five-session forward RV](experiments/20261213-amihud-illiquidity-forward-rv/RESULTS.md), **TEST_COMPLETED_INCONCLUSIVE**; QLIKE improvement 0.01688%, block interval crosses zero; forecast only.
- Realized strategy alpha: **NO VALIDATED OR PROMOTABLE TRADING ALPHA ESTABLISHED**.
- Source acceptance: **NOT_ESTABLISHED**.
- Historical-universe acceptance: **NOT_ESTABLISHED**.

## Canonical next task

The user-directed descriptive tracker assignment (#141, with durable-integration continuation #142) is complete. No successor has been created; the next research task should be selected from the current novelty screen rather than inferred from this completed descriptive study. No schedule, cron or workflow automation changes are authorized by this scorecard.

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
