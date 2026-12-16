# Preliminary independent reproduction — multi-window extreme tracker

**Status:** PASS for the independent in-session calculation; durable executable checker and repository acceptance remain pending.

The primary calculation used date-indexed NumPy matrices built from the pinned raw archive. A separate pandas/groupby calculation independently re-read the raw candle members and used per-symbol groupby shifts for formation returns, next-observed-open entry, horizon exits, and cross-sectional ranking.

## Reproduction results

- 1,180 candle-member hashes and 1,180 funding-member hashes independently passed during source loading.
- Independent path reproduced all **12,918** date × formation-window selections.
- Gainer and loser identities matched for every selection; zero missing or extra date/window keys.
- All 36 cells' gainer returns, loser returns and spreads matched exactly.
- The 144 date-level baseline series (36 cells × four baselines: equal-weight rankable cohort, top decile, bottom decile, middle 40–60%) matched with maximum absolute difference **6.66e-16**.
- Entry and exit timestamps matched for every event/horizon with a valid forward return; zero timestamp mismatches.
- Formation-window date counts matched: 2,162 / 2,160 / 2,158 / 2,156 / 2,149 / 2,133.
- The 1-day formation compatibility control matched the earlier daily-extreme study at published precision, including the 30-interval split purge counts.

The independent implementation used a distinct long-form groupby/shift path rather than the primary matrix indexing. It is not yet committed as an executable repository checker; issue #141 remains open until the code, full ledgers, tests and genuine-checkout validator run are durable.
