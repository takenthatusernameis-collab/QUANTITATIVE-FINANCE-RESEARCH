# Admitted research task — EIA regional-flow dispersion and NYMEX futures volatility

- **Hypothesis ID:** QFR-2026-12-01-EIA-REGIONAL-FLOW-NYMEX-FUTURES-VOL-01
- **Status:** ADMITTED — PREREGISTERED; source PROVISIONAL for forecast-only use
- **Started (UTC):** 2026-12-01T07:40:41Z
- **Difficulty:** MEDIUM
- **Maximum substantive cycles:** 4
- **Implementation deadline (UTC):** 2026-12-03T07:40:41Z
- **Final research conclusion deadline (UTC):** 2026-12-06T07:40:41Z
- **Canonical preregistration:** [QFR-2026-12-01-EIA-REGIONAL-FLOW-NYMEX-FUTURES-VOL-01](../research/PREREGISTERED-QFR-2026-12-01-EIA-REGIONAL-FLOW-NYMEX-FUTURES-VOL-01.md)

## Objective

Test whether cross-sectional dispersion in first-release regional working-gas stock growth rates improves five-session 45-day constant-maturity NYMEX futures realized-variance forecasts beyond aggregate storage flow, month-of-year effects, sample regime and HAR-RV.

The feature source is the public original-estimate EIA-912 archive. The target is the EIA-published official NYMEX daily close transformed into a synthetic, non-executable 45-day constant-maturity series. This is forecast-only; no PnL or strategy claim is allowed.

## Required cycles

1. **Source and admission audit:** verify the exact preflight manifest, performance-evaluation release-calendar evidence, 2018 transition counts, target coverage and source hashes. Preserve the failed ALFRED spot task as closed.
2. **Implementation and deterministic validation:** implement first-release regional flow rates, target-window parity against the existing source preflight, HAR baseline/augmented OLS models, purged chronological splits and block-bootstrap inference. Run deterministic tests before network retrieval.
3. **Real-data empirical run:** execute once on the frozen target and feature definitions. Preserve exact forecasts, exclusions, source hashes and metrics. Do not retune.
4. **Red-team and disposition:** independently reproduce the reported metrics from persisted forecasts; verify leakage, time alignment, sample regime and transition sensitivity; update registry, README and session report.

## Stop conditions

- Any current-vintage storage input, missing regional stock, invalid previous stock, target gap, duplicate or unverified time alignment fails closed.
- Do not use DHHNGSP ALFRED, Refinitiv spot data, paid feeds or another futures vendor.
- Do not use the six 2018 transition windows in the primary sample; include them only in the frozen sensitivity.
- Do not claim a tradable continuous contract: the 45-day target is synthetic.
- No extension, retuning or alternative target after validation/test inspection.
- At the earlier of four substantive cycles or the final deadline, close under the preregistered criteria. Unresolved source/implementation/execution work is INCONCLUSIVE/INFEASIBLE, not a performance rejection.

## Current evidence

The preceding source preflight constructed 259 complete five-session futures windows (2015-12-03 through 2024-03-21 releases), with 2,115 45-day constant-maturity price observations (2015-11-18 through 2024-04-05). Six eligible windows fall in the 2018 sample transition and are excluded from primary estimation. The 2024 sample transition occurs after the target history ends. The EIA 2014-2016, 2017-2019 and 2020-2022 performance evaluations each report that releases followed the established schedule; the 2023 systems-upgrade delay is separately documented and excluded.

Target-history correction policy remains unverified, so the evidence tier is provisional and strictly forecast-only.
