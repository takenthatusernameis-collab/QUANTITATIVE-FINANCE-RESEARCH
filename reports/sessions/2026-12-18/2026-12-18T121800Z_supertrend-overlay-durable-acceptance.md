# 2026-12-18 — Supertrend overlay durable acceptance

## Assignment and execution

Completed the prepared Supertrend durable-integration assignment tracked by [issue #143](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/143). The overlay was already present in the current repository tree, so this execution focused on reconciling its actual files, independent evidence and successful Actions acceptance rather than duplicating working code.

The prior local DNS limitation was bypassed through the task's already-authorized GitHub Actions checkout path. Genuine run [50201331750](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50201331750), commit `6f1cfc0f4a868d069a7c9e0f1b0dd7a0261270a4`, completed successfully.

## Verified outputs

- Daily Supertrend frozen rules: HL2, ATR(10), Wilder RMA, multiplier 3.0; daily UTC OHLCV only; gap reset; bearish initial ATR-ready state is not a flip; fresh post-event flips; next-observed-open execution; opposite-flip or parent-horizon exit.
- Seven deterministic overlay tests passed.
- Primary overlay build passed.
- Independent pandas/raw-archive reproduction passed: 12,918 event rows; 2,015,208 trade fields; 77,508 pair fields; 2,016 summary metrics; all 36 cells; zero maximum field/summary difference.
- Six per-formation event ledgers and the compressed 36-cell summary passed deterministic compression and hash verification.
- Exact offline state validator passed: `PASS: QFR research-state consistency`.

The detailed durable evidence is retained in `research/experiments/20261216-multi-window-extreme-gainer-loser-tracker/supertrend_overlay/DURABLE_ACCEPTANCE.md`. The frozen outcome and all ledger checksums remain in `RESULTS.md`, `RESULTS.json`, `INDEPENDENT_CHECK.json` and `LEDGER_CHECKSUMS.md`.

## Interpretation

No 36-cell result survives Holm correction at 5%. The strongest-looking L1/H14 positive incremental mean is not family-wise significant (Holm p=1.000); the L30/H30 managed overlay underperforms the passive pair by 13.98% on average (Holm p=0.072). Results are event-conditioned, overlapping and gross price-only, with low participation. This does not establish predictive alpha, an executable strategy or a capital-constrained portfolio.

## Subsequent validator drift

Later QFR run [50259415567](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50259415567) repeated and passed all Supertrend-specific build, independent-reproduction and ledger checks, but the exact repository-state validator failed because `REGISTRY.md` had 47 rows (46 completed, one infeasible; dispositions 7/20/19/1) while the scorecard still stated 46 rows (45 completed; dispositions 7/19/19/1). The validator also contains hard-coded old latest-experiment and successor pointers.

Prepared the next agent task at `research/tasks/QFR-RESEARCH-STATE-REGISTRY-SCORECARD-RECONCILIATION-2026-12-18.md` and created [issue #144](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/144). That task reconciles the machine and human boards, validator constants and canonical pointers, then requires a successful full QFR Actions run. It does not authorize any schedule, dispatch, data-acquisition or trading changes.

Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`. No validated/promotable trading alpha is established.
