# Successor task — genuine checkout, validator integration, and one distinct empirical test

**Parent chain:** #130 → #131 → this continuation. Issues #130 and #131 remain open until their own acceptance conditions are satisfied. This is not a closure or a claim that the repository validator passed.  
**Prepared:** 2026-12-14 19:32 UTC.  
**Difficulty:** HIGH. Maximum three substantive cycles or until the parent deadline, whichever comes first.  
**Source mode:** pinned MEXC offline artifact only.

## 1. First priority: genuine checkout and exact validator
Obtain a genuine Git checkout of current `main` in an approved network-enabled environment. Record HEAD SHA, branch, clean/dirty status, Python version, full stdout/stderr and exit code for exactly:
`python research/validate_research_state.py`.

The present terminal environment failed `git clone --depth 1` with `Could not resolve host: github.com`. GitHub connector file reads or reconstructed file bundles are not checkouts. Do not claim a validator pass from either. Do not weaken validator assertions. If network remains unavailable, preserve the blocker and keep #126/#130/#131 open.

## 2. Complete #126 canonical integration
The owner-provided raw-to-signal-to-portfolio reproduction now reconciles:
- 1,167 active cross-margin cohort; 1,167/1,167 candle and funding member hashes;
- 1,147 signal series; 106 typeLabel 0 and 52 typeLabel 2 blocks;
- typeLabel 2 no-funding mean −0.3439572% per block; typeLabel 0 −1.2597095%;
- 52-common-date equal-sleeve mean −0.7875815% no-funding and −0.8012905% observed-funding sensitivity;
- all 158 block accounting records matched to maximum absolute discrepancy 4.17e-17.

Re-read the raw-to-signal reproduction and all canonical state files. Integrate registry, both boards, scorecard, README and validator expectations without changing frozen strategy rules or results. Run deterministic tests and the exact validator. Close #126 only if every postcondition passes; otherwise retain it open with the exact failing condition. Do not promote forecast evidence to strategy alpha.

## 3. New empirical test: do not recycle the overlap diagnostic
The previous continuation ran an exploratory trailing-20 exact zero-open/close-body frequency screen. It had 496 model-ready symbols (478 raw typeLabel 0, 18 typeLabel 2), 332,588 training rows and 166,090 OOS rows over 337 dates. Baseline/augmented date-first QLIKE was 0.8023404463/0.8008247549, but log-RMSE worsened and the fitted standardized feature coefficient (−0.0310599) contradicted its frozen positive prediction. The result was not admitted because it is too close to the already-screened zero-volume/activity family. It is not a registry advance/reject/inconclusive experiment and must not be used to satisfy the mandatory distinct-test requirement.

The next agent must screen at most three mechanisms that are genuinely distinct from:
- zero-body/zero-volume/activity persistence and all volume/turnover/Amihud/HHI work;
- all mechanisms excluded in #130 and its parent task;
- the weekend target-date diagnostic (exploratory post-outcome freeze);
- all previously frozen mechanisms in the experiment registry.

Before outcome inspection, quantify independent units, missingness, rank/leverage, category coverage, dependence and attainable uncertainty/MDE. Commit a real pre-outcome freeze. If no candidate survives novelty and point-in-time gates, document that honestly; do not fabricate a new mechanism or relabel a cosmetic variant. If admitted, execute one new hypothesis against a credible baseline and independently reproduce from the raw archive with a materially separate implementation.

## 4. Source and data controls
Use only run 48133793141 / artifact 16212166674 / exact ZIP SHA-256:
`eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.

Preserve the exact 1,167 active cross-margin cohort, all categories and quote/settlement denominations, ragged histories, two zero-candle symbols and six quarantined OHLCV rows. Do not access protected separate 256-panel indices 584–730. Keep model readiness separate from universe membership. No filling/interpolation across missing daily intervals.

## 5. Prohibitions and completion
No new MEXC requests, workflow edits/dispatches, future capture, trading/capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Source and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.

After an admitted empirical test and independent audit, update registry, predictive/operational boards, alpha board without forecast promotion, scorecard, README and validator expectations. Run deterministic tests and exact validator in a genuine checkout; fetch/read back post-commit files. Close predecessor issues only when their explicit gates pass. Prepare one further bounded successor only after acceptance.
