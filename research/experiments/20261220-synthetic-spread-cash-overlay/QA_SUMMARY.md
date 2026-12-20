# Validation summary

**Overall validation: PASS.**

- Pinned source archive SHA-256 verified: eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de.
- 1,180 MEXC perpetual instruments and 1,180 candle members were checked; 620,033 candle rows.
- All eight fixed-quantity OOS control configurations reproduce the permanent OOS ledger metrics.
- Three cadence-1 full-sample paths reproduce the committed daily-rebalance leaderboard, including turnover.
- Deterministic cash exit/re-entry/cadence accounting smoke test passed.
- Future-data perturbation checks passed for all 48 parameter-pair / indicator combinations.
- Baseline panel: 96/96 unique configurations. Overlay panel: 2,304/2,304 unique indicator/cost/configuration cells.
- Full artifact sizes and SHA-256 digests are recorded in the accompanying QA.json inside the downloadable research bundle.

**Research limitations:** OOS was previously used for underlying Sortino research and is not pristine confirmation. MEXC source acceptance and historical-universe completeness remain NOT_ESTABLISHED. Trading costs outside the incremental cash-overlay switches are excluded. No existing workflow, schedule, automation or trading configuration was changed.