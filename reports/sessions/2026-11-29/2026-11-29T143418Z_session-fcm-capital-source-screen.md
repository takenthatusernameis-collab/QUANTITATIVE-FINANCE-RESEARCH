# Session report — Tri-party repo reassessment and FCM financial-data source screen

- **Session ID:** session-fcm-capital-source-screen
- **Timestamp:** 2026-11-29T14:34:18Z
- **Starting main commit:** c1e33e22e686f3f400d0aedfdb394af44e382a99
- **Objective:** Reconcile the active Tri-Party/GCF repo source screen, assess newly available evidence about repo haircuts, and identify a materially distinct public source for dealer/clearing-intermediary risk research.

## RESEARCH OUTPUT

### 1. Tri-Party/GCF repo candidate materially down-ranked

The official New York Fed dataset is a monthly snapshot of transactions on its tri-party and GCF platforms, taken on the seventh business day and published on or about the eleventh business day. It covers the full population on those platforms, but not bilateral repo, and therefore not the entire U.S. repo market. The pre-November-2025 and post-November-2025 downloads must not be concatenated without an explicit reporting-break audit.

The New York Fed's explanatory notes describe collateral-class margin percentiles and concentration measures, including suppression where fewer than three dealers are active. The notes also warn that some statistics include affiliate trades and that the observations are not independent. The source is therefore a descriptive monthly snapshot, not a transaction-level hedge-fund haircut panel.

A newly published Federal Reserve Board FEDS Note dated November 25, 2026 directly narrows the candidate's relevance: it states that hedge funds generally do not trade in the New York Fed's tri-party segment, so those statistics are not informative about haircuts charged to hedge-fund borrowers. The note also finds that Treasury repo haircuts were highly stable through major stress episodes and suggests that futures margins and dealer intermediation capacity may be more important stress-amplification channels than repo haircuts.

**Disposition:** retain the already-dispatched workbook preflight for evidence collection, but do not admit a generic repo-haircut/hedge-fund-stress hypothesis from this dataset. This is a research-priority decision, not an empirical performance rejection. Non-Treasury collateral classes may still have descriptive value, but any further hypothesis must specify that narrower mechanism and demonstrate adequate variation.

