# Research-efficiency scorecard — 2026-12-13

**Overall internal process score: 7.5/10.** This is a reviewer-assigned operating assessment, not an external GitHub rank, performance claim or probability of discovering alpha. Global repository ranking is **NOT MEASURED** because no comparable peer set or common benchmark has been defined.

## Empirical learning throughput

The experiment registry currently contains **33 entries**: **32 completed tests** and **1 infeasible attempt**.

| Completed disposition | Count | Share |
|---|---:|---:|
| TEST_COMPLETED_ADVANCE | 5 | 15.6% |
| TEST_COMPLETED_INCONCLUSIVE | 14 | 43.8% |
| TEST_COMPLETED_REJECT | 13 | 40.6% |
| **Total completed** | **32** | **100.0%** |

The frozen rules produced a decisive advance-or-reject disposition in **56.3%** of completed tests; **43.8%** remained inconclusive. These are research dispositions, not a trading-strategy hit rate. An advance can be a forecast, descriptive event study or feasibility result and must not be interpreted as positive net trading alpha.

## Weighted process assessment

| Dimension | Score / 10 | Weight | Evidence-based interpretation |
|---|---:|---:|---|
| Research throughput and continuity | 9 | 20% | 33 registry entries across the current research cycle: 32 completed dispositions and one infeasible attempt; each latest session leaves a bounded successor. |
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
4. **Board drift.** The README, registry, human alpha board and machine boards now distinguish the latest overall repository experiment from the latest predictive-board entry. Current successor tracking is aligned to [issue #120](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/120).

## Current evidence status

- Latest overall repository experiment: [minimum-order notional feasibility](experiments/20261213-minimum-order-notional-feasibility/RESULTS.md), **TEST_COMPLETED_REJECT**. This was an operational diagnostic, not a predictive or alpha test.
- Latest non-portfolio entry on the predictive-mechanism board (a descriptive calibration association, not a forward forecast): [priceCoefficientVariation → RV30](experiments/20261213-price-coefficient-variation-rv30/RESULTS.md), **TEST_COMPLETED_INCONCLUSIVE** due non-estimable full-sample HC3.
- Realized strategy alpha: **NO VALIDATED OR PROMOTABLE TRADING ALPHA ESTABLISHED**.
- Source acceptance: **NOT_ESTABLISHED**.
- Historical-universe acceptance: **NOT_ESTABLISHED**.

## Canonical next task

[Issue #120 — execute the next distinct MEXC hypothesis](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/120). The next session must execute a new pre-frozen empirical test and independently reproduce it using the permitted pinned offline artifact. No schedule, cron or workflow automation changes are authorized by this scorecard.

Machine-readable companion: [RESEARCH_EFFICIENCY_SCORECARD.json](RESEARCH_EFFICIENCY_SCORECARD.json).
