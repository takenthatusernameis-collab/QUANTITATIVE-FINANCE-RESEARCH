# Daily Supertrend overlay — durable acceptance record

**Acceptance state:** PASS — frozen implementation reproduced and repository validator passed in the original acceptance run.
**Parent tracker:** `20261216-multi-window-extreme-gainer-loser-tracker`
**Source archive:** MEXC run `48133793141`, artifact `16212166674`
**Archive SHA-256:** `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`

## Genuine GitHub Actions evidence

Push-triggered QFR workflow run [50201331750](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50201331750), on commit `6f1cfc0f4a868d069a7c9e0f1b0dd7a0261270a4`, completed successfully on 2026-12-18. It used the existing approved Actions checkout path and downloaded only the already-pinned archive.

Successful acceptance steps included:
- All seven `SupertrendOverlayTests`: ATR warm-up and gap reset; initialization-not-flip; fresh long flip and next-open execution; opposite-flip exit; short return sign; already-aligned/no-entry; too-late flip; and missing endpoint handling.
- Primary daily Supertrend overlay build from the unchanged parent event rows.
- Independent pandas reconstruction from raw archive bytes, with no import/call into primary Supertrend logic.
- Compression and byte/hash verification of six event ledgers plus the 36-cell summary.
- Exact `python research/validate_research_state.py` step: `PASS: QFR research-state consistency`.

## Independent reconciliation

| Check | Verified value |
|---|---:|
| Parent event rows | 12,918 |
| Independent trade-field comparisons | 2,015,208 |
| Pair-field comparisons | 77,508 |
| Summary-metric comparisons | 2,016 |
| Reproduced formation/horizon cells | 36 / 36 |
| Maximum trade-field difference | 0 |
| Maximum pair-field difference | 0 |
| Maximum summary difference | 0 |

All six compressed event ledgers and `SUMMARY_36_CELLS.csv.gz` are retained with row counts, byte lengths and SHA-256 checksums in `LEDGER_CHECKSUMS.md` and the result report. Parent event identities and L1 compatibility were revalidated by the same run.

## Research interpretation

No formation/horizon cell survives Holm correction at 5%. The most adverse cell is L30/H30: managed-minus-passive incremental mean −13.98%, 95% block interval [−26.31%, −4.36%], Holm-adjusted p=0.072. Entry participation is low, especially for longer formation windows. These are overlapping event-conditioned gross price-only comparisons, not a capital-constrained portfolio, forward simulation or validated predictive/trading alpha.

## Later repository-wide status

A subsequent QFR run [50259415567](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50259415567) again passed the Supertrend tests, primary build, independent reconstruction and ledger finalization, but failed at the final repository-state validator because the experiment registry had advanced while the research-efficiency scorecard remained stale. This is a separate repository-wide consistency issue, tracked by [issue #144](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/144). It does not reverse the successful overlay-specific acceptance run #50201331750.

Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`. No validated/promotable trading alpha is established. No new MEXC request, schedule/dispatch/permission change, external automation change, trading or capital deployment occurred.
