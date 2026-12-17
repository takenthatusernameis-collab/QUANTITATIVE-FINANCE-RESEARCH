# Multi-window extreme gainer/loser tracker — local empirical run

**Status:** local primary run and independent reproduction PASS; durable repository integration and GitHub Actions validation pending.
**Claim class:** descriptive forward-performance measurement only; not a new independent predictive mechanism, forecast or trading alpha.
**Frozen design:** PREREGISTRATION.md.
**Source:** MEXC run 48133793141 / artifact 16212166674 / SHA-256 eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de.

## Source and cohort verification

- Exact archive SHA-256 and ZIP CRC passed.
- 1,180 catalogue records and 1,180 coverage rows reconciled.
- Exact active cross-margin predicate retained 1,167 contracts; all 1,167 eligible candle-member hashes passed.
- Six quarantined OHLCV rows were excluded without repair; two zero-candle symbols remain represented in coverage.
- No category, quote denomination, settlement denomination, age, liquidity, volume or top-N filter was applied.
- Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.

## Coverage

| Formation intervals | Ranked dates | Insufficient-breadth dates |
|---:|---:|---:|
| 1 | 2,162 | 0 |
| 3 | 2,160 | 0 |
| 5 | 2,158 | 0 |
| 7 | 2,156 | 0 |
| 14 | 2,149 | 0 |
| 30 | 2,133 | 0 |

## Full 36-cell descriptive result

Returns are open-to-open simple returns. The confidence interval is the 95% circular 30-date moving-block bootstrap interval for the date-level paired gainer-minus-loser spread. Holm correction covers all 36 cells.

| Formation | Horizon | Paired dates | Mean spread | 95% CI | Holm p |
|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 2,162 | +0.08% | [−1.31%, +1.33%] | 1.000 |
| 1 | 3 | 2,162 | +0.55% | [−1.98%, +3.15%] | 1.000 |
| 1 | 5 | 2,161 | +1.21% | [−2.39%, +5.00%] | 1.000 |
| 1 | 7 | 2,159 | +1.92% | [−2.23%, +6.21%] | 1.000 |
| 1 | 14 | 2,152 | −2.64% | [−11.03%, +3.70%] | 1.000 |
| 1 | 30 | 2,136 | −0.89% | [−10.38%, +8.53%] | 1.000 |
| 3 | 1 | 2,160 | +1.05% | [−0.13%, +2.25%] | 1.000 |
| 3 | 3 | 2,160 | +3.43% | [+0.68%, +6.34%] | 0.456 |
| 3 | 5 | 2,159 | +4.99% | [+1.35%, +8.82%] | 0.224 |
| 3 | 7 | 2,157 | +4.85% | [+0.71%, +9.33%] | 0.476 |
| 3 | 14 | 2,150 | +1.47% | [−3.93%, +7.07%] | 1.000 |
| 3 | 30 | 2,134 | −2.64% | [−15.17%, +8.60%] | 1.000 |
| 5 | 1 | 2,158 | +1.69% | [+0.68%, +2.73%] | 0.084 |
| 5 | 3 | 2,158 | +3.19% | [+0.25%, +6.14%] | 0.842 |
| 5 | 5 | 2,157 | +4.67% | [+0.59%, +8.76%] | 0.713 |
| 5 | 7 | 2,155 | +4.75% | [+0.05%, +9.78%] | 1.000 |
| 5 | 14 | 2,148 | +1.74% | [−5.06%, +8.41%] | 1.000 |
| 5 | 30 | 2,132 | +2.95% | [−8.45%, +14.48%] | 1.000 |
| 7 | 1 | 2,156 | +1.49% | [+0.46%, +2.51%] | 0.177 |
| 7 | 3 | 2,156 | +2.82% | [+0.00%, +5.63%] | 1.000 |
| 7 | 5 | 2,155 | +4.51% | [+0.41%, +8.87%] | 0.842 |
| 7 | 7 | 2,153 | +4.42% | [−0.56%, +9.73%] | 1.000 |
| 7 | 14 | 2,146 | +1.64% | [−5.69%, +9.07%] | 1.000 |
| 7 | 30 | 2,130 | +3.15% | [−9.41%, +16.34%] | 1.000 |
| 14 | 1 | 2,149 | −0.12% | [−1.31%, +0.98%] | 1.000 |
| 14 | 3 | 2,149 | +0.45% | [−2.38%, +3.05%] | 1.000 |
| 14 | 5 | 2,148 | +1.37% | [−2.88%, +5.46%] | 1.000 |
| 14 | 7 | 2,146 | +2.31% | [−3.27%, +8.03%] | 1.000 |
| 14 | 14 | 2,139 | +4.85% | [−3.06%, +12.74%] | 1.000 |
| 14 | 30 | 2,123 | +4.19% | [−11.98%, +19.47%] | 1.000 |
| 30 | 1 | 2,133 | +0.67% | [−0.22%, +1.56%] | 1.000 |
| 30 | 3 | 2,133 | +2.06% | [−0.57%, +4.82%] | 1.000 |
| 30 | 5 | 2,132 | +4.75% | [+0.80%, +9.23%] | 0.446 |
| 30 | 7 | 2,130 | +7.01% | [+1.64%, +12.78%] | 0.256 |
| 30 | 14 | 2,123 | +11.61% | [+1.65%, +23.21%] | 0.560 |
| 30 | 30 | 2,107 | +26.29% | [+6.68%, +50.05%] | 0.072 |

