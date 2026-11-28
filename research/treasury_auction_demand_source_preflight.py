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
FRED_TIMEOUT_SECONDS = 60
START, END = "2000-01-01", "2026-11-27"
MATURITIES = {2: "DGS2", 3: "DGS3", 5: "DGS5", 7: "DGS7", 10: "DGS10", 20: "DGS20", 30: "DGS30"}


def get_bytes(url: str, params: dict | None = None, *, timeout_seconds: int = 30) -> tuple[int, bytes, str]:
    full = url + ("?" + urlencode(params, safe=":,()") if params else "")
    req = Request(full, headers={"User-Agent": "QFR-public-research/1.0", "Accept": "application/json,text/csv,*/*"})
    try:
        with urlopen(req, timeout=timeout_seconds) as response:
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

    # Reopenings must be assigned to their original benchmark tenor, not their
    # shortened remaining term at the reopening auction.
    return {
        "date": pick(("auction_date", "comp_auction_close_date")),
        "type": pick(("security_type",)),
        "term": pick(("original_security_term",)),
        "auction_term": pick(("security_term",), False),
        "bid_to_cover": pick(("bid_to_cover_ratio",)),
        "cusip": pick(("cusip",)),
        "description": pick(("security_desc", "security_description"), False),
        "inflation_flag": pick(("inflation_index_security", "inflation_protected")),
        "floating_flag": pick(("floating_rate",)),
    }

def maturity_years(value: object) -> int | None:
    text = str(value or "").lower()
    if any(token in text for token in ("bill", "frn", "tips", "inflation", "floating rate")):
        return None
    match = re.fullmatch(r"\s*(\d+)\s*[- ]?\s*year(?:\s+(?:note|bond))?\s*", text)
    years = int(match.group(1)) if match else None
    return years if years in MATURITIES else None


# Stable test-facing name retained for the preregistered maturity parser.
parse_maturity_years = maturity_years


def fetch_auctions() -> tuple[list[dict], dict, str, list[str], dict]:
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
        "filter": f"{date_field}:gte:{START},{date_field}:lte:{END}",
        "sort": date_field,
        "page[size]": 1000,
    }

    first_params = dict(base, **{"page[number]": 1})
    code, first_raw, first_url = get_bytes(AUCTION_API, first_params)
    if code != 200:
        raise RuntimeError(f"Treasury page 1 HTTP {code}: {first_raw[:300]!r}")
    first_payload = json.loads(first_raw.decode("utf-8-sig"))
    first_meta = first_payload.get("meta", {})
    try:
        total_pages = int(first_meta.get("total-pages", first_meta.get("total_pages", 0)))
        total_count = int(first_meta.get("total-count", first_meta.get("total_count", -1)))
    except (TypeError, ValueError) as exc:
        raise RuntimeError(f"Treasury pagination metadata is invalid: {first_meta}") from exc
    if total_pages < 1 or total_count < 0:
        raise RuntimeError(f"Treasury pagination metadata is incomplete: {first_meta}")
    if total_pages > 20:
        raise RuntimeError(f"Treasury pagination requires {total_pages} pages; bounded maximum is 20")

    rows: list[dict] = []
    urls = [probe_url]
    digest = hashlib.sha256()
    page_counts: list[int] = []
    for page in range(1, total_pages + 1):
        if page == 1:
            page_code, raw, url = code, first_raw, first_url
            payload = first_payload
        else:
            params = dict(base, **{"page[number]": page})
            page_code, raw, url = get_bytes(AUCTION_API, params)
            if page_code != 200:
                raise RuntimeError(f"Treasury page {page} HTTP {page_code}: {raw[:300]!r}")
            payload = json.loads(raw.decode("utf-8-sig"))

        meta = payload.get("meta", {})
        try:
            page_total = int(meta.get("total-pages", meta.get("total_pages", -1)))
        except (TypeError, ValueError):
            page_total = -1
        if page_total != total_pages:
            raise RuntimeError(f"Treasury pagination changed on page {page}: expected {total_pages}, received {page_total}")

        batch = payload.get("data", [])
        if not isinstance(batch, list):
            raise RuntimeError(f"Treasury page {page} has no data array")
        if page < total_pages and len(batch) != 1000:
            raise RuntimeError(f"Treasury page {page} is unexpectedly short: {len(batch)} rows")
        rows.extend(batch)
        digest.update(raw)
        urls.append(url)
        page_counts.append(len(batch))

    if len(rows) != total_count:
        raise RuntimeError(f"Treasury pagination incomplete: expected {total_count} rows, retrieved {len(rows)}")
    pagination = {
        "total_pages": total_pages,
        "expected_total_count": total_count,
        "retrieved_row_count": len(rows),
        "page_row_counts": page_counts,
        "complete": True,
    }
    return rows, schema, digest.hexdigest(), urls, pagination

