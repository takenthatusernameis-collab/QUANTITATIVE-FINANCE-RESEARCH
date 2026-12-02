# H.8 bank Treasury holdings source-screen closeout

**Session timestamp (UTC):** 2026-12-02T20:41:00Z  
**Mainline before closeout:** 736358942d1c7a3be4939d3f93afc6c507e6c62a  
**Exact-SHA source run:** [#46963503118](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46963503118)  
**Metadata manifest:** [preflight.json](../generated/h8-bank-treasury-holdings-source-preflight/46963503118/preflight.json)

## Result

The exact-SHA workflow completed both jobs successfully. Provenance validation, deterministic tests, bounded source requests, metadata manifest publication and manifest persistence all succeeded. The evidence manifest contains response hashes and structural metadata only; no raw HTML/XML or yield observations were persisted.

| Source check | Result | Disposition |
|---|---:|---|
| H.8 dated release pages | 7/7 HTTP 200; 7/7 dates matched | Point-sampled reachability only |
| H.8 newer security row | Parsed in 6/7 samples | Historical 2000 row/format transition unresolved |
| Treasury year-specific XML | 0/4 HTTP 200; all four 404 | Target source NOT_ACCEPTED |
| Overall source acceptance | — | NOT_ACCEPTED |

## H.8 detail

The 2000-12-08 page is fixed-width ASCII with a “U.S. government securities” line; the parser expects HTML table rows and returned zero rows. The official 2010-01-08 page contains “Treasury and agency securities.” This is an observable cross-era presentation/classification difference, not a reason to map rows automatically. The 2015, 2019, 2022, 2026-11-20 and 2026-11-27 samples parsed the newer row. Complete weekly release-date coverage, historical vintage integrity, H.8 panel composition and the exact cross-era bridge remain unresolved.

Official references checked:
- [H.8 archive, 2000-12-08](https://www.federalreserve.gov/releases/h8/20001208/)
- [H.8 archive, 2010-01-08](https://www.federalreserve.gov/releases/h8/20100108/)
- [Federal Reserve H.8 methodology and schedule](https://www.federalreserve.gov/releases/h8/about.htm)

## Treasury target detail

The runner queried the documented XML endpoint for 2010, 2019, 2025 and 2026; all returned HTTP 404 with empty bodies. Treasury's current [XML feed documentation](https://home.treasury.gov/treasury-daily-interest-rate-xml-feed) still specifies the path and parameter structure, while its [archive page](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rate-archives) lists decade CSV archives through 2023. The web documentation does not establish that the alternative CSV files are accessible from the runner, nor does either route by itself establish historical point-in-time revision integrity. No alternate route was tested within this timebox.

The 2021-12-06 Treasury par-curve methodology break remains material. Rates are indicative estimates, not transaction prices.

## Closeout

- Parent discovery task completed Cycle 1 shortlist and Cycle 2 bounded source screen; closed INCONCLUSIVE after its two-cycle limit.
- Candidate remains IDEA — NOT ADMITTED; feature and target sources NOT_ACCEPTED.
- No preregistration, model, backtest, holdout inspection, PnL, ranking or trading action.
- Daily empirical backtest minimum was already met by the rejected CFTC TFF/VIX run #46780148747; no repeat.
- One-off PR #15 command and workflow retired; parser/tests/manifest retained for audit.
- App-level ChatGPT scheduled automation left unchanged.

A new investigation of Treasury's decade CSV target route would need a new identity and timebox and must not silently reuse the closed hypothesis. See the [candidate closure record](../../research/CLOSED-QFR-2026-12-02-H8-BANK-TREASURY-HOLDINGS-YIELD-CURVE-VOL-01.md), [source task](../../tasks/H8-BANK-TREASURY-HOLDINGS-SOURCE-PREFLIGHT.md) and [parent discovery task](../../tasks/FRESH-HYPOTHESIS-DISCOVERY.md).
