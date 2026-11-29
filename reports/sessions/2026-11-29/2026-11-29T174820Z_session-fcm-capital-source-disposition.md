# Session report — CFTC FCM source-preflight disposition

- **Session ID:** session-fcm-capital-source-disposition
- **Timestamp:** 2026-11-29T17:48:20Z
- **Starting main commit:** a8709c97869daaa0fe4900516313c1433d79518a
- **Objective:** Reconcile the completed CFTC FCM source preflight, determine whether the candidate can pass point-in-time source acceptance, and leave an exact handoff without starting an unaccepted model.

## RESEARCH OUTPUT

### Decision

**Source preflight: COMPLETED. Source acceptance: NOT_ACCEPTED.**

The CFTC archive is technically accessible and monthly listing coverage is complete across the inspected index: **295 of 295 month slots**, March 2002 through September 2026. Every parsed report date has both a PDF and Excel link. The eight preregistered cross-era sample pairs were retrieved and inspected successfully.

This is meaningful positive evidence about archive accessibility and structural coverage, but it does not establish a point-in-time dataset suitable for predictive research. The candidate remains **IDEA — NOT ADMITTED**. No model implementation, empirical backtest, parameter optimization or performance analysis was performed.

### Exact execution provenance

- Control PR: [#15](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/pull/15), still open and draft.
- Exact owner command comment: [7259904715](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/pull/15#issuecomment-7259904715), `/qfr-preflight-fcm-capital-source`.
- Bridge run: [46291127614](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46291127614), completed successfully.
- Target run: [46291134293](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46291134293), `workflow_dispatch`, `main`, source SHA `a7ccf187fd1faaba368243ab30a21965773d2e37`, completed successfully.
- Target jobs: both `preflight` and `persist-evidence` succeeded.
- Deterministic source-preflight suite: **11/11 tests passed**.
- Metadata-only artifact: [fcm-capital-source-preflight-46291134293](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46291134293/artifacts/15322400593), artifact ID `15322400593`, SHA-256 `6e84736f4bf674f20dddf0a3067a61d104ce15f36ca1bbca9e0b1336d52a0aaf`.
- Persisted manifest: [preflight.json](../generated/fcm-capital-source-preflight/46291134293/preflight.json), committed by `a8709c97869daaa0fe4900516313c1433d79518a`.

The workflow's green status means the bounded source inspection executed correctly. It does **not** mean the source passed acceptance; the manifest explicitly records `execution_status=COMPLETED` and `source_acceptance=NOT_ACCEPTED`.

### What the audit verified

The current listing parsed 129 report dates and the historical listing parsed 166. Together:

- 295 unique monthly report dates from 2002-03-31 through 2026-09-30;
- 295 expected monthly slots, with no missing months;
- every parsed date has both a PDF and Excel link;
- no overlapping dates between the current and historical listings;
- one unrelated historical-page Excel Reader anchor was left unresolved; it does not correspond to a missing monthly report.

Eight PDF/XLSX pairs were retrieved:

| Report as-of date | Unique firms in workbook | PDF/Excel name match |
|---|---:|---:|
| 2002-03-31 | 181 | 100.0% |
| 2008-09-30 | 142 | 99.3% |
| 2015-12-31 | 72 | 100.0% |
| 2016-01-31 | 72 | 100.0% |
| 2020-03-31 | 62 | 100.0% |
| 2022-01-31 | 61 | 100.0% |
| 2025-12-31 | 66 | 100.0% |
| 2026-09-30 | 76 | 100.0% |

The core adjusted-net-capital, net-capital-requirement and excess-net-capital fields were identified in all eight samples. Customer-segregation-required fields were also present in all eight. The excess/deficient segregation field was absent in the 2002 and 2008 samples and present from the 2015 sample onward. The eight workbooks contain three distinct header signatures and changing firm panels.

The audit found **no stable entity identifier** in the sampled workbooks. Firm names and registration classes are not a safe substitute for a persistent legal-entity key. The panel counts and names can change; apparent name similarities or additions/deletions must not be interpreted as verified continuity, merger or rename links.

### Decisive point-in-time blocker

The CFTC's [current Financial Data for FCMs page](https://www.cftc.gov/MarketReports/financialfcmdata/index.htm) states that reports are filed within 17 business days after month-end and that selected information is generally posted within 12 business days after filing, but may be posted later. It also says the CFTC does not revise information after posting.

The official listing and field-definition page do not provide an exact first-publication timestamp for each archived report. The PDF "reports filed by" date is a filing deadline, not the public release date. PDF creation properties and HTTP `Last-Modified` headers are file metadata, not proof of when the public could first retrieve the report. In the 2002, 2008, 2015 and 2016 samples, the server `Last-Modified` headers point to January/March 2018, illustrating why these headers cannot be treated as historical release timestamps. The 2026 sample's file metadata is newer but still does not establish first public availability.

The 12-business-day posting interval is a target, not a hard maximum. A guessed fixed lag cannot be presented as a verified release-time bound. Therefore historical reports cannot safely be aligned to subsequent market outcomes without a defensible availability timestamp.

### Additional identity-source check

The [NFA BASIC public interface](https://www.nfa.futures.org/BASICNet/basic-search-landing.aspx) supports individual firm-name and NFA-ID searches. The NFA's [directories and registries page](https://www.nfa.futures.org/registration-membership/membership-and-directories.html) states that the CFTC-registrant/member directories are password protected. This inspection did not establish a public, bulk, historical NFA-ID crosswalk that resolves the CFTC panel across all sample dates. Individual BASIC searches are not evidence of historical identity continuity.

### Source disposition and next-step boundary

Keep the current FCM capital-buffer hypothesis unadmitted. The CFTC files may support descriptive historical work after separate schema/identity decisions, but the current archive is **not accepted for point-in-time predictive research**.

Reconsider only if one of the following is established with authoritative evidence:

1. an exact per-report first-publication timestamp or a documented hard upper bound on public availability;
2. a public, reproducible historical entity-identity crosswalk sufficient to handle firm changes without survivorship bias; or
3. a separately justified prospective-capture design that records first-seen timestamps and has an identified admitted consumer, retention/expiry and stop condition.

The CFTC page offers update email alerts, which may help a future prospective capture detect new reports, but alerts do not repair the historical archive's missing first-publication timestamps. Do not start an unconsumed recurring capture merely to keep this candidate alive.

Any materially redesigned hypothesis or prospective dataset project must receive a new ID, a frozen preregistration and a difficulty-adjusted timebox before substantive implementation. Do not backfill a guessed release lag, silently map names to entities, or reuse the current candidate ID for a materially changed data design.

## HYPOTHESES / RANKING

- **QFR-2026-11-29-FCM-CAPITAL-BUFFER-FUTURES-RISK-01:** remains IDEA — NOT ADMITTED; source preflight complete, source acceptance NOT_ACCEPTED.
- **QFR-2026-11-29-BGCR-DISPERSION-EQUITY-VOL-01:** remains CLOSED — REJECTED under its frozen specification; no retuning.

## DAILY KPI

**Satisfied:** one valid, distinct real-data empirical backtest was completed earlier on 2026-11-29: [BGCR repo-rate dispersion and broad equity volatility, run #46208319167](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46208319167). That experiment was rejected under its frozen criteria. The FCM source preflight is not a backtest and does not add to the KPI.

## REPOSITORY CHANGES

- Persisted the metadata-only preflight manifest under `reports/generated/fcm-capital-source-preflight/46291134293/`.
- Updated the hypothesis registry to record complete 295-month listing coverage, cross-era sample results and the exact non-acceptance reasons.
- Updated the README's latest-session pointer to this disposition report.
- No raw CFTC PDF/XLS files were committed.
- No hypothesis was admitted and no empirical workflow was started.

## VERIFIED / UNVERIFIED

**VERIFIED:** listing coverage, PDF/XLSX link pairing, eight sample downloads, sample hashes and metadata, sampled workbook fields/panels, 11 deterministic tests, bridge provenance, target workflow completion and persisted manifest.

**NOT ESTABLISHED:** exact historical public-release times, stable historical entity identity, point-in-time availability, target-market price-data acceptance and predictive usefulness.

## RESEARCH VS. OPERATIONS

This session completed one bounded source-feasibility adjudication. It did not produce new empirical market-performance evidence. The useful result is a precise source-acceptance boundary and a reproducible manifest, not a strategy conclusion.

## NEXT

Do not repeat the same CFTC listing/sample requests. Prefer a materially different, source-feasible research hypothesis unless authoritative publication-time or historical-identity evidence becomes available. Preserve the current FCM candidate as unadmitted; do not implement or backtest it on the current archive.


## POTENTIAL NEXT SOURCE LEAD — NOT ADMITTED

A materially different source family worth screening before returning to the blocked FCM/TGA/repo sources is the CFTC **Traders in Financial Futures (TFF) Commitments of Traders** dataset. This is only a discovery lead, not an admitted hypothesis or a source-acceptance decision.

- The official TFF Futures-Only public dataset exposes report date, CFTC contract-market code, open interest and trader-category positions, including Leveraged Money. The CFTC describes TFF as covering financial contracts and identifies five categories: Dealer, Asset Manager, Leveraged Money, Other Reportables and Non-Reportables.
- The CFTC's historical archive provides TFF Futures-Only reports by year from September 2009, with an older 2006–2016 file; the CFTC says TFF historical data are available from June 13, 2006.
- The official COT release schedule says reports are released at 3:30 p.m. Eastern, usually Friday, and normally reflect the previous Tuesday. Holiday delays and the 2025 shutdown catch-up schedule must be mapped to actual publication dates rather than assumed away.
- CFTC special announcements document historical corrections (including 2008 and 2014 examples), and the agency announced on October 27, 2026 a plan to move to twice-weekly publication by the end of 2026. Therefore neither historical immutability nor the old weekly cadence should be assumed without a bounded audit.
- A public TFF dataset schema and a candidate equity-index futures contract code were discoverable, but no data pull, coverage audit, price-series acceptance, literature novelty review or backtest was performed in this session.

Official starting points:
- [TFF Futures-Only public dataset](https://publicreporting.cftc.gov/Commitments-of-Traders/TFF-Futures-Only/gpe5-46if)
- [CFTC historical compressed reports](https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalCompressed/index.htm)
- [CFTC release schedule](https://www.cftc.gov/MarketReports/CommitmentsofTraders/ReleaseSchedule/index.htm)
- [COT historical special announcements](https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalSpecialAnnouncements/index.htm)
- [CFTC October 27, 2026 semiweekly-publication announcement](https://www.cftc.gov/PressRoom/PressReleases/9316-26)

A future source screen should first test complete TFF history, market-code stability, archived report availability, release-date reconstruction (including holiday/shutdown delays), historical corrections, and a separately accepted market-price target. Only after source feasibility and novelty review pass may an exact hypothesis be assigned an ID, preregistration and difficulty-adjusted timebox. No TFF model or backtest is authorized by this note.

## FINAL REPOSITORY VALIDATION

- Final main head after the report, registry and README updates: `015cf723590cbd5c0f7956ccc0682d5669fcc30f`.
- Final admission-guard run: [46292066935](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46292066935), completed successfully against that exact main SHA.
- The guard executed 116 deterministic tests; all executed tests passed, with 4 skipped because optional task-specific dependencies were not installed in the general guard environment.
- The FCM task-specific source workflow remains a completed, successful preflight; it was not rerun by these documentation/registry updates.
- The only open PR is the intentional control surface [#15](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/pull/15), still open and draft. No open issues were found.
- No active GitHub Actions runs remained at final reconciliation.