def fetch_fred(series_id: str) -> tuple[dict[str, float], str, str]:
    code, raw, url = get_bytes(
        FRED_CSV,
        {"id": series_id, "cosd": START, "coed": END},
        timeout_seconds=FRED_TIMEOUT_SECONDS,
    )
    if code != 200:
        raise RuntimeError(f"FRED {series_id} HTTP {code}: {raw[:200]!r}")
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig")))
    header = next(reader, None)
    if not header or len(header) < 2 or header[1].strip() != series_id:
        raise RuntimeError(f"FRED {series_id} returned an invalid CSV header: {header!r}")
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


def normalize(rows: list[dict], schema: dict) -> tuple[list[dict], dict]:
    yes_values = {"yes", "true", "1", "y"}
    no_values = {"no", "false", "0", "n"}
    records: dict[tuple[str, str], dict] = {}
    duplicate_rows = 0
    conflicting_keys: set[tuple[str, str]] = set()
    unclassified_security_rows = 0
    excluded_non_nominal_rows = 0

    for row in rows:
        security_type = str(row.get(schema["type"], "")).lower().strip()
        if security_type not in {"note", "bond"}:
            continue

        description = str(row.get(schema["description"], "")).lower() if schema.get("description") else ""
        inflation_raw = str(row.get(schema["inflation_flag"], "")).lower().strip()
        floating_raw = str(row.get(schema["floating_flag"], "")).lower().strip()

        # Explicit source flags govern classification; descriptions are retained
        # for auditability but never substitute for missing/ambiguous flags.
        if inflation_raw in yes_values or floating_raw in yes_values:
            excluded_non_nominal_rows += 1
            continue
        if inflation_raw not in no_values or floating_raw not in no_values:
            unclassified_security_rows += 1
            continue
        if ("tips" in description or "inflation-protected" in description) or (
            "floating rate" in description and floating_raw in no_values
        ):
            unclassified_security_rows += 1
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
        try:
            btc = float(str(row.get(schema["bid_to_cover"], "")).replace(",", ""))
        except (TypeError, ValueError):
            btc = None
        if btc is not None and (not math.isfinite(btc) or btc <= 0):
            btc = None

        key = (cusip, day)
        candidate = {"date": day, "term": term, "btc": btc, "cusip": cusip}
        if key in records:
            duplicate_rows += 1
            if records[key] != candidate:
                conflicting_keys.add(key)
            continue
        records[key] = candidate

    events = [
        value for key, value in records.items()
        if key not in conflicting_keys and value["btc"] is not None
    ]
    events.sort(key=lambda x: (x["date"], x["term"], x["cusip"]))
    stats = {
        "nominal_candidates": len(records),
        "positive_bid_to_cover_rows": sum(value["btc"] is not None for value in records.values()),
        "duplicate_rows": duplicate_rows,
        "conflicting_duplicate_keys": len(conflicting_keys),
        "unclassified_security_rows": unclassified_security_rows,
        "excluded_non_nominal_rows": excluded_non_nominal_rows,
    }
    return events, stats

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
        raw_rows, schema, auction_hash, urls, pagination = fetch_auctions()
        events, auction_stats = normalize(raw_rows, schema)
        nominal = auction_stats["nominal_candidates"]
        valid = auction_stats["positive_bid_to_cover_rows"]
        result.update({
            "auction_schema": schema,
            "auction_raw_rows": len(raw_rows),
            "auction_nominal_candidates": nominal,
            "auction_positive_bid_to_cover_rows": valid,
            "auction_positive_bid_to_cover_fraction": valid / nominal if nominal else 0.0,
            "auction_duplicate_rows": auction_stats["duplicate_rows"],
            "auction_conflicting_duplicate_keys": auction_stats["conflicting_duplicate_keys"],
            "auction_unclassified_security_rows": auction_stats["unclassified_security_rows"],
            "auction_excluded_non_nominal_rows": auction_stats["excluded_non_nominal_rows"],
            "auction_unique_events": len(events),
            "auction_sha256": auction_hash,
            "auction_request_urls": urls,
            "auction_pagination": pagination,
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
            "no_unclassified_nominal_security_rows": result["auction_unclassified_security_rows"] == 0,
            "no_conflicting_duplicate_event_keys": result["auction_conflicting_duplicate_keys"] == 0,
            "complete_auction_pagination": result["auction_pagination"]["complete"],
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


def execution_exit_code(result: dict) -> int:
    # A completed but unaccepted source preflight is valid negative feasibility
    # evidence. A runtime/schema/pagination error is a failed execution.
    return 0 if result.get("execution_status") == "COMPLETED" else 1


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
    return execution_exit_code(result)


if __name__ == "__main__":
    raise SystemExit(main())