Sources:
- [New York Fed Tri-Party/GCF Repo Statistics](https://www.newyorkfed.org/research/tri-party-repo)
- [New York Fed explanatory notes](https://resources.newyorkfed.org/medialibrary/Research/Interactives/Data/tri-party-repo/tripartyrepo_explanatory_notes)
- [Federal Reserve Board FEDS Note, November 25, 2026](https://www.federalreserve.gov/econres/notes/feds-notes/the-surprising-stability-of-hedge-fund-repo-haircuts-20261125.html)

### 2. Existing Tri-Party/GCF preflight dispatch reconciled

The control PR is **#15**, which remains open and explicitly instructs agents to keep it in draft and never merge it. Its approved command is exactly:

/qfr-preflight-tri-party-repo-source

The owner-authored command comment is **7257292713**. GitHub Actions added a rocket reaction at **2026-11-29T14:25:40Z**, confirming that the dispatch bridge accepted the request. This reaction does **not** prove that the target workflow completed successfully.

The target run ID, job output and uploaded artifact were not independently retrievable through the available run-inspection path in this session. Therefore:
- bridge acceptance: **VERIFIED**;
- target workflow completion: **UNVERIFIED**;
- workbook hashes, structure and date coverage: **UNVERIFIED**;
- source-vintage acceptance: **NOT ESTABLISHED**.

No duplicate command was submitted. Do not redispatch until the existing target run and artifact have been reconciled.

### 3. New candidate source: CFTC monthly Financial Data for FCMs

A materially different source was identified: the CFTC's firm-level monthly Financial Data for Futures Commission Merchants (FCMs) and Retail Foreign Exchange Dealers (RFEDs).

The current CFTC page lists monthly reports from 2016 through September 2026; a separate historical archive lists reports from March 2002 through December 2015. The visible archive therefore contains approximately **295 monthly report slots**, although file-by-file completeness has not been verified.

Sampled reports from December 2015, March 2020, January 2022 and September 2026 contain a consistent core set of firm-level fields, including:
- adjusted net capital;
- net capital requirement;
- excess net capital;
- customer assets in segregation;
- customer segregation required;
- excess/deficient funds in segregation;
- target residual interest;
- separate Section 30.7 and cleared-swap segregation fields.

The sampled panel counts vary (76 entries in December 2015, 62 in March 2020, 61 in January 2022 and 76 in September 2026). The reports also record additions, deletions and name changes. This is a changing firm panel, not a fixed cross-section.

**Publication timing is the decisive remaining source gate.** The CFTC states that FCMs/RFEDs must file within 17 business days after month-end; selected information is generally posted within 12 business days after filing, but occasionally later. The CFTC also states that, once posted, it does not revise the published information to reflect later amendments. The PDF reports show both an as-of date and a “reports filed by” date, but do not by themselves establish the exact first-publication timestamp. The “filed by” date must not be treated as the public release date.

Additional comparability risks:
- FCM/RFED, broker-dealer and swap-dealer registrations differ across firms and over time.
- Adjusted net capital at a broker-dealer FCM can reflect obligations outside derivatives clearing; raw capital levels are not directly comparable across business models.
- Legal names, registrations and panel membership change; entity continuity must be resolved without survivorship bias.
- The target-market price/volatility series and its historical coverage have not yet been accepted.

Related literature is substantial and must be respected:
- The Chicago Fed's 2025 analysis uses CFTC monthly FCM financial reports from 2008–2024 and documents declining excess capital relative to customer funds for the largest bank-affiliated FCMs. A descriptive capital-ratio study would therefore be a close repeat.
- A 2026 Journal of Futures Markets paper studies FCM concentration and commodity-futures microstructure. It reports no systematic market-wide effects, while finding effects on small-trader participation in some markets at higher concentration.

A possible distinct research direction is whether **lower-tail FCM capital headroom and customer-segregation buffers** contain incremental information about subsequent listed-futures market risk, beyond recent volatility and market activity. This is only an IDEA: the exact target, horizon, baseline, source vintage and novelty boundary remain unfrozen.

Sources and sampled records:
- [CFTC Financial Data for FCMs](https://www.cftc.gov/MarketReports/financialfcmdata/index.htm)
- [CFTC historical FCM reports, 2002–2015](https://www.cftc.gov/MarketReports/financialfcmdata/HistoricalFCMReports/index.htm)
- [CFTC report-field definitions](https://www.cftc.gov/MarketReports/financialfcmdata/DescriptionofReportDataFields/index.htm)
- [December 2015 sample PDF](https://www.cftc.gov/idc/groups/public/@financialdataforfcms/documents/file/fcmdata1215.pdf)
- [March 2020 sample PDF](https://www.cftc.gov/sites/default/files/2020-03/01-%20FCM%20Webpage%20Update%20-%20March%202020.pdf)
- [January 2022 sample PDF](https://www.cftc.gov/sites/default/files/2022-03/01-%20FCM%20Webpage%20Update%20-%20January%202022.pdf)
- [September 2026 sample PDF](https://www.cftc.gov/sites/default/files/2026-11/01%20-%20FCM%20Webpage%20Update%20-%20September%202026.pdf)
- [Chicago Fed Letter No. 507, June 2025](https://www.chicagofed.org/publications/chicago-fed-letter/2025/507)
- [Du, Patel and Wijesekera, Journal of Futures Markets, first published May 31, 2026](https://onlinelibrary.wiley.com/doi/10.1002/fut.70116)

## HYPOTHESES / RANKING

- **BGCR dispersion / broad equity volatility:** remains CLOSED — REJECTED under its frozen specification.
- **Tri-Party repo haircut source screen:** pending artifact inspection, but materially down-ranked for a hedge-fund haircut or generic Treasury stress mechanism.
- **FCM capital-buffer / customer-segregation candidate:** added to the registry as IDEA — NOT ADMITTED. No timebox, preregistration, implementation or backtest.
- No strategy ranking is justified. No volatility forecast is a trading strategy or profitability result.

## DAILY KPI

**MET.** The November 29 minimum of one genuine empirical backtest was already satisfied by BGCR run [46208319167](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46208319167), as recorded in the existing registry. This session did not rerun that closed hypothesis and did not count source discovery or CI as a backtest.

## REPOSITORY / CONTROL STATE

- Main was at **c1e33e22e686f3f400d0aedfdb394af44e382a99** when this session began.
- PR #15 remains open; its body explicitly says to keep it in draft and never merge.
- No standalone open issues were returned by the repository issue search.
- The latest main commit remained c1e33e22e686f3f400d0aedfdb394af44e382a99 during reconciliation.
- The existing Tri-Party dispatch comment was not duplicated.

## VERIFIED

- Official New York Fed source scope, monthly sampling date and release schedule.
- The November 25, 2026 Federal Reserve Board note's explicit limitation on using Tri-Party Repo Statistics to infer hedge-fund borrower haircuts.
- CFTC monthly FCM report listings across the current and historical archive pages.
- Core FCM capital and customer-segregation fields in the sampled 2015, 2020, 2022 and 2026 PDFs.
- CFTC's stated filing/posting schedule and no-revision-after-posting policy.
- Existing November 29 empirical-backtest KPI was already met.

## UNVERIFIED / BLOCKED

- Tri-Party target workflow run ID, job result and artifact.
- Exact first-publication timestamps for the CFTC monthly FCM reports.
- File-by-file completeness and schema continuity across all approximately 295 listed monthly slots.
- Stable FCM entity mapping across names, registrations, mergers, additions and deletions.
- A source-accepted target-market price/volatility series.
- Predictive value or strategy profitability for the FCM candidate.

## RESEARCH VS. OPERATIONS

Approximately **75% research / 25% operations**. Most effort went to reviewing new primary-source evidence, comparing related literature and screening the CFTC FCM source. Repository work was limited to recording the candidate and this session's evidence. No new empirical model or backtest was run.

## NEXT

1. Inspect the existing Tri-Party target run and artifact if the run-inspection path becomes available; do not submit a duplicate dispatch.
2. Build a bounded GitHub-hosted FCM source preflight sampling reports across 2002, 2008, 2015, 2016, 2020, 2022, 2025 and 2026. Verify file hashes, monthly coverage, PDF/Excel structure, row counts, field semantics, firm additions/deletions/name changes and schema transitions.
3. Establish first-publication timestamps from authoritative page history or other verifiable release evidence. If only a vague posting window is available, keep the data unaccepted for point-in-time forecasting.
4. Resolve FCM entity continuity and registration-class comparability before constructing any panel feature.
5. Accept a target market-data source and establish novelty before admitting a hypothesis. Only then freeze a difficulty-adjusted timebox before implementation begins.

No live orders, capital deployment, paid data, credentials or strategy promotion occurred.
