# Session report — 2026-12-14: independent portfolio audit and intraday-body test

## Wait and planning
The requested terminal wait exceeded six minutes: nine sequential blocks of ten five-second increments (450 seconds). The plan was refined during the wait around current-main reconciliation, issue #127, exact artifact identity, the open #126 audit gate, a distinct test and successor handoff.

## Source and signal audit
- Downloaded only the already-retained artifact 16212166674.
- SHA-256 matched `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC passed.
- Rebuilt the exact 1,167 active cross-margin cohort from 1,180 catalogue records.
- Rechecked all 1,167 candle and 1,167 funding member hashes; 619,271 candle rows reconciled.
- Independently reconstructed the 60-consecutive-day leave-one-out residual-volatility signal from raw OHLCV. It exactly reproduces the parent predictive experiment: 989 feature-ready symbols, 702 dates, mean rank IC +0.0653869345, low-minus-high residual-return spread +0.0075017574, conditional log-idiosyncratic-volatility slope −0.0037948043.
- Direct portfolio reconstruction yields 106 typeLabel 0 blocks and 52 typeLabel 2 blocks. TypeLabel 0 no-funding mean −1.2597095% matches the published value. TypeLabel 2 mean −0.39296% differs from the published −0.34396%; exact cadence/eligibility/ranking detail remains unresolved. Therefore the full raw-to-portfolio audit has NOT passed and issue #126 remains OPEN.
- The offline research-state validator was not run.

## New mandatory test
A separate pre-outcome freeze was committed before outcome calculation at `research/experiments/20261214-intraday-body-next-session-return/PREREGISTRATION.md`. The test compares per-symbol fixed-effect forecasts of next-session open-to-close body return: baseline prior close-to-close return versus baseline plus prior open-to-close body return.

Result: **TEST_COMPLETED_INCONCLUSIVE**. The ready set contains 245 symbols (all raw typeLabel 0; 243 USDT and 2 USD), 192,883 training observations, and 172,970 OOS observations over 706 dates. Date-first OOS MSE was 0.002988147156 (baseline) and 0.002988146685 (augmented); delta −4.7141e−10. The 5,000-draw circular seven-date interval was [−1.1398e−9,+1.9295e−10], crossing zero. The result is a coarse daily OHLC forecast diagnostic, not signed order flow, causal price discovery or trading alpha. The primary local result is committed in RESULTS.md and results.json; a materially separate standard-library/NumPy reproduction remains outstanding.

## Successor
Created [issue #128](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/128) and committed its bounded task. It must resolve the typeLabel 2 portfolio discrepancy, independently reproduce the intraday-body test, update all research-state records, run deterministic tests and the offline validator, and read back post-commit files. Issue #126 remains open until its full reproduction and validator gates pass.

## Limitations
This run did not update every README/registry/leaderboard/scorecard pointer and did not run the offline state validator. The successor must complete those repository consistency changes. Source and historical-universe acceptance remain NOT_ESTABLISHED; no validated/promotable trading alpha is established. No new MEXC requests, workflow changes/dispatches, trading, protected-index access or external automation changes occurred.