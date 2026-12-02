#!/usr/bin/env python3
"""Read-only, bounded CFTC TFF concentration and Cboe VIX source preflight."""
from __future__ import annotations
import argparse, bisect, csv, hashlib, io, json, re, time
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

SCREEN_ID = "QFR-SOURCE-CFTC-TFF-TOP4-CONCENTRATION-VIX-2026-12-01"
API = "https://publicreporting.cftc.gov/resource/gpe5-46if.json"
ARCHIVE = "https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalCompressed/index.htm"
SPECIAL = "https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalSpecialAnnouncements/index.htm"
VIX = "https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv"
START, END = date(2010, 7, 20), date(2024, 12, 31)
LIMIT, MAX_BYTES, TIMEOUT = 50000, 60000000, 120
WARMUP_REPORTS, MIN_MARKETS_PER_REPORT, MIN_TARGET_ORIGINS = 156, 10, 300
REQUIRED = ("report_date_as_yyyy_mm_dd", "market_and_exchange_names", "cftc_contract_market_code",
            "cftc_market_code", "cftc_commodity_code", "open_interest_all", "traders_tot_all",
            "conc_gross_le_4_tdr_long", "conc_gross_le_4_tdr_short")
ARCHIVE_YEARS = (2010, 2015, 2018, 2019, 2023, 2024)
DISRUPTIONS = (
    ("2013-10-01", "2013-10-29", "2013 shutdown/catch-up"),
    ("2018-12-18", "2019-01-29", "2018-2019 shutdown/catch-up"),
    ("2023-01-31", "2023-03-14", "ION cyber incident"),
)
EXCLUDED = {
    "2011-11-08": "MF Global account-transfer disruption",
    "2012-11-27": "classification omissions; later update",
    "2014-11-04": "additional positions added after publication",
    "2015-06-16": "report format correction",
    "2017-03-28": "position-reporting errors",
    "2019-03-26": "additional reportable positions added later",
}
CONSOLIDATED = {
    "13874+": {"138741", "13874A"},
    "20974+": {"209741", "209742"},
    "12460+": {"124601", "124603"},
}
VIX_CODES = {"1170E1"}

def digest(b):
    return hashlib.sha256(b).hexdigest()

def norm(x):
    return re.sub(r"[^a-z0-9]", "", str(x or "").lower())

def as_date(x):
    if x is None:
        return None
    if isinstance(x, datetime):
        return x.date()
    if isinstance(x, date):
        return x
    s = str(x).strip().replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(s).date()
    except ValueError:
        for fmt in ("%m/%d/%Y", "%m/%d/%y", "%y-%m-%d", "%Y%m%d"):
            try:
                return datetime.strptime(s, fmt).date()
            except ValueError:
                pass
    return None

def as_num(x):
    try:
        if x is None or str(x).strip() in {"", "·", "-", "—"}:
            return None
        y = float(str(x).replace(",", ""))
        return y if y == y and abs(y) != float("inf") else None
    except (TypeError, ValueError):
        return None

def get(url, max_bytes=MAX_BYTES):
    req = Request(url, headers={"User-Agent": "QFR-public-research/1.0", "Accept": "application/json,text/csv,text/html,*/*"})
    for attempt in range(2):
        try:
            with urlopen(req, timeout=TIMEOUT) as r:
                body = r.read(max_bytes + 1)
                if len(body) > max_bytes:
                    raise RuntimeError("response exceeds configured byte cap")
                return {"status": r.status, "body": body, "url": r.geturl(),
                        "headers": {str(k).lower(): str(v) for k, v in r.headers.items()}}
        except HTTPError as e:
            if e.code >= 500 and attempt == 0:
                time.sleep(1)
                continue
            return {"status": e.code, "body": e.read(max_bytes), "url": e.geturl(), "headers": {}}
        except URLError as e:
            if attempt == 0:
                time.sleep(1)
                continue
            raise RuntimeError(f"network error: {e}") from e
    raise RuntimeError("bounded retries exhausted")

