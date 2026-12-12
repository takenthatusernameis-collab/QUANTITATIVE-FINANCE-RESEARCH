# Session report — wick-rejection asymmetry → forward return skewness

**Task:** issue #108  
**Main HEAD at start:** 291a79d837ded32043e6286d89df726c7df373d5  
**Disposition:** TEST_COMPLETED_REJECT (forecast-only)

## Waiting and preparation

A terminal process was started to wait for 370 seconds using 0.2-second increments, with progress output every 150 intervals. Completion was verified separately before closing this task. The research prompt was narrowed to the exact open successor task, current README contract, pinned artifact, prior-experiment exclusions and a mandatory independent reproduction.

## Work performed

- Reconciled README, issue #108, experiment registry, leaderboards, latest experiment and prior exclusion list.
- Downloaded the already-retained artifact 16212166674; archive SHA-256 matched the frozen value.
- Verified ZIP CRC, exact 1,167-symbol active cross-margin predicate, all 1,180 coverage rows, all 2,360 candle/funding gzip member hashes and row counts.
- Screened three candidate mechanisms; selected normalized upper-minus-lower candle wick imbalance as a distinct-but-literature-known rejection-shadow feature. No novelty claim.
- Executed per-symbol trailing-skewness baseline versus baseline plus training-standardized wick imbalance. The target was next-five-return sample skewness.
- Independently reproduced the result with a separate standard-library/NumPy pipeline.

## Result

160 symbols met 100-training/20-OOS readiness. Training/OOS rows: 105,863 / 170,880; 1,068 OOS dates. Baseline date-first MSE 0.4279430275; augmented MSE 0.4287798409; delta +0.0008368134 (+0.19554%). The 95% seven-date block interval [+0.0006169812,+0.0010653910] is wholly above zero. The frozen decision is REJECT.

## Limitations

The PLAN record is committed after the outcome, although the design was fixed in-session and the primary script was created before execution; this is exploratory, not confirmatory. This is a forecast diagnostic, not trading alpha. The current-catalogue survivor cohort is not a historical point-in-time universe. Source and historical-universe acceptance remain NOT_ESTABLISHED. No market-data requests, workflow changes, future capture, trading or external automation changes occurred.

## Successor

Prepared task [MEXC-NEXT-HYPOTHESIS-AFTER-WICK-REJECTION-ASYMMETRY-2026-12-12.md](../../../../research/tasks/MEXC-NEXT-HYPOTHESIS-AFTER-WICK-REJECTION-ASYMMETRY-2026-12-12.md), tracked in issue #109.
