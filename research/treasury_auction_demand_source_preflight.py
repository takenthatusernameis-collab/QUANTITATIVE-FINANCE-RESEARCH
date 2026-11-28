#!/usr/bin/env python3
"""Read-only source feasibility check for the Treasury auction-demand hypothesis."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import os
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HYPOTHESIS_ID = "QFR-2026-11-28-TREASURY-AUCTION-DEMAND-YIELD-VOL-01"
AUCTION_API = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query"
FRED_CSV = "https://fred.stlouisfed.org/graph/fredgraph.csv"
START, END = "2000-01-01", "2026-11-27"
MATURITIES = {2: "DGS2", 3: "DGS3", 5: "DGS5", 7: "DGS7", 10: "DGS10", 20: "DGS20", 30: "DGS30"}


def get_bytes(url: str, params: dict | None = None) -> tuple[int, bytes, str]:
    full = url + ("?" + urlencode(params, safe=":,()") if params else "")
    req = Request(full, headers={"User-Agent": "QFR-public-research/1.0", "Accept": "application/json,text/csv,*/*"})
    try:
        with urlopen(req, timeout=30) as response:
            return response.status, response.read(), full
    except HTTPError as exc:
        return exc.code, exc.read(), full
    except URLError as exc:
        raise RuntimeError(f"Network error: {exc}") from exc


def choose_schema(keys: set[str]) -> dict[str, str | None]:
    lower = {key.lower(): key for key in keys}
    def pick(names: tuple[str, ...], required: bool = True) -> str | None:
        for name in names:
            if name in lower:
                return lower[name]
        if required:
            raise ValueError(f"Missing required field {names}; available={sorted(keys)}")
        return None
    result = {
        "date": pick(("auction_date", "comp_auction_close_date")),
        "type": pick(("security_type", "security_type_desc")),
        "term": pick(("security_term", "original_security_term")),
        "bid_to_cover": pick(("bid_to_cover_ratio",)),
        "cusip": pick(("cusip",)),
        "description": pick(("security_desc", "security_description"), False),
        "inflation_flag": pick(("inflation_protected",), False),
    }
    if not result["description"] and not result["inflation_flag"]:
        raise ValueError("Cannot reliably identify and exclude inflation-protected securities")
    return result


def maturity_years(value: object) -> int | None:
    text = str(value or "").lower()
    if any(token in text for token in ("bill", "frn", "tips", "inflation", "floating rate")):
        return None
    match = re.search(r"(\d+)\s*[- ]?\s*year", text)
    years = int(match.group(1)) if match else None
    return years if years in MATURITIES else None


# Stable test-facing name retained for the preregistered maturity parser.
parse_maturity_years = maturity_years


def fetch_auctions() -> tuple[list[dict], dict, str, list[str]]:
    status, body, probe_url = get_bytes(AUCTION_API, {"page[size]": 1, "page[number]": 1})
    if status != 200:
        raise RuntimeError(f"Treasury schema probe HTTP {status}: {body[:300]!r}")
    sample = json.loads(body.decode("utf-8-sig")).get("data", [])
    if not sample:
        raise RuntimeError("Treasury schema probe returned no rows")
    schema = choose_schema(set(sample[0]))
    fields = ",".join(dict.fromkeys(value for value in schema.values() if value))
    date_field = str(schema["date"])
    base = {
        "fields": fields,
        "filter": f"{date_field}:gte:1979-01-01,{date_field}:lte:{END}",
        "sort": date_field,
        "page[size]": 1000,
    }
    rows, urls, digest = [], [probe_url], hashlib.sha256()
    for page in range(1, 21):
        params = dict(base, **{"page[number]": page})
        code, raw, url = get_bytes(AUCTION_API, params)
        if code != 200:
            raise RuntimeError(f"Treasury page {page} HTTP {code}: {raw[:300]!r}")
        digest.update(raw)
        urls.append(url)
        batch = json.loads(raw.decode("utf-8-sig")).get("data", [])
        if not batch:
            break
        rows.extend(batch)
        if len(batch) < 1000:
            break
    else:
        raise RuntimeError("Treasury pagination exceeded 20 pages")
    return rows, schema, digest.hexdigest(), urls


def fetch_fred(series_id: str) -> tuple[dict[str, float], str, str]:
    code, raw, url = get_bytes(FRED_CSV, {"id": series_id, "cosd": START, "coed": END})
    if code != 200:
        raise RuntimeError(f"FRED {series_id} HTTP {code}: {raw[:200]!r}")
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig")))
    header = next(reader, None)
    if not header or len(header) < 2:
        raise RuntimeError(f"FRED {series_id} returned an invalid CSV header")
    values = {}
    for row in reader:
        if len(row) < 2 or not row[1].strip() or row[1].strip() == ".":
            continue
        try:
            date.fromisoformat(row[0].strip())
            value = float(row[1])
        except ValueError:
            continue
        if math.isfinite(value):
            values[row[0].strip()] = value
    return values, hashlib.sha256(raw).hexdigest(), url


def normalize(rows: list[dict], schema: dict) -> tuple[list[dict], int, int]:
    output, seen_nominal, seen_valid, nominal, valid = [], set(), set(), 0, 0
    for row in rows:
        typ = str(row.get(schema["type"], "")).lower().strip()
        desc = str(row.get(schema["description"], "")).lower() if schema["description"] else ""
        flag = str(row.get(schema["inflation_flag"], "")).lower() if schema["inflation_flag"] else ""
        if not (typ.startswith("note") or typ.startswith("bond")):
            continue
        if "tips" in desc or "inflation" in desc or flag in {"true", "1", "yes", "y"}:
            continue
        term = maturity_years(row.get(schema["term"]))
        if term is None:
            continue
        try:
            day = date.fromisoformat(str(row.get(schema["date"], ""))[:10]).isoformat()
        except ValueError:
            continue
        if not START <= day <= END:
            continue
        cusip = str(row.get(schema["cusip"], "")).strip()
        if not cusip:
            continue
        key = (cusip, day)
        if key not in seen_nominal:
            nominal += 1
            seen_nominal.add(key)
        try:
            btc = float(str(row.get(schema["bid_to_cover"], "")).replace(",", ""))
        except ValueError:
            continue
        if not math.isfinite(btc) or btc <= 0 or key in seen_valid:
            continue
        valid += 1
        seen_valid.add(key)
        output.append({"date": day, "term": term, "btc": btc, "cusip": cusip})
    return sorted(output, key=lambda x: (x["date"], x["term"])), nominal, valid


def run() -> dict:
    result = {
        "hypothesis_id": HYPOTHESIS_ID,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "execution_status": "COMPLETED",
        "source_acceptance": "NOT_ACCEPTED",
        "window": {"start": START, "end": END},
        "auction_api": AUCTION_API,
        "fred_csv": FRED_CSV,
        "maturity_series": {str(k): v for k, v in MATURITIES.items()},
        "limitations": [
            "The legacy Treasury auction endpoint is used for long history; the replacement table's historical backfill is incomplete.",
            "Only metadata and SHA-256 hashes are retained; raw market data is not committed.",
            "The Treasury endpoint does not expose historical vintages, so revisions cannot be reconstructed independently.",
            "Constant-maturity yields are maturity-bucket proxies, not the specific auctioned security's secondary-market yield.",
        ],
        "errors": [],
    }
    try:
        raw_rows, schema, auction_hash, urls = fetch_auctions()
        events, nominal, valid = normalize(raw_rows, schema)
        result.update({
            "auction_schema": schema,
            "auction_raw_rows": len(raw_rows),
            "auction_nominal_candidates": nominal,
            "auction_positive_bid_to_cover_rows": valid,
            "auction_positive_bid_to_cover_fraction": valid / nominal if nominal else 0.0,
            "auction_unique_events": len(events),
            "auction_sha256": auction_hash,
            "auction_request_urls": urls,
            "auction_first_date": min((x["date"] for x in events), default=None),
            "auction_last_date": max((x["date"] for x in events), default=None),
        })
        series_meta, matched = {}, {}
        for term, series_id in MATURITIES.items():
            try:
                values, digest, url = fetch_fred(series_id)
                days = sorted(values)
                positions = {day: i for i, day in enumerate(days)}
                matched[str(term)] = sum(1 for event in events if event["term"] == term and event["date"] in positions and positions[event["date"]] + 5 < len(days))
                weekdays = 0
                if days:
                    cursor, end_day = date.fromisoformat(days[0]), date.fromisoformat(days[-1])
                    while cursor <= end_day:
                        weekdays += int(cursor.weekday() < 5)
                        cursor += timedelta(days=1)
                series_meta[str(term)] = {
                    "series_id": series_id,
                    "observations": len(values),
                    "weekday_observation_fraction_including_holidays": len(values) / weekdays if weekdays else 0.0,
                    "first_date": days[0] if days else None,
                    "last_date": days[-1] if days else None,
                    "sha256": digest,
                    "request_url": url,
                }
            except Exception as exc:
                matched[str(term)] = 0
                series_meta[str(term)] = {"series_id": series_id, "error": str(exc)}
                result["errors"].append(f"FRED {series_id}: {exc}")
        eligible = [str(term) for term in MATURITIES if matched.get(str(term), 0) >= 25 and series_meta.get(str(term), {}).get("observations", 0) >= 1000]
        total_matched = sum(matched.get(term, 0) for term in eligible)
        common_latest = min((series_meta[t]["last_date"] for t in eligible), default=None)
        today = datetime.now(timezone.utc).date()
        latest_auction = result.get("auction_last_date")
        fresh_fred = bool(common_latest and (today - date.fromisoformat(common_latest)).days <= 7)
        fresh_auction = bool(latest_auction and (today - date.fromisoformat(latest_auction)).days <= 45)
        ratio_fraction = result["auction_positive_bid_to_cover_fraction"]
        checks = {
            "four_or_more_maturities_with_25_matched_events_and_1000_yield_observations": len(eligible) >= 4,
            "250_or_more_events_with_same_day_and_five_future_yield_observations": total_matched >= 250,
            "95_percent_or_more_positive_bid_to_cover_values": ratio_fraction >= 0.95,
            "common_fred_data_fresh_within_seven_days": fresh_fred,
            "latest_auction_fresh_within_45_days": fresh_auction,
        }
        result.update({
            "fred_series": series_meta,
            "matched_events_by_maturity": matched,
            "eligible_maturities_years": [int(x) for x in eligible],
            "matched_events_total_eligible": total_matched,
            "common_latest_fred_date": common_latest,
            "acceptance_checks": checks,
            "source_acceptance": "ACCEPTED" if all(checks.values()) else "NOT_ACCEPTED",
        })
        if not all(checks.values()):
            result["errors"].append("One or more frozen source-acceptance thresholds were not met.")
    except Exception as exc:
        result["execution_status"] = "ERROR"
        result["errors"].append(f"{type(exc).__name__}: {exc}")
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = run()
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    summary = "# Treasury auction-demand source preflight\n\n" + "\n".join(
        f"- {key}: {result.get(key)}" for key in ("hypothesis_id", "execution_status", "source_acceptance", "auction_unique_events", "eligible_maturities_years", "matched_events_total_eligible", "auction_last_date", "common_latest_fred_date", "errors")
    ) + "\n"
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as handle:
            handle.write(summary)
    print(summary, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
