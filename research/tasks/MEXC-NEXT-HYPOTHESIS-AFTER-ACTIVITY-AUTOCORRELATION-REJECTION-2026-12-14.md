# Successor task — fresh MEXC hypothesis after activity-persistence rejection

**Parent:** current activity-persistence test, issue #129. **Difficulty:** MEDIUM; maximum four substantive cycles or five calendar days, whichever comes first.  
**Mode:** pinned MEXC offline evidence only.

## Starting evidence
The 2026-12-14 daily activity-persistence test is TEST_COMPLETED_REJECT. Lag-1 autocorrelation of the latest 20 log(1+daily amount) observations was added to per-symbol HAR-RV1/RV5/RV22 for five-session forward RV. On the exact pinned archive, 160 symbols were model-ready; OOS date-first QLIKE worsened from 0.66882094 to 0.69473567 (+3.8747%). The circular seven-date 95% interval for augmented-minus-baseline loss was [+0.018620,+0.034305]. Independent raw-archive reproduction passed. Do not tune, reverse, re-window or reopen this activity-persistence mechanism.

## Required work
1. Reconcile current main/README, issues #126–#129, experiment registry, alpha and predictive/operational boards, scorecard, validator and concurrent work.
2. Run the exact current-main `research/validate_research_state.py` in a real checkout. A source inspection or file-by-file reconstruction is not a substitute. If network/checkout remains unavailable, document the exact blocker and keep #126 open.
3. Complete #126 only if full raw-to-signal-to-portfolio reproduction, deterministic checks, canonical registry/board/scorecard/README integration and validator all pass. Otherwise retain it as open with precise remaining postconditions.
4. Screen at most three genuinely distinct mechanisms using retained data. Exclude activity persistence, volume surprise/HHI/Amihud, idiosyncratic-volatility and its portfolio, intraday-body, HAR/volatility memory, and every prior frozen/rejected/inconclusive mechanism. No cosmetic lookback/proxy/threshold changes.
5. Freeze one feasible hypothesis before outcome inspection: mechanism, direction, exact cohort/readiness, information timing, target/horizon, baseline, metric, independent units, attainable uncertainty/MDE and decision rule.
6. Execute one new empirical test and independently reproduce it from the pinned raw archive. Record TEST_COMPLETED_ADVANCE/REJECT/INCONCLUSIVE honestly.
7. Update registry, predictive/operational boards, alpha board without forecast promotion, research-efficiency scorecard, README, validator expectations/tests and successor pointers. Run deterministic tests and the validator; read back all changed files from post-commit main.
8. Prepare one bounded successor task and issue after the empirical test and independent audit.

## Protected boundaries
Use only MEXC run 48133793141 / artifact 16212166674 / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`. Preserve the exact 1,167 active cross-margin cohort, all categories and quote/settlement denominations, ragged histories, two zero-candle symbols and six quarantined OHLCV rows. Do not access protected separate 256-panel indices 584–730. No new MEXC requests, workflow edits/dispatches, future capture, trading/capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Source and historical-universe acceptance remain NOT_ESTABLISHED; no validated/promotable trading alpha is established.
