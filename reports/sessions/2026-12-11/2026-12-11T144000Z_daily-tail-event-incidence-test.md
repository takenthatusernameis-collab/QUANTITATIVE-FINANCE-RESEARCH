# Session report — daily tail-event incidence → forward realized variance

**Date:** 2026-12-11  
**Assignment:** issue #92; MEXC-NEXT-HYPOTHESIS-AFTER-VOL-OF-VOL-2026-12-11  
**Disposition:** TEST_COMPLETED_REJECT

## Starting reconciliation

- Current main at session start: 056403feb13119c6d5d2ca4bb680e31f8243ed38.
- The previous volatility-of-volatility → forward-RV specification was already rejected; it was not tuned or reopened.
- The 2026-12-11 classifier-parity report was reviewed. It had already established the 976/1,167 label disagreements; this session avoided category-dependent sample selection and retained the entire eligible cohort.
- Current task #92 was open and no newer research handoff superseded it.
- The repository's mandatory new empirical test, independent reproduction, dual leaderboard, registry, README and successor-task requirements were followed.

## Candidate discovery and frozen design

Three materially different candidates were screened and scored before outcomes. The selected candidate was same-contract daily tail-event incidence → next-five-session forward RV (11/12). Cross-contract co-exceedance breadth was rejected before outcomes because it overlapped prior downside-breadth/cross-asset dependence work. Volume-normalized price impact was rejected before outcomes because it overlapped prior Amihud/turnover mechanisms and amount is not a common-numeraire notional across quote denominations.

The selected mechanism is motivated by published evidence of jump clustering in crypto return series, including self-exciting jump dynamics and temporal clustering in tick-level data (Chen, Zhang & Bouri, 2024, DOI 10.1016/j.ribaf.2024.102277; Saef et al., 2024, DOI 10.1007/s42521-024-00116-1). Formal jump identification in the literature uses high-frequency measures unavailable in this archive (Barndorff-Nielsen & Shephard, 2006, DOI 10.1093/jjfinec/nbi022). Accordingly the signal is expressly labelled a daily tail-event proxy, not a formally identified jump process.

The full outcome-blind design, candidate scores, target, information cut-off, sample, chronology, purge, readiness threshold, baseline, metrics, bootstrap and decision rules were committed in the experiment PLAN.md before outcome calculation.

## Execution evidence

- Input: MEXC Futures run 48133793141 / artifact 16212166674.
- ZIP SHA-256 verified: eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de.
- Full ZIP CRC validation passed.
- Raw catalogue: 1,180. Exact Trend Quality eligibility predicate: 1,167 active cross-margin perpetuals.
- Every eligible instrument and quote denomination was retained. No category filter or category relabelling was used.
- All 1,167 eligible candle files' hashes, row counts, date bounds and OHLC invariants were checked. The two partially quarantined series had their quarantine sidecar hashes verified; only remaining accepted rows were used.
- 939 symbols had at least one usable signal/target window; 152 met the frozen minimum of 100 training and 20 OOS observations.
- Training sample: 94,850 symbol-date observations.
- OOS sample: 162,336 paired symbol-date observations across 1,068 dates; 152 symbols contributed on every date.

### Primary result

| Metric | Baseline RV20 | RV20 + daily tail-event incidence |
|---|---:|---:|
| Date-first mean QLIKE | -3.070821 | -3.000310 |
| Date-first mean log-RMSE | 1.011321 | 1.028661 |

Baseline-minus-augmented QLIKE improvement was **-0.070510**. Its circular seven-date block-bootstrap 95% interval was **[-0.088858, -0.054092]**. Augmented log-RMSE was **1.7145% worse**. The pre-frozen rejection rule was met, so the disposition is **TEST_COMPLETED_REJECT**. The QLIKE difference was negative in 2024, 2025 and 2026-to-date.

### Independent reproduction

A second implementation parsed the source ZIP independently using csv.reader and statistics.median, and fitted the per-symbol models using numpy.linalg.pinv rather than the primary DictReader/median/lstsq path. It independently reconstructed the exact 1,167-symbol digest, 152 ready symbols, 94,850 training observations, 162,336 OOS observations, 1,068 dates, baseline and augmented QLIKE, paired improvement, bootstrap interval and log-RMSE. Every audit check passed; numerical agreement was within 1e-10 (bootstrap within 1e-9). See INDEPENDENT_AUDIT.md and independent_verify.py.

## Interpretation and boundaries

This is a forecast-only daily squared-return diagnostic, not portfolio alpha, causal evidence or a realized intraday-jump measure. It is an in-session exploratory result on a current-catalogue survivor cohort. OOS targets overlap across adjacent dates; block resampling addresses dependence approximately. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. **No validated/promotable trading alpha is established.**

No MEXC/other-venue market-data request, workflow dispatch, workflow/cron/schedule change, external automation change, paper/mock trading, live trading, capital deployment, credential use or protected 256-panel index access occurred. No legacy persistence issue was used to block the research test.

## Next assignment

The next agent task is MEXC-NEXT-HYPOTHESIS-AFTER-DAILY-TAIL-EVENT-INCIDENCE-2026-12-11. It must shortlist genuinely distinct mechanisms, freeze a new design, execute at least one empirical test against a credible baseline, independently reproduce it, and update the registry, both leaderboards and README. It must not reopen daily tail-event incidence or any other frozen prior mechanism.
