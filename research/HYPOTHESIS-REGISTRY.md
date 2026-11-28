# Hypothesis registry

This registry starts from the deliberately reset bootstrap mainline. Historical experiments that are no longer present in the current tree are not reconstructed here; they remain historical evidence in prior commits and conversation context, not active assignments.

| Hypothesis ID | Mechanism | Stage | Difficulty / expiry | Current evidence | Disposition |
|---|---|---|---|---|---|
| QFR-2026-11-28-TREASURY-AUCTION-DEMAND-YIELD-VOL-01 | Within-maturity weak nominal coupon auction demand predicts subsequent five-business-day constant-maturity Treasury yield variance beyond recent realized variance. | CLOSED — SOURCE DESIGN INCONCLUSIVE/INFEASIBLE | MEDIUM; implementation deadline 2026-11-30T13:11:46Z; final conclusion deadline 2026-12-03T13:11:46Z (closed early on source infeasibility) | Legacy auction pagination and classification passed, but latest event was 2026-10-08 (51 days stale); all seven FRED CSV series timed out at 60 seconds. Treasury XML and updated auctions v2 returned successful sample responses only; not accepted. See [session report](../reports/sessions/2026-11-28/2026-11-28T150104Z_session-treasury-auction-source-disposition.md) and [manifest summary](../reports/generated/treasury-auction-demand-yield-vol/46155952373/preflight-summary.json). | Closed without model implementation or empirical backtest. This is not a performance NO-GO. A Treasury-only source redesign requires a new hypothesis ID and timebox. |

## Ranking policy

No candidate is ranked as a strategy until comparable out-of-sample evidence exists. A volatility forecast is not a trading strategy and cannot be promoted on forecast metrics alone.
