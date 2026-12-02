#!/usr/bin/env python3
"""Read-only NY Fed SOFR-volume / EFFR-SOFR basis source-feasibility preflight."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
import time
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

CANDIDATE_ID = "QFR-2026-12-02-NYFED-SOFR-VOLUME-ANOMALY-EFFR-SOFR-BASIS-RV-01"
SOFR_URL = "https://markets.newyorkfed.org/api/rates/secured/sofr/search.json"
EFFR_URL = "https://markets.newyorkfed.org/api/rates/unsecured/effr/search.json"
SOFR_PAGE = "https://www.newyorkfed.org/markets/reference-rates/sofr"
EFFR_PAGE = "https://www.newyorkfed.org/markets/reference-rates/effr"
PUBLICATION_POLICY = "https://www.newyorkfed.org/markets/reference-rates/additional-information-about-reference-rates"
API_DOCS = "https://markets.newyorkfed.org/static/docs/markets-api.html"
START_DATE = "2018-04-02"
END_DATE = "2026-12-01"
TIMEOUT_SECONDS = 45
MAX_BYTES = 30_000_000
MIN_SOFR_ROWS = 1500
MIN_EFFR_ROWS = 1500
MIN_PAIRED_ROWS = 1400
MIN_ORIGINS = 300
MIN_VOLUME_COVERAGE = 0.99
MIN_PAIRED_COVERAGE = 0.99


def build_url(base: str, start_date: str = START_DATE, end_date: str = END_DATE) -> str:
    return base + "?" + urlencode({"startDate": start_date, "endDate": end_date})


def fetch_bytes(url: str, timeout: int = TIMEOUT_SECONDS) -> dict:
    transient = {429, 500, 502, 503, 504}
    for attempt in range(2):
        request = Request(url, headers={
            "User-Agent": "QFR-public-research/1.0 (read-only NY Fed source feasibility)",
            "Accept": "application/json",
        })
        try:
            with urlopen(request, timeout=timeout) as response:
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


def fetch_json(url: str, fetcher=fetch_bytes) -> tuple[object, dict, bytes]:
    response = fetcher(url)
    if response.get("status") != 200:
        raise RuntimeError(f"HTTP {response.get('status')} for {url}")
    body = response["body"]
    payload = json.loads(body.decode("utf-8"))
    headers = {str(k).lower(): v for k, v in response.get("headers", {}).items()}
    meta = {
        "url": response.get("url", url),
        "http_status": response["status"],
        "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
        "content_type": headers.get("content-type"),
        "last_modified": headers.get("last-modified"),
        "etag": headers.get("etag"),
    }
    return payload, meta, body


def _number(raw, field: str, *, positive: bool = False) -> float | None:
    if raw is None or str(raw).strip().upper() in ("", "NA", "N/A", "NULL"):
        return None
    value = float(raw)
    if not math.isfinite(value):
        raise ValueError(f"non-finite {field}")
    if positive and value <= 0:
        raise ValueError(f"non-positive {field}")
    return value


def _truthy_revision(raw) -> bool:
    return str(raw).strip().lower() not in ("", "0", "false", "n", "no", "none", "null")


def parse_rate_rows(payload: object, expected_type: str, *, need_volume: bool) -> tuple[dict[date, dict], dict]:
    if not isinstance(payload, dict) or not isinstance(payload.get("refRates"), list):
        raise ValueError(f"NY Fed {expected_type} response lacks a refRates list")
    rows: dict[date, dict] = {}
    invalid = 0
    revision_flagged = 0
    revision_field_present = 0
    volume_missing = 0
    for item in payload["refRates"]:
        if not isinstance(item, dict):
            invalid += 1
            continue
        row_type = str(item.get("type", "")).upper()
        if row_type != expected_type.upper():
            continue
        try:
            day = date.fromisoformat(str(item["effectiveDate"]))
            rate = _number(item.get("percentRate"), "percentRate")
            if rate is None:
                raise ValueError("missing percentRate")
            volume = _number(item.get("volumeInBillions"), "volumeInBillions", positive=True) if need_volume else None
        except (KeyError, TypeError, ValueError, OverflowError) as exc:
            invalid += 1
            if invalid <= 3:
                raise ValueError(f"invalid {expected_type} row: {type(exc).__name__}: {exc}") from exc
            continue
        if day in rows:
            raise ValueError(f"duplicate {expected_type} effective date {day.isoformat()}")
        if need_volume and volume is None:
            volume_missing += 1
        if "revisionIndicator" in item:
            revision_field_present += 1
            if _truthy_revision(item.get("revisionIndicator")):
                revision_flagged += 1
        rows[day] = {
            "rate": rate,
            "volume_in_billions": volume,
            "revision_indicator": item.get("revisionIndicator"),
            "revision_field_present": "revisionIndicator" in item,
        }
    if invalid:
        raise ValueError(f"{expected_type} response contains {invalid} invalid rows")
    ordered = sorted(rows)
    summary = {
        "rows": len(rows),
        "first_date": ordered[0].isoformat() if ordered else None,
        "last_date": ordered[-1].isoformat() if ordered else None,
        "invalid_rows": invalid,
        "revision_field_present_rows": revision_field_present,
        "revision_flagged_rows": revision_flagged,
    }
    if need_volume:
        summary["volume_missing_rows"] = volume_missing
        summary["volume_coverage"] = (len(rows) - volume_missing) / len(rows) if rows else 0.0
        summary["volume_units"] = "USD billions, rounded as published by the NY Fed"
    return rows, summary


def _rolling_volume_anomaly(sofr_dates: list[date], sofr: dict[date, dict], index: int, lookback: int = 26) -> float | None:
    day = sofr_dates[index]
    current = sofr[day]["volume_in_billions"]
    if current is None or current <= 0:
        return None
    prior_same_weekday = [
        prior for prior in sofr_dates[:index]
        if prior.weekday() == day.weekday() and sofr[prior]["volume_in_billions"] is not None
        and sofr[prior]["volume_in_billions"] > 0
    ][-lookback:]
    if len(prior_same_weekday) != lookback:
        return None
    baseline = statistics.median(math.log(sofr[prior]["volume_in_billions"]) for prior in prior_same_weekday)
    return abs(math.log(current) - baseline)


def calendar_review(sofr_dates: list[date], effr_dates: list[date]) -> dict:
    sofr_set, effr_set = set(sofr_dates), set(effr_dates)
    def gaps(values: list[date]) -> list[dict]:
        return [
            {"from": left.isoformat(), "to": right.isoformat(), "calendar_days": (right - left).days}
            for left, right in zip(values, values[1:])
            if (right - left).days > 3
        ]
    sofr_gaps = gaps(sorted(sofr_dates))
    effr_gaps = gaps(sorted(effr_dates))
    effr_only = sorted(effr_set - sofr_set)
    sofr_only = sorted(sofr_set - effr_set)
    return {
        "effr_only_dates": [day.isoformat() for day in effr_only],
        "sofr_only_dates": [day.isoformat() for day in sofr_only],
        "sofr_gaps_over_three_calendar_days": sofr_gaps,
        "effr_gaps_over_three_calendar_days": effr_gaps,
        "sofr_max_gap_calendar_days": max(((b - a).days for a, b in zip(sorted(sofr_dates), sorted(sofr_dates)[1:])), default=0),
        "effr_max_gap_calendar_days": max(((b - a).days for a, b in zip(sorted(effr_dates), sorted(effr_dates)[1:])), default=0),
        "no_gap_over_four_calendar_days": not any(
            gap["calendar_days"] > 4 for gap in sofr_gaps + effr_gaps
        ),
        "interpretation": (
            "EFFR and Treasury repo reference rates follow different publication calendars. "
            "EFFR-only dates are retained in the audit and excluded from paired basis construction; "
            "no SOFR-only dates are accepted for this candidate."
        ),
        "documented_examples": {
            "2018-12-05": "https://www.newyorkfed.org/markets/opolicy/operating_policy_181204",
            "2026-04-03": "https://www.newyorkfed.org/markets/opolicy/operating_policy_260312a",
            "2026-07-03": "https://www.newyorkfed.org/markets/opolicy/operating_policy_260618a",
        },
    }


def construct_forecast_origins(sofr: dict[date, dict], effr: dict[date, dict]) -> tuple[list[dict], dict]:
    sofr_dates = sorted(sofr)
    effr_dates = sorted(effr)
    sofr_set, effr_set = set(sofr_dates), set(effr_dates)
    common_dates = sorted(sofr_set & effr_set)
    union_dates = sorted(sofr_set | effr_set)
    basis = {day: (sofr[day]["rate"] - effr[day]["rate"]) * 100.0 for day in common_dates}
    basis_changes = {
        common_dates[i]: basis[common_dates[i]] - basis[common_dates[i - 1]]
        for i in range(1, len(common_dates))
    }
    sofr_index = {day: i for i, day in enumerate(sofr_dates)}
    basis_index = {day: i for i, day in enumerate(common_dates)}
    candidates = []
    exclusions = {
        "insufficient_same_weekday_volume_history": 0,
        "missing_or_invalid_volume": 0,
        "insufficient_publication_lag_calendar": 0,
        "insufficient_target_horizon": 0,
        "target_not_strictly_future": 0,
        "target_calendar_gap": 0,
        "insufficient_baseline_history": 0,
        "baseline_calendar_gap": 0,
    }
    for i, feature_date in enumerate(sofr_dates):
        anomaly = _rolling_volume_anomaly(sofr_dates, sofr, i)
        if anomaly is None:
            if sofr[feature_date]["volume_in_billions"] is None:
                exclusions["missing_or_invalid_volume"] += 1
            else:
                exclusions["insufficient_same_weekday_volume_history"] += 1
            continue
        if i + 2 >= len(sofr_dates):
            exclusions["insufficient_publication_lag_calendar"] += 1
            continue
        publication_date = sofr_dates[i + 1]
        feature_available_date = sofr_dates[i + 2]
        # At 08:00 ET on feature_available_date, EFFR for publication_date
        # is not yet available (it is published around 09:00 ET). The latest
        # fully paired basis observation is therefore feature_date.
        prior_basis_dates = [day for day in common_dates if day <= feature_date]
        if len(prior_basis_dates) < 23 or prior_basis_dates[-1] != feature_date:
            exclusions["insufficient_baseline_history"] += 1
            continue
        prior_basis_dates = prior_basis_dates[-23:]
        prior_sofr_indices = [sofr_index.get(day) for day in prior_basis_dates]
        if any(value is None for value in prior_sofr_indices) or any(
            prior_sofr_indices[j] != prior_sofr_indices[j - 1] + 1
            for j in range(1, len(prior_sofr_indices))
        ):
            exclusions["baseline_calendar_gap"] += 1
            continue
        prior_changes = [basis_changes[day] for day in prior_basis_dates[1:]]
        if len(prior_changes) != 22:
            exclusions["insufficient_baseline_history"] += 1
            continue
        rv1 = prior_changes[-1] ** 2
        rv5 = sum(value ** 2 for value in prior_changes[-5:])
        rv22 = sum(value ** 2 for value in prior_changes[-22:])
        future_basis_dates = [day for day in common_dates if day > feature_available_date]
        if len(future_basis_dates) < 6:
            exclusions["insufficient_target_horizon"] += 1
            continue
        target_dates = future_basis_dates[:6]
        if target_dates[0] <= feature_available_date:
            exclusions["target_not_strictly_future"] += 1
            continue
        # The six target dates must be adjacent in the SOFR effective-date calendar
        # and all six must have an EFFR observation.
        target_sofr_indices = [sofr_index.get(day) for day in target_dates]
        if any(value is None for value in target_sofr_indices) or any(
            target_sofr_indices[j] != target_sofr_indices[j - 1] + 1 for j in range(1, 6)
        ):
            exclusions["target_calendar_gap"] += 1
            continue
        target_changes = [
            basis[target_dates[j]] - basis[target_dates[j - 1]]
            for j in range(1, 6)
        ]
        if len(target_changes) != 5:
            exclusions["insufficient_target_horizon"] += 1
            continue
        target_rv = sum(value ** 2 for value in target_changes)
        candidates.append({
            "feature_date": feature_date.isoformat(),
            "publication_date": publication_date.isoformat(),
            "feature_available_date": feature_available_date.isoformat(),
            "target_first_effective_date": target_dates[0].isoformat(),
            "target_last_effective_date": target_dates[-1].isoformat(),
            "volume_anomaly_abs_log": anomaly,
            "baseline_rv1_bps2": rv1,
            "baseline_rv5_bps2": rv5,
            "baseline_rv22_bps2": rv22,
            "future_basis_rv5_bps2": target_rv,
            "target_dates": [day.isoformat() for day in target_dates],
        })
    # Keep only origins with disjoint five-change target intervals. Adjacent
    # windows may share a boundary observation but never a return interval.
    nonoverlap = []
    previous_end = None
    for row in candidates:
        first = date.fromisoformat(row["target_first_effective_date"])
        last = date.fromisoformat(row["target_last_effective_date"])
        if previous_end is None or first >= previous_end:
            nonoverlap.append(row)
            previous_end = last
    summary = {
        "sofr_rows": len(sofr_dates),
        "effr_rows": len(effr_dates),
        "paired_basis_rows": len(common_dates),
        "calendar_review": calendar_review(sofr_dates, effr_dates),
        "date_union_rows": len(union_dates),
        "paired_coverage": len(common_dates) / len(union_dates) if union_dates else 0.0,
        "basis_first_date": common_dates[0].isoformat() if common_dates else None,
        "basis_last_date": common_dates[-1].isoformat() if common_dates else None,
        "candidate_origins_before_nonoverlap": len(candidates),
        "nonoverlapping_origins": len(nonoverlap),
        "first_origin": nonoverlap[0]["feature_date"] if nonoverlap else None,
        "last_origin": nonoverlap[-1]["feature_date"] if nonoverlap else None,
        "first_target_date": nonoverlap[0]["target_first_effective_date"] if nonoverlap else None,
        "last_target_date": nonoverlap[-1]["target_last_effective_date"] if nonoverlap else None,
        "exclusions": exclusions,
        "target_definition": "sum of five squared daily changes in (SOFR-EFFR), basis-point units, over six consecutive paired effective dates",
        "feature_definition": "absolute log SOFR volume deviation from median of prior 26 same-weekday SOFR observations",
        "availability_rule": "SOFR value date t published next NY Fed business day about 08:00 ET; allow same-day revisions through about 14:30 ET; feature available one further business day later; target effective dates strictly after that availability date",
    }
    return nonoverlap, summary


def run_preflight(
    source_sha: str,
    run_id: str,
    source_comment_id: str,
    source_control_pr: str,
    source_actor: str,
    fetcher=fetch_bytes,
    start_date: str = START_DATE,
    end_date: str = END_DATE,
) -> dict:
    started = datetime.now(timezone.utc)
    sofr_url = build_url(SOFR_URL, start_date, end_date)
    effr_url = build_url(EFFR_URL, start_date, end_date)
    sofr_payload, sofr_meta, sofr_body = fetch_json(sofr_url, fetcher)
    effr_payload, effr_meta, effr_body = fetch_json(effr_url, fetcher)
    sofr, sofr_summary = parse_rate_rows(sofr_payload, "SOFR", need_volume=True)
    effr, effr_summary = parse_rate_rows(effr_payload, "EFFR", need_volume=False)
    origins, alignment = construct_forecast_origins(sofr, effr)

    technical_gates = {
        "sofr_minimum_rows": len(sofr) >= MIN_SOFR_ROWS,
        "effr_minimum_rows": len(effr) >= MIN_EFFR_ROWS,
        "paired_minimum_rows": alignment["paired_basis_rows"] >= MIN_PAIRED_ROWS,
        "paired_coverage": alignment["paired_coverage"] >= MIN_PAIRED_COVERAGE,
        "no_sofr_only_dates": not alignment["calendar_review"]["sofr_only_dates"],
        "no_unexplained_multi_day_gaps": alignment["calendar_review"]["no_gap_over_four_calendar_days"],
        "volume_coverage": sofr_summary["volume_coverage"] >= MIN_VOLUME_COVERAGE,
        "nonoverlapping_origin_count": len(origins) >= MIN_ORIGINS,
        "strict_future_target_alignment": all(
            row["target_first_effective_date"] > row["feature_available_date"] for row in origins
        ),
        "exactly_five_target_changes": all(
            len(row["target_dates"]) == 6 for row in origins
        ),
    }
    acceptance = "PROVISIONAL_ACCEPTED" if all(technical_gates.values()) else "NOT_ACCEPTED"
    finished = datetime.now(timezone.utc)
    return {
        "candidate_id": CANDIDATE_ID,
        "execution_status": "COMPLETED",
        "source_acceptance": acceptance,
        "evidence_tier": "PROVISIONAL" if acceptance == "PROVISIONAL_ACCEPTED" else "INCONCLUSIVE",
        "source_sha": source_sha,
        "run_id": str(run_id),
        "source_comment_id": str(source_comment_id),
        "source_control_pr": str(source_control_pr),
        "source_actor": source_actor,
        "started_at_utc": started.isoformat().replace("+00:00", "Z"),
        "finished_at_utc": finished.isoformat().replace("+00:00", "Z"),
        "requested_interval": {"start": start_date, "end": end_date},
        "sources": {
            "sofr": {**sofr_meta, **sofr_summary, "page": SOFR_PAGE},
            "effr": {**effr_meta, **effr_summary, "page": EFFR_PAGE},
        },
        "alignment": alignment,
        "technical_gates": technical_gates,
        "limitations": [
            "The New York Fed publishes SOFR for the prior business-day value date at approximately 08:00 ET and EFFR at approximately 09:00 ET.",
            "The NY Fed may republish SOFR and its summary statistics, and EFFR, around 14:30 ET on the same day.",
            "SOFR summary statistics may be updated on a lagged quarterly basis and may differ from the original publication.",
            "The historical Markets API is a current snapshot, not an immutable archive of every original SOFR volume and EFFR/SOFR first publication; retrospective revisions cannot be ruled out.",
            "The feature and target therefore cannot support an independently validated point-in-time claim from this historical snapshot alone.",
            "The candidate is forecast-only; no causal, PnL, trading-edge or live-use claim is authorized.",
        ],
        "policy_sources": {
            "sofr": SOFR_PAGE,
            "effr": EFFR_PAGE,
            "publication_and_revisions": PUBLICATION_POLICY,
            "api_documentation": API_DOCS,
        },
        "raw_bodies": {
            "sofr_sha256": hashlib.sha256(sofr_body).hexdigest(),
            "effr_sha256": hashlib.sha256(effr_body).hexdigest(),
            "retention": "30-day Actions artifact; raw bodies are not committed to Git",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--source-comment-id", required=True)
    parser.add_argument("--source-control-pr", required=True)
    parser.add_argument("--source-actor", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--raw-dir", required=True)
    args = parser.parse_args()
    output = Path(args.output)
    raw_dir = Path(args.raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    try:
        # Keep raw source bodies for a short audit window before parsing.
        bodies = {}
        def capture(url):
            response = fetch_bytes(url)
            name = "sofr.json" if "/sofr/" in url else "effr.json"
            (raw_dir / name).write_bytes(response["body"])
            bodies[name] = response["body"]
            return response
        result = run_preflight(
            args.source_sha, args.run_id, args.source_comment_id,
            args.source_control_pr, args.source_actor, fetcher=capture,
        )
        output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps({
            "execution_status": result["execution_status"],
            "source_acceptance": result["source_acceptance"],
            "technical_gates": result["technical_gates"],
            "alignment": result["alignment"],
        }, indent=2, sort_keys=True))
        return 0
    except Exception as exc:
        error = {
            "candidate_id": CANDIDATE_ID,
            "execution_status": "ERROR",
            "source_acceptance": "NOT_ACCEPTED",
            "source_sha": args.source_sha,
            "run_id": str(args.run_id),
            "error_type": type(exc).__name__,
            "error": str(exc),
            "finished_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        }
        output.write_text(json.dumps(error, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps(error, indent=2, sort_keys=True))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
