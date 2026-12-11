# Session report — 2026-12-11 listing-age volatility-decay test

## Work performed
- Reconciled current main and active issues. The archival binary-persistence task #85 is superseded/parked under issue #80 and was not allowed to block the active research assignment #97.
- Downloaded the exact pinned MEXC archive artifact 16212166674. SHA-256 matched the frozen value `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC passed.
- Compared three mechanisms and froze the contract-age volatility-decay event study in `research/tasks/MEXC-LISTING-AGE-VOL-DECAY-2026-12-11.md` before calculating outcomes.
- Applied exact active cross-margin predicate `state==0 && apiAllowed==true && positionOpenType==3`; retained all 1,167 cohort members and all categories/quotes.
- 870 contracts had nonzero openingTime; 791 had the complete 15-bar post-opening window. 297 had zero/unknown openingTime; 79 of the known-time cohort lacked 15 consecutive bars.
- Primary analysis and a separate standard-library reconstruction matched the 791 event ratios to <1.9e-13. Two runs of the pinned analysis script produced byte-identical result JSON.
- Mean log early/later RV ratio +0.24113; 95% contract-bootstrap interval [0.15807,0.32396]; 473/791 positive; median ratio 1.3218x.
- Disposition TEST_COMPLETED_ADVANCE, exploratory event study only. No causal, forecast-alpha, strategy-alpha or executable claim.

## Boundaries
No MEXC requests, workflow/dispatch changes, future capture, schedule/cron changes, trading, capital deployment, credentials or protected 256-panel indices 584–730 were used. Source and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.

## Successor
Fresh distinct hypothesis discovery plus immediate empirical test is assigned in `research/tasks/MEXC-NEXT-HYPOTHESIS-AFTER-LISTING-AGE-VOL-DECAY-2026-12-11.md` and tracked by the next issue.