No cell survives Holm correction at 5%. The most extreme unadjusted cell is 30-interval formation / 30-interval forward horizon: mean spread +26.29%, 95% block interval [+6.68%, +50.05%], raw bootstrap p=0.002, Holm p=0.072. This is not confirmatory evidence and is not promoted.

The one-interval formation results for common horizons 1, 3, 5, 7, 14 and 30 reproduce the existing daily-extreme study. Exact 2,162-row identity hash: 172765d4c743f2ed. Hash including signal returns and common-horizon winner/loser outcomes: e00c306eca7a5f51, matching the existing committed event ledger.

## Independent reproduction

A materially separate pandas long-form implementation independently parsed the same raw archive, used per-symbol groupby/shift timestamp checks, stable date/return/symbol sorting and independent group aggregation. It reproduced all selected event identities, signal returns, selected forward-horizon winner/loser returns, and all 36 date-level spread means, bootstrap confidence intervals and raw p-values.

- Event identity mismatches: 0.
- Signal return mismatches: 0.
- Selected horizon return mismatches: 0.
- 36-cell summary mean / CI / raw-p maximum absolute differences: 0 at reported precision.

## Chronological stability

A 30-calendar-day separation was applied around split boundaries, and each retained event's 30-observed-interval endpoint had to remain within its split.

| Split | Signal-date window | L1/H1 events; mean | L1/H5 mean | L30/H30 mean |
|---|---|---:|---:|---:|
| Development | 2021-01-01–2023-12-02 | 1,034; +0.22% | +3.36% | +7.47% |
| Validation | 2024-01-31–2024-12-02 | 276; +1.09% | +1.50% | −9.91% |
| Later exploratory, not untouched | 2025-01-31–2026-12-03 | 641; −1.52% | +1.39% | +56.75% |

The long-horizon extreme cell is highly right-skewed and unstable across chronological periods. The later period is not an untouched holdout due to prior repository research exposure.

## Concentration and category notes

For one-day formation, winners represented 449 unique symbols and losers 436; the top ten symbols accounted for 10.64% and 12.90% of respective events. With 30-day formation, unique winners/losers fell to 174/238 and top-ten event shares rose to 21.05%/20.63%. Selection counts are dominated by typeLabel 0 and USDT-quoted contracts; full type/quote/settlement breakdowns and per-event elapsed-hour fields must be retained by the durable successor implementation.

## Disposition and remaining work

**TEST_COMPLETED_INCONCLUSIVE_DESCRIPTIVE.** This is a measurement extension, not a predictive-mechanism advance or trading strategy. No lookback/horizon was selected after observing outcomes.

The primary and independent outputs, including a 15.5 MB uncompressed event ledger and 587 KB coverage ledger, were generated locally. They have not yet been committed to the repository. The terminal still cannot resolve GitHub for a genuine local checkout; the exact research-state validator was not run for this tracker. The next agent must persist reproducible code and compressed ledgers through the existing approved GitHub Actions checkout path, run deterministic edge-case tests, compare the L=1 compatibility control to the existing ledger, run the exact validator, and read back the final commit. Do not claim durable completion before that gate passes.

No new MEXC requests, API probes, future capture, protected-panel access, workflow dispatch/schedule changes, wake-up automation changes, trading or capital deployment occurred.
## Canonical repository validator

The existing push-based GitHub Actions workflow completed successfully in a genuine GitHub-hosted checkout: [run 49955761470](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/49955761470). The exact `python research/validate_research_state.py` passed with `PASS: QFR research-state consistency` (45 registry entries; 44 completed; 1 infeasible). That workflow also rebuilt and independently checked the pre-existing daily-extreme event ledger and reran the existing idiosyncratic-volatility portfolio reproductions.

This validator run did not execute the new multi-window tracker runner or persist its full 6×6 event/coverage ledgers. Therefore canonical repository validation is green, while tracker-specific durable implementation, compressed ledger persistence and edge-case test integration remain pending under issue #142. Do not treat the repository-level validator pass as certification of a tracker runner that has not yet been integrated.