def require(r, label):
    if r["status"] != 200:
        raise RuntimeError(f"{label}: HTTP {r['status']}")
    return r["body"]

def meta(r, body):
    h = r.get("headers", {})
    return {"http_status": r["status"], "final_url": r["url"], "content_type": h.get("content-type"),
            "last_modified": h.get("last-modified"), "etag": h.get("etag"),
            "response_bytes": len(body), "sha256": digest(body)}

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []
    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            href = dict(attrs).get("href")
            if href:
                self.hrefs.append(href)

def archive_years(html):
    p = Links()
    p.feed(html)
    out = {}
    for href in p.hrefs:
        m = re.search(r"(?:fut_fin_txt|fin_fut_txt)_(20\d{2})\.zip$", href, re.I)
        if m:
            out[int(m.group(1))] = href
    return out

def rowval(row, name):
    wanted = norm(name)
    return next((v for k, v in row.items() if norm(k) == wanted), None)

def parse_rows(body):
    data = json.loads(body.decode("utf-8"))
    if not isinstance(data, list) or not data:
        raise ValueError("CFTC API returned no JSON rows")
    missing = [f for f in REQUIRED if norm(f) not in {norm(k) for k in data[0]}]
    if missing:
        raise ValueError(f"CFTC schema missing fields: {missing}")
    rows, seen, dup, malformed, missing_conc, missing_traders, traders_lt4 = [], set(), [], 0, 0, 0, 0
    conc, dates = [], set()
    for x in data:
        d = as_date(rowval(x, "report_date_as_yyyy_mm_dd"))
        code = str(rowval(x, "cftc_contract_market_code") or "").strip().upper()
        name = str(rowval(x, "market_and_exchange_names") or "").strip()
        market_code = str(rowval(x, "cftc_market_code") or "").strip()
        commodity_code = str(rowval(x, "cftc_commodity_code") or "").strip()
        oi = as_num(rowval(x, "open_interest_all"))
        traders = as_num(rowval(x, "traders_tot_all"))
        gl = as_num(rowval(x, "conc_gross_le_4_tdr_long"))
        gs = as_num(rowval(x, "conc_gross_le_4_tdr_short"))
        if not d or not code or not name or oi is None or oi <= 0:
            malformed += 1
            continue
        if not START <= d <= END:
            continue
        key = (d.isoformat(), code)
        if key in seen:
            dup.append(key)
            continue
        seen.add(key)
        if traders is None:
            missing_traders += 1
            gl = gs = None
        elif traders < 4:
            traders_lt4 += 1
            gl = gs = None
        if gl is None or gs is None:
            missing_conc += 1
        else:
            conc.extend([gl, gs])
        rows.append({"date": d.isoformat(), "code": code, "name": name, "market_code": market_code,
                     "commodity_code": commodity_code, "oi": oi, "traders_total": traders, "long": gl, "short": gs})
        dates.add(d.isoformat())
    return rows, {
        "api_rows_returned": len(data), "valid_rows": len(rows), "malformed_rows": malformed,
        "duplicate_report_date_contract_keys": len(dup), "duplicate_examples": dup[:10],
        "report_dates": sorted(dates), "unique_contract_codes": len({r["code"] for r in rows}),
        "rows_missing_top4_concentration": missing_conc, "rows_missing_traders_total": missing_traders,
        "rows_with_fewer_than_four_reportable_traders": traders_lt4,
        "concentration_min": min(conc) if conc else None, "concentration_max": max(conc) if conc else None,
    }

