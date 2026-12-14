# Independent reproduction

The primary implementation uses NumPy arrays and direct per-symbol timestamp search. The independent implementation uses pandas rolling/groupby calculations, maps non-boundary funding events to UTC holding dates, and rebuilds the ranked membership from the raw per-symbol archive.

Results:

- 1,167 active cross-margin candle/funding member pairs independently hash-verified.
- 1,095 USDT-settled instruments, 295,114 eligible per-symbol/date candidate rows and 538 signal dates.
- 535 active portfolio dates; the same one overlap date and two missing-forward-candle dates were rejected without substitutions.
- 175,586 long/short membership rows reproduced exactly.
- Daily portfolio values, funding sums, turnover and cost sensitivities matched the primary output with maximum absolute numeric difference **3.47 × 10⁻¹⁸**.
- Reproduced additive funding total: 0.17756248480551753 NAV units, matching the primary result to floating-point precision.
- Daily CSV SHA-256: dc0826bd5a690927d2971b83889f970af225d326889def12c236b7d4b247215c.
- Membership CSV SHA-256: 032f21faa72a4c34b6860b6181aea340bd96cdd071c06a8294f6a84c09b99dd8.

The full machine-readable independent audit is INDEPENDENT_REPRODUCTION.json. Re-run the primary analysis first to produce daily.csv and membership.csv, then run:

    python research/experiments/20261214-sortino-funding-carry-overlay/independent_reproduce.py --archive /path/to/mexc-pinned-all-category-run-48133793141.zip --primary-output-dir /path/to/primary-results --report /path/to/independent-report.json
