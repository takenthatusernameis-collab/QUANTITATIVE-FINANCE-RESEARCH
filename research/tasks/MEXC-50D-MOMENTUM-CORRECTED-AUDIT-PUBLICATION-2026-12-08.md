# Next-agent task — finish corrected MEXC momentum audit publication

**Task ID:** `MEXC-50D-MOMENTUM-CORRECTED-AUDIT-PUBLICATION-2026-12-08`  
**Status:** READY FOR NEXT AGENT  
**Difficulty:** LOW–MEDIUM  
**Timebox:** 2 substantive cycles; hard deadline 10 December 2026, 08:10 UTC  
**Data mode:** offline replay of pinned recovery artifact 16097339015 only  
**Live trading / capital:** prohibited

## Objective

Finish the independent audit after a material turnover-accounting defect was found and corrected on `main`. Regenerate the durable result outputs under the frozen parent task's full close/re-open turnover rule. This is not permission to tune or re-evaluate the hypothesis.

Read the current README, `.agents/skills/mexc-data-workflows/SKILL.md`, the parent task, the independent audit report and the corrected source before work. Reconcile exact `main` HEAD.

## Pinned source

Use only Actions run 47902763003, artifact 16097339015, ZIP SHA-256:

`901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`.

The independent audit verified:
- coverage SHA `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f`;
- raw contract detail SHA `53ad457038f46ef703fd1dbcb0f327ac342645cd59233d839ae688c29b257f51`;
- catalogue snapshot SHA `8b6aee4664dcf624119e179942233de3975dad40b55e62af5b0784a22c17ac50`;
- exact 256-symbol digest `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`;
- all 512 selected candle/funding member hashes and 256 raw perpetual identities matched.

Reconfirm hashes before calculations. No MEXC requests or alternate artifacts.

## Required work

1. **Corrected full replay:** use the committed corrected `research/mexc_50d_momentum.py`. Ensure every one-day interval charges full close plus full open: 4.0x combined LS turnover; 2.0x for a 1x long-only, short-only or equal-weight cohort book. There must be no separate terminal-close double count. HODL remains zero-turnover.
2. **Frozen chronology:** development 50–435; fully funded development 191–435; validation 438–581 (144 observations). Do not access outcome indices 584–730.
3. **Funding:** raw settlement timestamps are milliseconds. Convert before comparing with nanosecond UTC calendar timestamps; use strict `entry < settlement < exit`. Do not infer publication availability.
4. **Regenerate:** `RESULTS.json`, `RESULTS_FULL.json.gz`, `VALIDATION_DAILY.csv`, source manifest and concise results/closure report. The old CSV is 18,176 bytes with manifest SHA `777cdba1b8f5be59a165c2515a8c94210369562b189899d3517a89179f1e8a3a`; this hash matches the committed file. An earlier independent six-decimal serialization had hash `b489b69a6a8c077fc90cf65e8c1fb871d71ab4c8992c418308ecab984df877f4`. Compare old rows numerically, not by assuming byte equality; declare tolerance and investigate any row discrepancy.
5. **Corrected reference values at 8 bp fee + 5 bp slippage per traded side:**
   - Validation LS: `-1.0038059514485729`, mean daily `-0.006970874662837311`, mean turnover `4.0`.
   - Price `-0.3095617170735725`; funding `+0.054555765625`; fees `-0.4608`; slippage `-0.288`.
   - HAC lag-7 t approximately `-6.54481`; block-bootstrap 95% CI daily mean approximately `[-0.00907953,-0.00485981]`.
   - Fully funded development LS `-1.3507189199614666`.
   - Validation controls: long-only `-0.652421228835329`; short-only `-0.3513847226132436`; 1x rebalanced cohort `-0.42070352065749606`; passive price-only HODL `-0.17421884614021213`.
   - Validation long net `-0.652421228835329`; short net `-0.3513847226132436`.
   These are independent reference calculations; report any material discrepancy rather than forcing agreement.
6. Run the entire existing deterministic suite plus `test_turnover_contract.py`; verify the test import path works in CI. Fix any genuine regression in this same task.
7. Verify final result hashes, exact 144 daily rows, no outcome access to the final segment, source manifest consistency and the updated README pointer.
8. Close the audit task with the bounded cohort rejection. Do not claim pristine OOS, full historical universe acceptance, measured execution costs or a universal momentum rejection.

## Frozen conclusion

The 50-day cross-sectional momentum replication remains rejected for the pinned 256-contract current-catalogue survivor cohort. Full close/re-open costs make its negative result substantially worse. Do not change horizon, sort width, weights, sample, universe, funding treatment or cost assumptions to rescue it.

## Boundaries

- No new MEXC requests, workflows, dispatch bridges, scheduler changes or future-data capture.
- No final-segment outcomes, parameter search, paper trading, live orders or capital deployment.
- Keep `source_acceptance` and `historical_universe_acceptance` as `NOT_ESTABLISHED`.
- Do not reopen the reversal, pair or rejected momentum hypotheses.
- After publication and verification, prepare a separate fresh-candidate discovery task using the README's soft institutional long/short preference as a tie-breaker, not a hard mandate.
