# CFTC CDS turnover → corporate credit-spread volatility — Cycle 1 source/literature screen

Date: 2026-12-06
Task: QFR-SOURCE-SCREEN-2026-12-06-CFTC-CDS-TURNOVER-OAS
Status after this session: SCREENING — UNADMITTED; one substantive source/literature screen completed; no source pair accepted.

## Verified official CFTC feature facts

- The CFTC Weekly Swaps Report publishes market-facing swap aggregates across registered SDRs. Its current stated SDR coverage is CME Group SDR, DTCC Data Repository and ICE Trade Vault; Bloomberg SDR operated from 2014-05-12 through 2018-08-13.
- The report archive says historical publications of proposed and current report versions are available from the initial publication. Weekly publication began 2012-11-14 using voluntarily submitted swap data and external sources; SDR data reporting began 2013-01-01. The report archive documents methodology/coverage changes, including FX addition in 2018-10-17.
- CDS transaction dollar volume measures combined notional of new market-facing trade events reported during the week. Ticket volume counts new market-facing trade events. Cleared trades count only one of the two resulting swaps. Price-forming trades are included; compressions, terminations, amendments and novations are excluded.
- CDS transaction volume tables expose product, participant type and grade (including IG/HY/Other) dimensions. This is a more precise candidate feature than undifferentiated all-credit volume.
- Normal publication is Monday 3:30 p.m. ET; the reporting week ends Friday two and a half weeks before publication. Holidays can delay release. The CFTC documents the 2025-10-01 through 2025-11-12 appropriations-related interruption and chronological catch-up beginning 2025-11-14.
- Historical archive availability and stated release timing are promising, but this web/documentation screen did not retrieve and hash representative historical archive editions, verify stable CDS definitions across eras, or establish exact first-publication timestamps/revision behavior for each edition. Feature source therefore remains NOT ACCEPTED.

Official evidence:
- https://www.cftc.gov/MarketReports/SwapsReports/index.htm
- https://www.cftc.gov/MarketReports/SwapsReports/Archive/index.htm
- https://www.cftc.gov/MarketReports/SwapsReports/ExplanatoryNotes/index.htm
- https://www.cftc.gov/MarketReports/SwapsReports/ReleaseSchedule/index.htm
- https://www.cftc.gov/MarketReports/SwapsReports/TransactionVolume/index.htm

## Corporate-spread target screen

- The obvious daily target, ICE BofA US Corporate Index OAS (BAMLC0A0CM), is an ICE Data Indices series distributed through FRED. FRED's series notes state that beginning April 2026 the FRED series contains only three years of observations, direct users to ICE, and reserve proprietary rights to ICE and its suppliers. FRED's notes do not grant unrestricted redistribution or research use.
- ALFRED's ICE BofA source page shows release/vintage records only from 2023-12-05 through 2026-12-03, with 384 series revisions across the source family. This does not provide the long point-in-time history needed to pair with the CFTC archive from 2013.
- Moody's Baa/Aaa corporate yields are visible through FRED over long history, but the series are sourced from Moody's and tagged copyrighted; no unrestricted license was established. They are not an acceptable assumed substitute.
- A potentially more defensible public alternative surfaced: U.S. Treasury's HQM corporate bond yield curve, with official historical spot-rate files from 1984 onward and par-yield data from 1984-present. ALFRED identifies Treasury as the source, with archived release dates beginning 2017-01-13 and revisions through 2026-11-05. It is monthly, not daily, and its methodology, input-data rights, vintage coverage and ability to form a comparable credit spread/volatility target remain to be checked. It is a lead, not accepted target data.

Official evidence:
- https://fred.stlouisfed.org/series/BAMLC0A0CM
- https://alfred.stlouisfed.org/release?rid=209
- https://fred.stlouisfed.org/series/BAA
- https://home.treasury.gov/data/treasury-coupon-issues-and-corporate-bond-yield-curve/corporate-bond-yield-curve
- https://alfred.stlouisfed.org/release?rid=402

## Literature / novelty screen

Existing work establishes strong links among CDS trading volume, liquidity, CDS-bond arbitrage and corporate bond liquidity/spreads. In particular:
- Oehmke & Zawadowski (2017), *The Anatomy of the CDS Market*, finds CDS trading volume associated with hedging and speculative activity and links CDS-bond arbitrage to price impact.
- Czech (2021), *Credit default swaps and corporate bond trading*, documents liquidity spillovers from CDS to corporate bonds, especially around rating downgrades.
- Bilan & Gündüz (2022), *CDS market structure and bond spreads*, studies bond-spread responses to a CDS liquidity-supply shock.
- Earlier work also relates CDS trading volume/liquidity to CDS bid-ask spreads and credit spreads.

This materially narrows novelty. A generic claim that more CDS activity predicts credit-spread changes or volatility is not novel. A possible distinct contribution would have to be a broad, public, aggregate, weekly CFTC market-facing turnover shock—preferably decomposed by IG/HY and participant/product type—predicting a strictly subsequent, independently measured spread-volatility target, with incremental tests beyond spread-volatility persistence, market volatility, rates and contemporaneous credit conditions. The CFTC aggregate does not identify issuer-level activity, so it cannot reproduce firm-level microstructure mechanisms.

Literature references:
- https://doi.org/10.1093/rfs/hhw068
- https://www.bankofengland.co.uk/working-paper/2019/credit-default-swaps-and-corporate-bond-trading
- https://www.snb.ch/en/publications/research/working-papers/2022/working_paper_2022_09
- https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2416199

## Cycle 1 decision

Feature source: NOT ACCEPTED (archive/vintage/definition continuity not yet audited at the file level).
ICE OAS target: NOT ACCEPTED (licensing and historical-vintage/sample limitations).
Moody's yield proxy: NOT ACCEPTED (copyright/terms not established).
Treasury HQM: promising public alternative; NOT ACCEPTED (monthly frequency, vintage and methodology/rights still need audit).
Novelty: CONDITIONAL / MATERIAL OVERLAP; only a narrowly specified aggregate turnover-shock contribution may be distinct.

No model, hypothesis preregistration, backtest, workflow, bridge command, credential or permission change was made. No empirical KPI credit is claimed.

## Next action within existing task budget

Use the remaining substantive cycle only for a bounded, public-source screen of the Treasury HQM alternative and a cross-era CFTC archive sample, if accessible without new workflow/permission changes. Specifically verify Treasury HQM methodology and release-vintage semantics, derive the longest matched monthly sample, and inspect archived CFTC CDS volume tables around 2012/13, the 2014–2018 Bloomberg SDR interval, post-2018, and the 2025 interruption/catch-up. If these cannot independently pass history, comparability, point-in-time and use-rights criteria by task expiry (2026-12-08T13:05:41Z), close INCONCLUSIVE/INFEASIBLE. No automatic extension and no model/backtest without a separate preregistration.