def clean_panel(rows):
    bydate = {}
    for r in rows:
        bydate.setdefault(r["date"], []).append(r)
    kept, dropped_constituents, excluded_vix = [], 0, 0
    shared_commodity_groups = []
    for day, group in bydate.items():
        codes = {r["code"] for r in group}
        drop = set()
        for parent, children in CONSOLIDATED.items():
            if parent in codes:
                drop.update(children & codes)
        stage = []
        for r in group:
            if r["code"] in VIX_CODES or "VIX" in r["name"].upper():
                excluded_vix += 1
            elif r["code"] in drop:
                dropped_constituents += 1
            else:
                stage.append(r)
                kept.append(r)
        by_commodity = {}
        for r in stage:
            commodity = r["commodity_code"]
            if commodity:
                by_commodity.setdefault(commodity, []).append(r)
        for commodity, members in by_commodity.items():
            codes_in_group = sorted({r["code"] for r in members})
            if len(codes_in_group) > 1:
                shared_commodity_groups.append({
                    "date": day, "commodity_code": commodity, "contract_codes": codes_in_group,
                    "market_names": sorted(r["name"] for r in members),
                })
    return kept, {
        "vix_target_linked_rows_excluded": excluded_vix,
        "constituent_rows_dropped_when_consolidated_present": dropped_constituents,
        "shared_commodity_code_group_count": len(shared_commodity_groups),
        "shared_commodity_code_group_examples": shared_commodity_groups[:20],
        "consolidated_groups": {k: sorted(v) for k, v in CONSOLIDATED.items()},
        "unit": "CFTC contract market code; CFTC commodity code is a broad classification, not a unique underlying identifier",
        "deduplication_rule": "Drop only explicitly mapped constituent contracts when their official consolidated contract is present; do not deduplicate by commodity code alone.",
    }
}

def parse_vix(body):
    reader = csv.DictReader(io.StringIO(body.decode("utf-8-sig")))
    if not reader.fieldnames:
        raise ValueError("Cboe VIX CSV has no header")
    keys = {norm(x): x for x in reader.fieldnames}
    if "date" not in keys or "close" not in keys:
        raise ValueError(f"Cboe VIX CSV missing DATE/CLOSE: {reader.fieldnames}")
    out, seen, duplicates, invalid = [], set(), 0, 0
    for row in reader:
        d, close = as_date(row.get(keys["date"])), as_num(row.get(keys["close"]))
        if not d or close is None or close <= 0:
            invalid += 1
            continue
        if d.isoformat() in seen:
            duplicates += 1
            continue
        seen.add(d.isoformat())
        if START <= d <= END:
            out.append((d.isoformat(), close))
    out.sort()
    return out, {"rows": len(out), "first_date": out[0][0] if out else None,
                 "last_date": out[-1][0] if out else None, "duplicate_dates": duplicates,
                 "invalid_rows": invalid}

def exclusion(d):
    s = d.isoformat()
    for a, b, why in DISRUPTIONS:
        if a <= s <= b:
            return why
    return EXCLUDED.get(s)


def mature_report_origins(rows, warmup_reports=WARMUP_REPORTS, min_markets=MIN_MARKETS_PER_REPORT):
    by_market, by_date = {}, {}
    for row in rows:
        day = row["date"]
        if exclusion(date.fromisoformat(day)) or row["long"] is None or row["short"] is None:
            continue
        by_market.setdefault(row["code"], []).append(day)
        by_date.setdefault(day, set()).add(row["code"])
    for code in by_market:
        by_market[code].sort()
    matured, counts = [], {}
    for day in sorted(by_date):
        eligible = sum(
            1 for code in by_date[day]
            if bisect.bisect_left(by_market[code], day) >= warmup_reports
        )
        counts[day] = eligible
        if eligible >= min_markets:
            matured.append(day)
    return matured, counts

def count_targets(report_dates, vix):
    vd = [date.fromisoformat(x[0]) for x in vix]
    eligible = excluded = incomplete = 0
    examples = []
    for s in report_dates:
        d = date.fromisoformat(s)
        if exclusion(d):
            excluded += 1
            continue
        available = d + timedelta(days=8)
        i = bisect.bisect_right(vd, available)
        if i + 4 >= len(vd):
            incomplete += 1
            continue
        eligible += 1
        if len(examples) < 5:
            examples.append({"report_date": s, "assumed_available_after": available.isoformat(),
                             "first_target_price_date": vd[i].isoformat(),
                             "fifth_target_return_end_date": vd[i + 4].isoformat()})
    return {"eligible_origins": eligible, "excluded_origins": excluded,
            "incomplete_forward_windows": incomplete, "availability_lag_days": 8,
            "examples": examples,
            "warning": "Eight-day lag is conservative but inferred; no exhaustive historical release-date list exists."}

