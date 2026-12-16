# Historical-source and universe-completeness audit — recovery run 47902763003

**Disposition:** audit completed; **source acceptance NOT_ESTABLISHED** and **historical-universe acceptance NOT_ESTABLISHED**. This report uses only already-retained artifacts and committed evidence. No new MEXC requests or acquisition dispatches were made.

## 1. Recovery artifact and current catalogue

The compact evidence bundle for recovery run 47902763003 is committed in this directory. The raw time-series ZIP remains a bounded-retention Actions artifact.

- Recovery artifact: 16097339015; SHA-256 901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6.
- Catalogue: 1,184 unique perpetual records, all enabled, from one current REST list response.
- Catalogue pagination is undocumented; the response itself does not prove exhaustiveness.
- openingTime is present for 887 records and absent/invalid for 297.
- The acquisition has 1,182 valid candle sources and two candle validation failures (ANTHROPIC_USDT and SNDKSTOCK_USDT); all 1,184 funding sources passed page-count reconciliation.
- 618,362 daily candle rows and 1,810,142 funding rows were retained in the artifact. There are 22 symbols with internal candle gaps, 55 with leading gaps after a known opening time and 11 with no candle rows.
- The original artifact's request log has a known successful-retry provenance defect: some failed attempts followed by a successful retry may be absent. The collector was fixed for later runs, but this cannot retroactively repair the immutable artifact.
- Funding settleTime is an event timestamp, not proof of publication or availability time.

## 2. Dated announcement evidence

The already-committed announcement audit 20261207T171253Z processed the bounded candidate archive:

- 3,178 article candidates fetched; zero fetch failures.
- 703 articles passed the strict article-level Futures/product/pair/event-time parser: 425 listing articles and 278 delisting articles.
- 258 Stock Futures articles were excluded.
- 2,217 articles remain review-required; the parser explicitly does not infer a perpetual product, event time or pair identity where required evidence is absent.
- 1,392 confirmed pair-event records were deduplicated to 1,388 pair events across 1,101 symbols.
- 1,142 eligibility intervals were derived: 245 bounded by observed announcement events, 718 left-censored delisting intervals without an observed listing, and 179 right-censored intervals without a delisting event in the processed set.
- 694 symbols have left-censored intervals; 179 have right-censored intervals; seven symbols have observed relisting events.
- One symbol has an ambiguous event sequence; zero sequence conflicts were recorded.
- 1,234 event records had no relevant retained snapshot. Four retained snapshots each contain 1,184 instrument records. No delisting event matched a pre-event perpetual snapshot; 141 listing events matched a post-event snapshot; 13 delisting events had only a post-event snapshot.

The article API is a finite index, not a formal guarantee of a complete historical archive. The run processed a bounded first set of candidates. A missing announcement is not proof that a contract never existed or was never delisted. Article publication/availability time is not the event time.

## 3. Historical-universe conclusion

The available evidence is insufficient to reconstruct a complete, point-in-time perpetual universe:

1. The current REST catalogue is a single present-day observation with undocumented pagination, not a historical delisting archive.
2. The announcement index is bounded and leaves 2,217 articles unresolved/review-required.
3. Most derived intervals are censored (718 left-censored and 179 right-censored); only 245 intervals are bounded by observed announcement events.
4. Only four December 7 snapshots are retained in the reconciliation set, and 1,234 event records have no relevant snapshot match.
5. OpeningTime is missing for 297 current catalogue records and cannot be treated as a historical listing timestamp.
6. The candle acquisition is partial for two symbols and retains internal/leading/no-row gaps; successful funding pagination does not establish funding publication availability.
7. The recovery artifact's historical request log is not fully proven to retain every failed-then-successful retry attempt.

Accordingly, current membership cannot be projected backward over the full 2021–2026 period without survivorship and left-censoring risk. A candle's first observed row is not a listing timestamp. Absence of a delisting event is not proof of continued listing.

## 4. Final status and restrictions

- Recovery execution: PARTIAL (two strict candle failures; all funding sources reconciled).
- Compact evidence persistence: PASS (five compact evidence files committed and independently checked against the artifact hashes in the preceding persistence audit).
- Historical announcement extraction: COMPLETED at article level, not full-history accepted.
- Source acceptance: NOT_ESTABLISHED.
- Historical-universe acceptance: NOT_ESTABLISHED.
- Strategy backtest: not authorized by this source audit and not performed.

This audit closes the evidence-review work without changing any source/universe acceptance field. It does not authorize new MEXC requests, retries for the two failed symbols, workflow dispatches, future capture, trading, or changes to the separate scheduled wake-up automation.
