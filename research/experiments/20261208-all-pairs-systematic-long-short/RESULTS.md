# MEXC all-pairs systematic long/short research

**Disposition: NO_PAIR_PASSED_VALIDATION_FINAL_HOLDOUT_COMPROMISED**

- Frozen cohort: 256 MEXC USDT-margined perpetual contracts; 32,640 unordered pairs.
- Common calendar: 2024-12-07T00:00:00Z to 2026-12-07T00:00:00Z (731 daily bars).
- Development: 2024-12-07T00:00:00Z to 2026-02-17T00:00:00Z; validation: 2026-02-18T00:00:00Z to 2026-07-13T00:00:00Z; final holdout begins 2026-07-14T00:00:00Z.
- Relative-strength pairs: 32,640 tested; BH survivors 1; BY survivors 0.
- Symmetric cointegration pairs: 32,640 tested; BH survivors 179; BY survivors 74.
- Cointegration candidates tested in validation: 74; validation passes: 0.
- Nominal final holdout status: COMPROMISED by prior exploratory look-ahead output exposure; permanently excluded from selection and confirmation.
- This implementation did not read or evaluate the nominal final holdout; a passing validation candidate would still require genuinely new future observations for confirmation.

## Method

All 32,640 unordered pairs were enumerated for each of the two frozen rule families. Development Benjamini-Yekutieli and Benjamini-Hochberg adjustments are applied globally across both families (65,280 hypotheses), not in separate pools. Relative-strength inference uses one-sided Newey-West HAC mean tests on non-overlapping five-day net P&L blocks (Bartlett bandwidth one), with 8 bp per-side taker fee and 5 bp per-side base slippage assumption.

Cointegration screening uses symmetric Engle-Granger tests in both regression orientations, a fixed five-lag residual ADF and the conservative maximum of the two p-values. Benjamini-Yekutieli q-values at 5% are the primary selection rule because the 32,640 hypotheses share assets and may be arbitrarily dependent. Benjamini-Hochberg counts are included only as sensitivity information.

Validation uses a rolling 120-day relationship re-estimated every five days using only data through the signal close. Both directional residual tests must remain significant at p<0.05; otherwise the model fails closed and any position is closed at the next open. Entry/exit thresholds are |z|>=2.0 and |z|<=0.5; maximum holding period is 20 days. The hedge is gross-normalized to one, not assumed dollar- or market-neutral.

Validation includes observed funding settlements only, after settlement event times, with daily-open notional as a proxy. No pre-common-start funding is imputed and funding is never a predictor. Cost scenarios are 0, 2.5, 5 and 10 bp slippage per side in addition to the 8 bp taker-fee assumption.

Validation p-values use one-sided Newey-West HAC mean tests with Bartlett bandwidth one and are corrected globally by BY across all three predeclared gates for all candidates from both families. A candidate must have q<=0.05 for positive pair P&L and improvement versus both single-leg comparators, positive pair net return, and net outperformance at all four cost scenarios. Cointegration candidates must additionally meet the frozen rolling-stationarity, hedge-ratio-variation, net-dollar-exposure and minimum-entry gates; relative-strength candidates must meet the exposure-drift gate. The nominal final holdout is compromised and permanently disabled; no candidate may enter or be evaluated on it.

## Development screen results

- Relative strength: **0** candidates survived BY FDR (BH: 1). Best unadjusted p-value: 5.92734e-05; best BY q-value: 0.336798.
- Cointegration: **74** candidates survived symmetric BY FDR (BH: 179); 2539 had raw symmetric p<0.05.
- Cointegration candidates involve 72 distinct symbols; highest-degree symbol: MOCA_USDT (67 of 74 pairs).

## Validation outcome

- 74 development-selected candidates across both families were tested over 29 non-overlapping five-day validation blocks.
- **0** passed all validation, stability, exposure and cost gates.
- Cointegration rolling-stationarity fraction: mean 2.0%, maximum 34.5%; maximum entry count 1.