def run_preflight(fetcher=get, provenance=None):
    result = {"screen_id": SCREEN_ID, "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
              "provenance": provenance or {}, "execution_status": "COMPLETED",
              "source_acceptance": "NOT_ACCEPTED",
              "study_period": {"start": START.isoformat(), "end": END.isoformat()},
              "limitations": [
                  "CFTC does not publish an exhaustive historical COT release-date list.",
                  "Current public CFTC history is not a complete immutable first-release-vintage archive.",
                  "Known 2013, 2018-2019 and 2023 interruptions are excluded; 2025 shutdown and announced 2026 semiweekly transition are outside the sample.",
                  "Top-four concentration ratios are aggregate shares, not trader identities or evidence of common-fund flows.",
                  "Cboe VIX historical CSV has no immutable revision log.",
              ]}
    ar = fetcher(ARCHIVE)
    ab = require(ar, "CFTC archive index")
    links = archive_years(ab.decode("utf-8", "replace"))
    missing_years = [y for y in ARCHIVE_YEARS if y not in links]
    result["archive"] = {**meta(ar, ab), "sample_years_found": sorted(set(ARCHIVE_YEARS) - set(missing_years)),
                         "missing_sample_years": missing_years, "annual_text_archive_count": len(links),
                         "sample_links": {str(y): links[y] for y in ARCHIVE_YEARS if y in links}}
    sr = fetcher(SPECIAL)
    sb = require(sr, "CFTC special announcements")
    st = sb.decode("utf-8", "replace")
    result["special_announcements"] = {
        **meta(sr, sb), "mentions_2013_shutdown": "2013" in st and "shutdown" in st.lower(),
        "mentions_2018_shutdown": "2018" in st and "shutdown" in st.lower(),
        "mentions_2023_ion": "ION" in st, "mentions_2025_shutdown": "2025" in st and "appropriations" in st.lower(),
        "known_disruption_windows": DISRUPTIONS, "known_excluded_dates": EXCLUDED,
        "warning": "Published notices may not enumerate every historical correction or delay.",
    }
    probe_url = API + "?" + urlencode({"$limit": "1"})
    pr = fetcher(probe_url)
    pb = require(pr, "CFTC API schema probe")
    sample = json.loads(pb.decode("utf-8"))
    if not sample or not isinstance(sample, list):
        raise ValueError("CFTC API schema probe returned no rows")
    missing = [f for f in REQUIRED if norm(f) not in {norm(k) for k in sample[0]}]
    result["api_schema"] = {**meta(pr, pb), "required_fields": REQUIRED,
                            "missing_fields": missing, "sample_fields": list(sample[0])}
    if missing:
        result["blockers"] = [f"CFTC API missing required fields: {missing}"]
        return result
    params = {"$select": ",".join(REQUIRED),
              "$where": "report_date_as_yyyy_mm_dd between '%sT00:00:00' and '%sT23:59:59'" % (START, END),
              "$order": "report_date_as_yyyy_mm_dd asc", "$limit": str(LIMIT)}
    url = API + "?" + urlencode(params)
    cr = fetcher(url, max_bytes=MAX_BYTES)
    cb = require(cr, "CFTC TFF historical API")
    rows, summary = parse_rows(cb)
    summary.update(meta(cr, cb))
    summary["limit_reached"] = summary["api_rows_returned"] >= LIMIT
    result["cftc_tff"] = summary
    vr = fetcher(VIX)
    vb = require(vr, "Cboe VIX history")
    vix, vs = parse_vix(vb)
    vs.update(meta(vr, vb))
    result["vix_target"] = vs
    panel, overlap = clean_panel(rows)
    complete = {}
    for r in panel:
        if r["long"] is not None and r["short"] is not None:
            complete.setdefault(r["date"], set()).add(r["code"])
    mature_dates, mature_counts = mature_report_origins(panel)
    mature_breadth = [mature_counts[d] for d in mature_dates]
    report_dates = mature_dates
    result["contract_universe_audit"] = overlap
    result["feature_panel"] = {
        "report_dates_with_complete_concentration": len(complete),
        "report_dates_after_known_exclusions": sum(1 for d in complete if not exclusion(date.fromisoformat(d))),
        "report_dates_meeting_156_week_market_warmup_and_10_market_minimum": len(report_dates),
        "warmup_reports_excluding_current_observation": WARMUP_REPORTS,
        "minimum_markets_per_report": MIN_MARKETS_PER_REPORT,
        "median_mature_markets_per_report": sorted(mature_breadth)[len(mature_breadth)//2] if mature_breadth else 0,
        "minimum_mature_markets_per_report": min(mature_breadth, default=0),
        "maximum_mature_markets_per_report": max(mature_breadth, default=0),
        "first_mature_report_date": report_dates[0] if report_dates else None,
        "unique_contract_markets": len({r["code"] for r in panel}),
    }
    result["target_alignment"] = count_targets(report_dates, vix)
    blockers = []
    if missing_years:
        blockers.append("missing official annual TFF text archive links for sample years")
    if summary["limit_reached"]:
        blockers.append("CFTC API reached 50,000-row cap; pagination required")
    if summary["duplicate_report_date_contract_keys"]:
        blockers.append("duplicate report-date/contract keys detected")
    if summary["concentration_min"] is None or summary["concentration_min"] < 0:
        blockers.append("invalid or absent top-four concentration values")
    if summary["concentration_max"] is None or summary["concentration_max"] > 100.5:
        blockers.append("top-four concentration values outside percentage scale")
    if summary["report_dates"] and len(summary["report_dates"]) < 500:
        blockers.append("fewer than 500 report dates")
    if result["feature_panel"]["median_mature_markets_per_report"] < MIN_MARKETS_PER_REPORT:
        blockers.append("median eligible panel below 10 contract markets")
    if result["target_alignment"]["eligible_origins"] < MIN_TARGET_ORIGINS:
        blockers.append("fewer than 300 complete post-lag VIX target origins")
    if vs["rows"] < 3000 or vs["duplicate_dates"]:
        blockers.append("VIX target coverage insufficient or contains duplicate dates")
    if not result["special_announcements"]["mentions_2013_shutdown"] or not result["special_announcements"]["mentions_2018_shutdown"] or not result["special_announcements"]["mentions_2023_ion"]:
        blockers.append("special-announcement page missing known interruption markers")
    if blockers:
        result["blockers"] = blockers
    else:
        result["source_acceptance"] = "PROVISIONAL_ACCEPTED"
        result["acceptance_note"] = "Exploratory forecast-only testing may be separately preregistered with PROVISIONAL evidence. This does not establish exact historical release timestamps, immutable vintages, trader identities, causality or a trading edge."
    return result

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--source-sha", required=True)
    p.add_argument("--source-comment-id", required=True)
    p.add_argument("--source-control-pr", required=True)
    p.add_argument("--source-actor", required=True)
    a = p.parse_args()
    if not re.fullmatch(r"[0-9a-f]{40}", a.source_sha) or not a.source_comment_id.isdigit() or a.source_control_pr != "15" or a.source_actor != "takenthatusernameis-collab":
        raise SystemExit("invalid control-PR provenance")
    result = run_preflight(provenance={"source_sha": a.source_sha, "source_comment_id": a.source_comment_id,
                                       "source_control_pr": a.source_control_pr, "source_actor": a.source_actor})
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("Execution status:", result["execution_status"])
    print("Source acceptance:", result["source_acceptance"])
    if result.get("blockers"):
        print("Blockers:", json.dumps(result["blockers"]))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
