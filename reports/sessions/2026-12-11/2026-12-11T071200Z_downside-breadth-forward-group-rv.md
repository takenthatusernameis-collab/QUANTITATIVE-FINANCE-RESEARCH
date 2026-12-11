# Session report — downside breadth forward group-RV test

**Date:** 2026-12-11  
**Disposition:** TEST_COMPLETED_INCONCLUSIVE — NOT ADVANCED

The exact pinned archive SHA and ZIP CRC passed. The full 1,180-record catalogue reconciled; exact Trend Quality eligibility produced 1,167 members (776 crypto, 162 equity, 22 commodity, 6 FX, 201 unclassified). Thirteen category×quote groups were retained; seven met the 10-member minimum. Only crypto|USDT and unclassified|USDT had training support.

Frozen sample: training through 2023-12-26; purge 2023-12-27 through 2023-12-31; OOS 2024-01-01 through 2026-12-03. Training n=1,476 group-date observations. Seven groups generated 4,066 OOS-ready group-date rows, but five groups (1,930 rows) had no training support; the paired fixed-effect evaluation therefore used 2,136 group-date observations over 1,068 dates from the two supported groups.

Baseline date-first OOS QLIKE=0.150719; augmented=0.158623. Baseline-minus-augmented improvement=-0.007904; circular seven-date 5,000-replication 95% interval [-0.021711,+0.005215]. Result inconclusive and not advanced.

Independent sliding-window reconstruction matched the cumulative-sum panel exactly in row/date/group/readiness membership; maximum numerical differences were 0 for breadth, 8.7e-17 for baseline and 2.4e-16 for target. Full details are in the experiment results.

No new MEXC requests, workflow changes/dispatches, future capture, trading, protected 256-panel index access or external automation changes occurred. Source and historical-universe acceptance remain NOT_ESTABLISHED.
