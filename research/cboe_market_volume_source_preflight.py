#!/usr/bin/env python3
"""Bounded, read-only Cboe historical market-volume source preflight."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import re
import statistics
import time
from datetime import date, datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

SOURCE_URL = "https://cdn.cboe.com/resources/us/equities/market-statistics/historical-market-volume/market_history_{year}.csv"
LANDING_URL = "https://www.cboe.com/markets/us/equities/market-statistics/historical-market-volume"
YEARS = tuple(range(2009, 2027))
TIMEOUT_SECONDS = 30
MAX_BYTES = 20_000_000
REQUIRED_COLUMNS = (
    "Day", "Market Participant",
    "Tape A Shares", "Tape B Shares", "Tape C Shares", "Total Shares",
    "Tape A Notional", "Tape B Notional", "Tape C Notional", "Total Notional",
    "Tape A Trade Count", "Tape B Trade Count", "Tape C Trade Count", "Total Trade Count",
)
METRIC_COLUMNS = REQUIRED_COLUMNS[2:]
TAPE_GROUPS = {
    "shares": ("Tape A Shares", "Tape B Shares", "Tape C Shares", "Total Shares"),
    "notional": ("Tape A Notional", "Tape B Notional", "Tape C Notional", "Total Notional"),
    "trade_count": ("Tape A Trade Count", "Tape B Trade Count", "Tape C Trade Count", "Total Trade Count"),
}


def norm_header(value: str) -> str:
    return " ".join(str(value or "").strip().lower().split())


LEGACY_TRF_CODES = {"D", "DQ", "DN", "DB"}


def is_trf_participant(name: str) -> bool:
    upper = str(name or "").strip().upper()
    if "TRF" in upper:
        return True
    match = re.search(r"\\(([A-Z]{1,2})\\)\\s*$", upper)
    return bool(match and match.group(1) in LEGACY_TRF_CODES)


def _quantile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * q
    low = int(math.floor(position))
    high = int(math.ceil(position))
    if low == high:
        return float(ordered[low])
    return float(ordered[low] + (ordered[high] - ordered[low]) * (position - low))


def summarize_values(values: list[float]) -> dict:
    if not values:
        return {"count": 0, "mean": None, "median": None, "p95": None, "minimum": None, "maximum": None}
    return {
        "count": len(values),
        "mean": statistics.fmean(values),
        "median": statistics.median(values),
        "p95": _quantile(values, 0.95),
        "minimum": min(values),
        "maximum": max(values),
    }


def _close(total: float, components: float, exact: bool = False) -> bool:
    tolerance = 1e-6 if exact else max(0.01, abs(total) * 1e-10)
    return abs(total - components) <= tolerance


def parse_year_csv(body: bytes, year: int) -> tuple[dict, list[dict]]:
    text = body.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    headers = reader.fieldnames or []
    header_map = {norm_header(name): name for name in headers}
    missing = [name for name in REQUIRED_COLUMNS if norm_header(name) not in header_map]
    signature = hashlib.sha256("|".join(headers).encode("utf-8")).hexdigest()
    stats = {
        "year": year,
        "header_columns": headers,
        "header_signature_sha256": signature,
        "schema_valid": not missing,
        "missing_required_columns": missing,
        "rows_seen": 0,
        "valid_rows": 0,
        "invalid_rows": 0,
        "cross_year_rows": 0,
        "duplicate_day_participant_keys": 0,
        "tape_reconciliation_failures": 0,
        "distinct_dates": 0,
        "first_date": None,
        "last_date": None,
        "participant_count": 0,
        "participants": [],
        "trf_participants": [],
        "minimum_participants_per_day": None,
        "maximum_participants_per_day": None,
    }
    if missing:
        return stats, []

    seen = set()
    participants = set()
    trf_participants = set()
    daily = {}
    dates = set()

    for row in reader:
        stats["rows_seen"] += 1
        try:
            if None in row:
                raise ValueError("extra CSV fields")
            day = date.fromisoformat(str(row[header_map[norm_header("Day")]]).strip())
            participant = str(row[header_map[norm_header("Market Participant")]]).strip()
            if not participant:
                raise ValueError("empty market participant")
            if day.year != year:
                stats["cross_year_rows"] += 1
                raise ValueError("row date is outside annual file year")
            values = {}
            for column in METRIC_COLUMNS:
                raw = str(row[header_map[norm_header(column)]]).strip()
                value = float(raw)
                if not math.isfinite(value) or value < 0:
                    raise ValueError(f"invalid nonnegative numeric field: {column}")
                values[column] = value
        except (KeyError, TypeError, ValueError, OverflowError):
            stats["invalid_rows"] += 1
            continue

        key = (day.isoformat(), participant)
        if key in seen:
            stats["duplicate_day_participant_keys"] += 1
            continue
        seen.add(key)

        for group, columns in TAPE_GROUPS.items():
            component_sum = sum(values[column] for column in columns[:3])
            if not _close(values[columns[3]], component_sum, exact=(group == "trade_count")):
                stats["tape_reconciliation_failures"] += 1

        participants.add(participant)
        if is_trf_participant(participant):
            trf_participants.add(participant)
        dates.add(day)
        daily.setdefault(day, {})[participant] = values["Total Notional"]
        stats["valid_rows"] += 1

    feature_rows = []
    participant_counts = []
    for day in sorted(daily):
        centers = daily[day]
        total = sum(centers.values())
        if total <= 0:
            continue
        trf_total = sum(value for name, value in centers.items() if is_trf_participant(name))
        exchange_values = [value for name, value in centers.items() if "TRF" not in name.upper()]
        exchange_total = sum(exchange_values)
        participant_counts.append(len(centers))
        feature_rows.append({
            "date": day.isoformat(),
            "trf_notional_share": trf_total / total,
            "all_center_notional_hhi": sum((value / total) ** 2 for value in centers.values()),
            "exchange_only_notional_hhi": (
                sum((value / exchange_total) ** 2 for value in exchange_values) if exchange_total > 0 else None
            ),
        })

    ordered_dates = sorted(dates)
    stats.update({
        "distinct_dates": len(ordered_dates),
        "first_date": ordered_dates[0].isoformat() if ordered_dates else None,
        "last_date": ordered_dates[-1].isoformat() if ordered_dates else None,
        "participant_count": len(participants),
        "participants": sorted(participants),
        "trf_participants": sorted(trf_participants),
        "minimum_participants_per_day": min(participant_counts) if participant_counts else None,
        "maximum_participants_per_day": max(participant_counts) if participant_counts else None,
    })
    return stats, feature_rows


def compare_taxonomies(year_summaries: list[dict]) -> list[dict]:
    ordered = sorted(year_summaries, key=lambda item: item["year"])
    transitions = []
    for previous, current in zip(ordered, ordered[1:]):
        old = set(previous.get("participants", []))
        new = set(current.get("participants", []))
        transitions.append({
            "from_year": previous["year"],
            "to_year": current["year"],
            "previous_participant_count": len(old),
            "current_participant_count": len(new),
            "added_labels": sorted(new - old),
            "removed_labels": sorted(old - new),
            "identity_mapping": "NOT_ESTABLISHED; labels are not stable entity identifiers",
        })
    return transitions


def summarize_feature_preview(feature_rows: list[dict]) -> dict:
    return {
        "daily_observations": len(feature_rows),
        "trf_notional_share": summarize_values([row["trf_notional_share"] for row in feature_rows]),
        "all_center_notional_hhi": summarize_values([row["all_center_notional_hhi"] for row in feature_rows]),
        "exchange_only_notional_hhi": summarize_values([
            row["exchange_only_notional_hhi"] for row in feature_rows
            if row["exchange_only_notional_hhi"] is not None
        ]),
        "interpretation": "Descriptive source diagnostics only; no target, forecast or backtest was evaluated.",
    }


def fetch_bytes(url: str) -> dict:
    transient = {429, 500, 502, 503, 504}
    for attempt in range(2):
        request = Request(url, headers={
            "User-Agent": "QFR-public-research/1.0 (read-only Cboe source feasibility)",
            "Accept": "text/csv,text/plain,*/*",
        })
        try:
            with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                body = response.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES:
                    raise RuntimeError(f"response exceeded {MAX_BYTES} bytes")
                return {
                    "status": response.status,
                    "body": body,
                    "url": response.geturl(),
                    "headers": dict(response.headers.items()),
                }
        except HTTPError as exc:
            if exc.code in transient and attempt == 0:
                time.sleep(1)
                continue
            raise RuntimeError(f"HTTP {exc.code} for {url}") from exc
        except (URLError, TimeoutError) as exc:
            if attempt == 0:
                time.sleep(1)
                continue
            raise RuntimeError(f"network error for {url}: {exc}") from exc
    raise RuntimeError(f"bounded retries exhausted for {url}")


def run_preflight(
    source_sha: str,
    run_id: str,
    source_comment_id: str,
    source_control_pr: str,
    source_actor: str,
    years: tuple[int, ...] = YEARS,
    fetcher=fetch_bytes,
) -> dict:
    if len(source_sha) != 40 or any(ch not in "0123456789abcdef" for ch in source_sha):
        raise ValueError("source_sha must be a lowercase 40-character commit SHA")
    if source_control_pr != "15" or source_actor != "takenthatusernameis-collab":
        raise ValueError("dispatch provenance does not match the fixed control surface")
    if not source_comment_id.isdigit():
        raise ValueError("source_comment_id must be numeric")

    annual_files = []
    all_features = []
    errors = []
    summaries = []
    for year in years:
        url = SOURCE_URL.format(year=year)
        try:
            response = fetcher(url)
            if response["status"] != 200:
                raise RuntimeError(f"HTTP {response['status']}")
            body = response["body"]
            summary, features = parse_year_csv(body, year)
            headers = {str(key).lower(): value for key, value in response.get("headers", {}).items()}
            annual_files.append({
                "year": year,
                "url": response.get("url", url),
                "http_status": response["status"],
                "bytes": len(body),
                "sha256": hashlib.sha256(body).hexdigest(),
                "content_type": headers.get("content-type"),
                "content_length_header": headers.get("content-length"),
                "last_modified_header": headers.get("last-modified"),
                "etag": headers.get("etag"),
                "statistics": summary,
            })
            summaries.append(summary)
            all_features.extend(features)
        except Exception as exc:
            errors.append({"year": year, "url": url, "error": f"{type(exc).__name__}: {exc}"})
            annual_files.append({"year": year, "url": url, "error": errors[-1]["error"]})

    all_downloaded = len(annual_files) == len(years) and not errors
    all_schema_valid = all(item.get("statistics", {}).get("schema_valid") is True for item in annual_files)
    all_rows_valid = all(
        item.get("statistics", {}).get("valid_rows", 0) > 0
        and item.get("statistics", {}).get("invalid_rows", 0) == 0
        and item.get("statistics", {}).get("duplicate_day_participant_keys", 0) == 0
        and item.get("statistics", {}).get("tape_reconciliation_failures", 0) == 0
        and item.get("statistics", {}).get("cross_year_rows", 0) == 0
        for item in annual_files
    )
    transitions = compare_taxonomies(summaries)
    reasons = [
        "historical first-publication time is not established",
        "historical revision and vintage policy is not established",
        "an independently accepted target-market return series is not part of this source-only screen",
        "market-participant labels are not stable entity identifiers; taxonomy transitions require review",
    ]
    if not all_downloaded:
        reasons.append("one or more annual downloads failed")
    if not all_schema_valid:
        reasons.append("one or more annual files do not expose the complete expected schema")
    if not all_rows_valid:
        reasons.append("one or more annual files contain invalid rows, duplicate keys or tape-to-total reconciliation failures")

    return {
        "screen_id": "QFR-CBOE-MARKET-VOLUME-SOURCE-PREFLIGHT",
        "execution_status": "COMPLETED" if all_downloaded else "ERROR",
        "source_acceptance": "NOT_ACCEPTED",
        "backtest_status": "NOT_RUN",
        "hypothesis_status": "NOT_ADMITTED",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": str(run_id),
        "source_commit_sha": source_sha,
        "source_comment_id": source_comment_id,
        "source_control_pr": source_control_pr,
        "source_actor": source_actor,
        "source": {
            "provider": "Cboe Exchange, Inc.",
            "landing_page": LANDING_URL,
            "annual_csv_url_template": SOURCE_URL,
            "claimed_coverage": "January 2009 onward; all U.S. equity exchanges and trade-reporting facilities",
            "publisher_description": "Daily shares, notional value and trade counts by market participant and tape",
            "publisher_caveat": "Data are based on UTDF and CTS consolidated feeds; believed reliable but not guaranteed",
            "trf_classification": "explicit TRF label or terminal legacy market-center code D, DQ, DN or DB",
            "legacy_trf_codes": sorted(LEGACY_TRF_CODES),
            "publication_time": "NOT_ESTABLISHED",
            "revision_vintage_policy": "NOT_ESTABLISHED",
        },
        "requested_years": list(years),
        "downloaded_years": [item["year"] for item in annual_files if "sha256" in item],
        "annual_files": annual_files,
        "taxonomy_transitions": transitions,
        "structural_checks": {
            "all_requested_files_downloaded": all_downloaded,
            "all_expected_columns_present": all_schema_valid,
            "all_rows_valid": all_rows_valid,
            "all_annual_files_have_valid_rows": all_rows_valid,
            "no_unresolved_participant_identity_mapping": False,
        },
        "descriptive_feature_preview": summarize_feature_preview(all_features),
        "execution_errors": errors,
        "source_acceptance_reasons": reasons,
        "raw_csv_persisted": False,
        "no_model_or_backtest_run": True,
    }


def execution_exit_code(result: dict) -> int:
    return 0 if result.get("execution_status") == "COMPLETED" else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--source-comment-id", required=True)
    parser.add_argument("--source-control-pr", required=True)
    parser.add_argument("--source-actor", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    try:
        result = run_preflight(
            args.source_sha, args.run_id, args.source_comment_id,
            args.source_control_pr, args.source_actor,
        )
    except Exception as exc:
        result = {
            "screen_id": "QFR-CBOE-MARKET-VOLUME-SOURCE-PREFLIGHT",
            "execution_status": "ERROR",
            "source_acceptance": "NOT_ACCEPTED",
            "backtest_status": "NOT_RUN",
            "error": f"{type(exc).__name__}: {exc}",
        }
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps(result, indent=2, sort_keys=True))
    return execution_exit_code(result)


if __name__ == "__main__":
    raise SystemExit(main())