| Family / pair | Pair return | Single Y | Single X | Stationary windows | Pass |
|---|---:|---:|---:|---:|---|
| cointegration 1000000BABYDOGE_USDT/MOCA_USDT | 0.0000% | 0.0000% | 0.0000% | 0.0% | no |
| cointegration AEVO_USDT/MOCA_USDT | 0.0000% | 0.0000% | 0.0000% | 0.0% | no |
| cointegration AGLD_USDT/AVA_USDT | 0.0000% | 0.0000% | 0.0000% | 0.0% | no |
| cointegration AGLD_USDT/G_USDT | 0.0000% | 0.0000% | 0.0000% | 10.3% | no |
| cointegration AKT_USDT/MOCA_USDT | 0.0000% | 0.0000% | 0.0000% | 0.0% | no |
| cointegration AKT_USDT/PHA_USDT | 0.0000% | 0.0000% | 0.0000% | 3.4% | no |
| cointegration ALICE_USDT/MOCA_USDT | 0.0000% | 0.0000% | 0.0000% | 0.0% | no |
| cointegration ALT_USDT/MOCA_USDT | 0.0000% | 0.0000% | 0.0000% | 0.0% | no |
| cointegration APT_USDT/MOCA_USDT | 0.0000% | 0.0000% | 0.0000% | 0.0% | no |
| cointegration ARKM_USDT/MOCA_USDT | 0.0000% | 0.0000% | 0.0000% | 0.0% | no |

## Decision

No pair met the predeclared validation gate. The nominal final holdout was already compromised by an earlier exploratory look-ahead pass and is permanently excluded; this implementation did not evaluate it again. The soft pair preference is therefore not earned by this experiment. Do not force a pair or relax thresholds. A standalone strategy should remain preferred only where its own evidence independently supports it.

## Evidence and limitations

The complete pair-by-pair development screen is in PAIR_LEVEL_SCREEN.csv. The candidate-by-candidate validation diagnostics, including rejected pairs, rejection reasons and all four cost scenarios, are in PAIR_VALIDATION.csv. The zero-return no-trade baseline is explicit in the one-sample HAC test and per-scenario output.

- The 256 symbols are selected from a single observed current-catalogue snapshot; historical listing/delisting completeness and independent catalogue exhaustiveness are NOT_ESTABLISHED.
- The nominal final 20% was exposed by an earlier exploratory pass that had a same-open look-ahead timing defect. It is permanently compromised and excluded from selection, validation claims and confirmatory evaluation.
- The source loader verifies the full pinned panel, but all arrays passed to screening/backtest/evaluation functions are physically truncated at the validation boundary; the compromised nominal final segment is never exposed to research functions.
- A symmetric Engle-Granger rejection is a statistical relationship, not proof of economic substitutability or tradable mean reversion.
- The fixed 120-day rolling Engle-Granger gate is strict and can leave candidates inactive; this is an intentional fail-closed rule.
- The 8 bp taker fee is a stress proxy, not a fully reconstructed historical fee schedule; slippage is assumed, not measured.
- Funding endpoint timestamps are settlement event times, not publication/availability timestamps; funding is used only as realized cash flow after settlement, with daily-open notional proxy.
- Daily OHLC cannot model intraday order-book walking, market impact, historical short availability, contract margin, leverage limits or liquidation mechanics. Implementability remains unresolved.
- Equal gross normalization does not imply dollar neutrality when beta differs from one, nor market/factor neutrality.
- All returns use additive fixed initial-capital accounting; they are historical test statistics, not simulated account equity or forward paper trading.

## Reproducibility

- Artifact SHA-256: 901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6.
- Source manifest SHA-256 expected: f481853abf61364959b835c7ea42c8d69760b1f1b5d137e2ee532b7088ce7c5f; observed: f481853abf61364959b835c7ea42c8d69760b1f1b5d137e2ee532b7088ce7c5f; match: True.
- Candle panel SHA-256: 82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24.
- Funding panel SHA-256: f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed.
- Script SHA-256: c6da6bed1a4ee4dce110866370a228cdcbafc4085245e1cf787a06a018e825f6.
- No new market-data requests, forward paper simulation, live trading, or final-holdout tuning were performed.
