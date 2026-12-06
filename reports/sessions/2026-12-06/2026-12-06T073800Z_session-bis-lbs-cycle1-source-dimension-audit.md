# BIS LBS currency-claim dispersion source preflight — Cycle 1

**Date:** 2026-12-06  
**Task:** `CAND-2026-12-05-BIS-LBS-CURRENCY-CLAIM-DISPERSION-FX-VOL`  
**Disposition:** Cycle 1 complete; candidate remains NOT ADMITTED; neither source accepted.

## Verified facts

- BIS LBS is quarterly, country-aggregated and unconsolidated; it measures positions of banking offices located in reporting countries, including intragroup positions, against counterparties in more than 200 jurisdictions. BIS describes coverage of about 95% of cross-border banking activity.
- BIS calculates FX- and break-adjusted changes that approximate underlying quarterly flows. Authorities may submit revisions at any time during a quarter, and revisions are incorporated into the next scheduled release.
- The BIS overview reports 2026-Q2 as last released on 2026-10-29 and identifies 2026-12-07 as the next release date. The release calendar labels the 7 December event as a 2026-Q2 revision and says data are released no later than the listed date; it does not provide an exact time-of-day.
- The 2026-10-29 BIS revisions/breaks note identifies revisions and large breaks for Canada, Italy, Netherlands, Portugal and Spain. A current-vintage download is not a historical first-release record.
- BIS SDMX REST API v2 documentation describes data, availability, schema and structure queries. BIS statistics are generally reusable with attribution and the stated permitted-use restrictions; API use is subject to separate API terms.
- Table dimensionality is not aligned with the candidate's original intended feature:
  - A5 provides reporting-bank location but currency is grouped into local/foreign and selected major currencies plus other.
  - A1 provides currency detail but not a reporting-jurisdiction × currency cross-section.
  - A6.1 provides counterparty-residence × currency/instrument/sector detail, aggregated across reporting-bank locations.
- ECB reference rates cover 30 currencies against EUR, usually published around 16:00 CET on working days except TARGET closing days. The ECB exposes full-history CSV ZIP/XML downloads, but says rates are informational and discourages transaction use.

## Interpretation

The original feature — cross-sectional dispersion across reporting jurisdictions and individual currencies — is not established by the public publication-table structures inspected. A6.1 may support a materially different counterparty-country × currency feature, but it must not be silently substituted under the current candidate identity.

ECB reference rates are a plausible non-executable forecast target lead. They are not yet accepted: complete historical coverage, quote orientation, missingness, corrections/revisions, data timestamp and reuse details remain to be audited.

## Unknowns / blockers

- Exact BIS SDMX dataflow identifiers, series keys, dimension order and full machine-readable payload.
- Full history and balanced coverage for any admissible cross-section.
- Historical first-release snapshots/vintages or another defensible point-in-time release record.
- Exact publication time; scheduled release dates alone do not prove when information became public.
- ECB full-history coverage, correction policy and target calendar after conservative post-release lag.
- Sufficient non-overlapping quarterly forecast origins and a defensible novelty/multiplicity review.

## Actions and verification

- Updated the task file with official table and target findings.
- Updated the candidate pipeline with the dimensionality and target-source constraints.
- Updated the active queue: Cycle 1 complete; Cycle 2 reserved for the exact official SDMX dimension/key question.
- Updated README current operating state to match the active BIS assignment.
- No raw data were downloaded or committed; no workflow, runner, bridge command, PR #15 command or scheduled automation was changed.
- No model, preregistration or backtest was run. This source screen does not count toward the daily real-data backtest target.

## Next action

Use Cycle 2 only if an already-authorized official SDMX representation can resolve the intended dimensions and exact keys. If not, close this candidate INCONCLUSIVE/INFEASIBLE. Any A6.1-based counterparty-country × currency construction requires a new candidate ID, comparative novelty review and separate timebox.
