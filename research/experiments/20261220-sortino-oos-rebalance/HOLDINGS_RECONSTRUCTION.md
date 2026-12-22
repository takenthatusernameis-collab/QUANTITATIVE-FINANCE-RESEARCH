# 8 December 2026 holdings reconstruction

- Cutoff: 2026-12-08 UTC daily close; archive ends 2026-12-08.
- Archive SHA-256: eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de; 1180 verified perpetual candle members.
- Signal: trailing completed close-to-close returns; highest Sortino long, lowest short, distinct symbols.
- Sizing: inverse sample-volatility weights; 1.0x initial gross exposure; fixed quantities until scheduled expiry.
- Entry: next UTC daily open. Reselection: scheduled holding-period expiry open. Lifecycle ledger: open-to-open.
- Cutoff close is a separate valuation-only mark. Funding and execution costs are unavailable and excluded.

| Config | Signal close | Entry open | Next reselection open | Long | Score | Weight | Short | Score | Weight |
|---|---|---|---|---|---:|---:|---|---:|---:|
| 39/306 | 2026-09-05 | 2026-09-06 | 2027-07-09 | BULLA_USDT | 26.337489 | 16.911740% | KAITO_USDT | -8.4780204 | 83.088260% |
| 290/262 | 2026-06-09 | 2026-06-10 | 2027-02-27 | SIREN_USDT | 6.1920055 | 0.865683% | TRY_USDT | -4.1809468 | 99.134317% |
| 66/200 | 2026-08-24 | 2026-08-25 | 2027-03-13 | AKE_USDT | 22.882705 | 0.492172% | TRY_USDT | -6.3535722 | 99.507828% |

## Files

- HOLDINGS_RECONSTRUCTION_BLOCKS.csv: every scheduled OOS block through cutoff, with scores, volatilities, weights and lifecycle state.
- HOLDINGS_RECONSTRUCTION_ACTIVE.csv: active positions at cutoff with entry and cutoff-close marks.
- HOLDINGS_RECONSTRUCTION_DAILY.csv: daily open-to-open marks and strategy return factors.

## Limitations

These are synthetic positions implied by the research contract, not exchange account holdings or proof of historical fills. The archive is a current-catalogue survivor cohort, not a historically complete MEXC universe. Fees, funding and execution frictions are excluded.
