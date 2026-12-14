# Successor task — finish independent validation and continue MEXC research

**Parent:** portfolio validation issue #126. **Difficulty:** HIGH; maximum four substantive cycles or five calendar days.  
**Mode:** pinned MEXC offline evidence only.

## First: close the remaining audit gap in issue #126

The prior session committed the pre-outcome freeze and an exploratory portfolio result. Primary outcome calculation used the exact pinned archive; a second standard-library implementation independently re-read raw OHLCV/funding for all selected holdings and reproduced gross returns, observed funding cash flows and costs across 158 portfolio blocks to <1e-12. However, that audit is conditional on the primary holdings: it did not independently rebuild the 60-session residual-volatility signal or ranking. The offline research-state validator was not run. Do not close #126 until both are completed.

1. Independently rebuild the 60-consecutive-day leave-one-out residual-volatility signal and the daily within-sleeve rankings from the exact pinned archive, using a materially separate implementation from the pandas primary.
2. Reproduce the 1,167-member catalogue predicate, all candle/funding member hashes, signal-ready counts, sleeve/date readiness, holdings, block returns, costs, funding and bootstrap intervals.
3. Reconcile any discrepancy; do not modify the frozen plan, sample, signal, sleeves, dates or decision rule to force agreement.
4. Fetch the exact main version of research/validate_research_state.py and run it after all registry/board/README updates. If it needs new expected IDs/issue pointers, update validator tests and code deliberately.
5. Close issue #126 only after the full raw-to-signal-to-portfolio reproduction and state validator pass. If any element remains unavailable, keep it open and document precisely why.

## Then: execute one genuinely new mandatory empirical test

The repository README requires at least one new falsifiable test in every session. After closing (or explicitly documenting the unresolved #126 audit), screen at most three genuinely distinct mechanisms using only the pinned archive and existing repository inputs. Exclude the prior idiosyncratic-volatility premium, its portfolio implementation, and cosmetic variants of previously tested OHLCV/funding/metadata mechanisms.

Before inspecting the selected outcome, commit a concise freeze with:
- economic mechanism and falsifiable direction;
- exact MEXC cohort and reason-coded readiness;
- feature, target, information cut-off and horizon;
- credible baseline and metric;
- independent-unit count, attainable uncertainty/MDE and dependence-aware interval;
- frozen decision rule and claim boundary.

Execute the smallest useful test, independently reproduce it, and record TEST_COMPLETED_ADVANCE, TEST_COMPLETED_REJECT or TEST_COMPLETED_INCONCLUSIVE. A valid negative result is acceptable; a candidate proposal or engineering-only session is not.

## Final repository work

Update experiment registry, relevant predictive/operational board, alpha board without promoting forecast results, research-efficiency scorecard, README and canonical successor. Run deterministic tests and the offline research-state validator. Read back every changed file from post-commit main.

## Protected boundaries

Use only MEXC run 48133793141 / artifact 16212166674 / SHA-256 eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de. Preserve the 1,167 active cross-margin cohort, categories, quote/settlement denominations, ragged histories, two zero-candle symbols and six quarantined OHLCV rows. Do not access protected separate 256-panel indices 584–730. No new MEXC requests, workflow dispatch/edit, future capture, trading/capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Source and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.


## Execution update — 2026-12-14

The full independent raw-to-signal reconstruction for issue #126 has now been completed from the exact pinned archive. The committed runner is [independent_signal_reproduction.py](../experiments/20261214-idiosyncratic-volatility-ls-validation/independent_signal_reproduction.py), and the numerical reconciliation is in [INDEPENDENT_SIGNAL_REPRODUCTION.md](../experiments/20261214-idiosyncratic-volatility-ls-validation/INDEPENDENT_SIGNAL_REPRODUCTION.md). It verifies all 1,167 candle and funding member hashes, reconstructs the 60-session leave-one-out signal and exact sleeve/date rankings, and reproduces 106 typeLabel 0 plus 52 typeLabel 2 blocks. The typeLabel 2 mean net/no-funding result is -0.3439572%, resolving the earlier -0.39296% conditional-audit discrepancy and matching the published -0.3440%. All 158 conditional price/funding/cost blocks also reconcile to 4.17e-17.

**Still mandatory:** execute one genuinely new, distinct pre-frozen empirical hypothesis test; independently reproduce it; update registry, predictive/operational boards, alpha board, scorecard and README; run the exact current-main `research/validate_research_state.py` in a real checkout; read back post-commit state. The prior intraday-body test is already complete and must not be repeated. Issue #126 must remain open until validator and canonical state checks pass. Source and historical-universe acceptance remain NOT_ESTABLISHED; no validated/promotable trading alpha is established.

The current execution environment could not clone GitHub (DNS resolution failure), so no validator success is claimed. No new MEXC requests, workflow edits/dispatches, protected-index access, trading, capital deployment, credentials or external automation changes occurred.


## Successor execution window

The active assignment began at issue #127 creation: **2026-12-14T05:26:38Z**. Its hard deadline is **2026-12-19T05:26:38Z**. Difficulty remains HIGH; maximum four substantive cycles or the hard deadline, whichever comes first. The independent portfolio signal/ranking audit described above is now complete and committed. The remaining substantive work is one genuinely new pre-frozen empirical test, independent reproduction, canonical board/registry/scorecard/README updates, and exact validator execution in a real checkout. Do not reset the clock or reopen the completed idiosyncratic-volatility signal/portfolio.
