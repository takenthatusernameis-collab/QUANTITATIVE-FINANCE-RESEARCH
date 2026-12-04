"""Read-only, bounded MEXC Futures public-market-data source preflight.

This module deliberately has no configurable host, URL, credential, private API,
account or trading operation. It is an execution-environment probe, not source
acceptance or a strategy backtest.
"""

from __future__ import annotations

import argparse
import datetime as dt
import email.utils
import hashlib
import json
import math
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

BASE_URL = "https://api.mexc.com"
CONTRACT_INFO_PATH = "/api/v1/contract/detail/country"
FUNDING_HISTORY_PATH = "/api/v1/contract/funding_rate/history"
KLINE_PATH_PREFIX = "/api/v1/contract/kline/"
USER_AGENT = "QFR-read-only-source-preflight/1.0"
REQUEST_TIMEOUT_SECONDS = 20
MAX_ATTEMPTS = 3
RETRYABLE_HTTP_STATUSES = {429, 500, 502, 503, 504}


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def sha256_hex(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


def _retry_delay(headers: Any, attempt: int) -> float | None:
    """Honor Retry-After when bounded; decline a retry beyond the task budget."""
    retry_after = headers.get("Retry-After") if headers else None
    if retry_after:
        delay: float | None = None
        try:
            delay = max(0.0, float(retry_after))
        except (TypeError, ValueError):
            try:
                retry_at = email.utils.parsedate_to_datetime(retry_after)
                if retry_at.tzinfo is None:
                    retry_at = retry_at.replace(tzinfo=dt.timezone.utc)
                delay = max(0.0, (retry_at - dt.datetime.now(dt.timezone.utc)).total_seconds())
            except (TypeError, ValueError, OverflowError):
                delay = None
        if delay is not None:
            return delay if delay <= 60.0 else None
    return min(3.0, float(attempt))


def request_json(
    name: str,
    path: str,
    params: dict[str, str] | None,
    raw_dir: Path,
) -> dict[str, Any]:
    """Perform one fixed-host GET, retaining the exact response body and metadata."""
    query = urllib.parse.urlencode(params or {})
    url = f"{BASE_URL}{path}" + (f"?{query}" if query else "")
    request = urllib.request.Request(
        url,
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
        method="GET",
    )
    body = b""
    status_code: int | None = None
    content_type = ""
    error = None
    error_category = None
    attempts = 0
    elapsed_ms = 0
    payload: Any = None

    for attempt in range(1, MAX_ATTEMPTS + 1):
        attempts = attempt
        started = time.monotonic()
        try:
            with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                status_code = int(response.status)
                content_type = response.headers.get("Content-Type", "")
                body = response.read()
            elapsed_ms += round((time.monotonic() - started) * 1000)
            error_category = None
            error = None
            if status_code in RETRYABLE_HTTP_STATUSES and attempt < MAX_ATTEMPTS:
                delay = _retry_delay(response.headers, attempt)
                if delay is None:
                    break
                time.sleep(delay)
                continue
            break
        except urllib.error.HTTPError as exc:
            elapsed_ms += round((time.monotonic() - started) * 1000)
            status_code = int(exc.code)
            content_type = exc.headers.get("Content-Type", "") if exc.headers else ""
            body = exc.read()
            error_category = "exchange_http_error"
            error = f"HTTP {status_code}"
            if status_code in RETRYABLE_HTTP_STATUSES and attempt < MAX_ATTEMPTS:
                delay = _retry_delay(exc.headers, attempt)
                if delay is None:
                    break
                time.sleep(delay)
                continue
            break
        except (urllib.error.URLError, TimeoutError, socket.timeout, OSError) as exc:
            elapsed_ms += round((time.monotonic() - started) * 1000)
            error_category = "network_or_transport_error"
            reason = getattr(exc, "reason", exc)
            error = f"{type(reason).__name__}: {reason}"
            if attempt < MAX_ATTEMPTS:
                time.sleep(min(3.0, float(attempt)))
                continue
            break

    raw_dir.mkdir(parents=True, exist_ok=True)
    body_path = raw_dir / f"{name}.body"
    body_path.write_bytes(body)
    if body:
        try:
            payload = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            error_category = error_category or "invalid_json"
            error = error or f"{type(exc).__name__}: {exc}"

    if status_code is not None and not 200 <= status_code < 300:
        error_category = error_category or "exchange_http_error"
        error = error or f"HTTP {status_code}"

    return {
        "name": name,
        "url": url,
        "method": "GET",
        "status_code": status_code,
        "content_type": content_type,
        "response_bytes": len(body),
        "sha256": sha256_hex(body),
        "raw_body_artifact_path": body_path.name,
        "attempts": attempts,
        "elapsed_ms_total": elapsed_ms,
        "error_category": error_category,
        "error": error,
        "payload": payload,
    }


def api_payload_ok(record: dict[str, Any]) -> bool:
    payload = record.get("payload")
    return (
        isinstance(payload, dict)
        and payload.get("success") is True
        and payload.get("code") in (0, "0")
    )


def contract_rows(data: Any) -> tuple[list[dict[str, Any]], str]:
    if isinstance(data, list):
        return [row for row in data if isinstance(row, dict)], "list"
    if isinstance(data, dict) and isinstance(data.get("symbol"), str):
        return [data], "single_object"
    return [], "unrecognized"


def choose_sample_contract(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    eligible = [
        row for row in rows
        if row.get("futureType") == 1
        and row.get("state") == 0
        and isinstance(row.get("symbol"), str)
        and row["symbol"].strip()
    ]
    if not eligible:
        return None
    eligible.sort(
        key=lambda row: (
            0 if row.get("settleCoin") == "USDT" else 1,
            0 if row.get("quoteCoin") == "USDT" else 1,
            row["symbol"],
        )
    )
    return eligible[0]


def funding_schema_ok(payload: Any, symbol: str) -> bool:
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), dict):
        return False
    data = payload["data"]
    result_list = data.get("resultList")
    if not isinstance(result_list, list):
        return False
    if not isinstance(data.get("totalCount"), int) or data["totalCount"] < 0:
        return False
    if not isinstance(data.get("currentPage"), int) or data["currentPage"] < 1:
        return False
    for row in result_list:
        if not isinstance(row, dict) or row.get("symbol") != symbol:
            return False
        if not isinstance(row.get("fundingRate"), (int, float)) or not math.isfinite(row["fundingRate"]):
            return False
        if not isinstance(row.get("settleTime"), int) or row["settleTime"] <= 0:
            return False
        if not isinstance(row.get("collectCycle"), int) or row["collectCycle"] <= 0:
            return False
    return True


def kline_schema_ok(payload: Any) -> bool:
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), dict):
        return False
    data = payload["data"]
    required = ("time", "open", "close", "high", "low", "vol")
    if any(not isinstance(data.get(key), list) for key in required):
        return False
    lengths = {len(data[key]) for key in required}
    if len(lengths) != 1 or not lengths or next(iter(lengths)) < 1:
        return False
    times = data["time"]
    if any(not isinstance(value, (int, float)) for value in times):
        return False
    if times != sorted(set(times)):
        return False
    for key in ("open", "close", "high", "low", "vol"):
        if any(not isinstance(value, (int, float)) or not math.isfinite(value) for value in data[key]):
            return False
    return True


def classify_endpoint(record: dict[str, Any] | None) -> str:
    """Classify an outcome without treating HTTP access controls as routing failures."""
    if record is None:
        return "not_attempted_dependency_unavailable"
    status = record.get("status_code")
    if status in (401, 403, 451):
        return "access_denied_or_legal_restriction_do_not_bypass"
    if status == 429:
        return "rate_limited_stop_after_bounded_retry"
    if isinstance(status, int) and 500 <= status <= 599:
        return "exchange_server_error_after_bounded_retry"
    if status is None and record.get("error_category") == "network_or_transport_error":
        return "runner_network_or_transport_failure"
    if isinstance(status, int) and 200 <= status < 300:
        if record.get("error_category") == "invalid_json":
            return "http_success_invalid_json"
        return "http_response_received_schema_validation_required"
    if status is not None:
        return "exchange_http_error_no_route_fallback"
    return "request_failed_unknown_classification"


def _safe_endpoint(record: dict[str, Any] | None) -> dict[str, Any] | None:
    if record is None:
        return None
    safe = {key: value for key, value in record.items() if key != "payload"}
    safe["failure_classification"] = classify_endpoint(record)
    return safe


def build_preflight(
    *,
    source_sha: str,
    run_id: str,
    source_comment_id: str,
    source_control_pr: str,
    source_actor: str,
    raw_dir: Path,
) -> dict[str, Any]:
    started_at = utc_now()
    raw_dir.mkdir(parents=True, exist_ok=True)

    catalogue = request_json("contract-catalogue", CONTRACT_INFO_PATH, None, raw_dir)
    catalogue_payload = catalogue.get("payload")
    catalogue_data = catalogue_payload.get("data") if isinstance(catalogue_payload, dict) else None
    rows, catalogue_shape = contract_rows(catalogue_data)
    active_perpetuals = [
        row for row in rows if row.get("futureType") == 1 and row.get("state") == 0
    ]
    sample = choose_sample_contract(rows)

    funding = None
    kline = None
    funding_ok = False
    kline_ok = False
    if sample is not None:
        symbol = sample["symbol"]
        funding = request_json(
            "funding-history",
            FUNDING_HISTORY_PATH,
            {"symbol": symbol, "page_num": "1", "page_size": "5"},
            raw_dir,
        )
        funding_ok = api_payload_ok(funding) and funding_schema_ok(funding["payload"], symbol)

        now_seconds = int(time.time())
        kline = request_json(
            "hourly-kline",
            KLINE_PATH_PREFIX + urllib.parse.quote(symbol, safe="_"),
            {"interval": "Min60", "start": str(now_seconds - 7 * 24 * 60 * 60), "end": str(now_seconds)},
            raw_dir,
        )
        kline_ok = api_payload_ok(kline) and kline_schema_ok(kline["payload"])

    endpoint_records = [catalogue] + ([funding, kline] if funding and kline else [])
    all_http_completed = bool(endpoint_records) and all(
        record.get("status_code") is not None and 200 <= record["status_code"] < 300
        for record in endpoint_records
    )

    quote_settle_groups: dict[str, int] = {}
    for row in rows:
        key = f"{row.get('quoteCoin', 'UNKNOWN')} / {row.get('settleCoin', 'UNKNOWN')}"
        quote_settle_groups[key] = quote_settle_groups.get(key, 0) + 1

    catalogue_api_ok = api_payload_ok(catalogue)
    catalogue_schema_ok = (
        catalogue_api_ok
        and catalogue_shape == "list"
        and bool(rows)
        and isinstance(catalogue_data, list)
        and len(rows) == len(catalogue_data)
    )
    checks = {
        "catalogue_http_2xx": catalogue.get("status_code") is not None and 200 <= catalogue["status_code"] < 300,
        "catalogue_api_success": catalogue_api_ok,
        "catalogue_is_full_list_shape": catalogue_schema_ok,
        "active_perpetual_contracts_present": bool(active_perpetuals),
        "representative_active_perpetual_selected": sample is not None,
        "funding_history_http_api_and_schema_valid": funding_ok,
        "hourly_kline_http_api_and_schema_valid": kline_ok,
    }
    manifest = {
        "schema_version": 1,
        "task": "MEXC perpetual public market-data source preflight",
        "source_commit_sha": source_sha,
        "run_id": str(run_id),
        "source_comment_id": source_comment_id,
        "source_control_pr": source_control_pr,
        "source_actor": source_actor,
        "started_at_utc": started_at,
        "finished_at_utc": utc_now(),
        "execution_environment": "GitHub-hosted Actions runner",
        "runner_fallback_reason": (
            "The agent-side route to the documented public endpoint failed before an HTTP response; "
            "this single fixed-target runner checks an independent execution environment."
        ),
        "base_url": BASE_URL,
        "request_policy": {
            "methods": ["GET"],
            "public_market_data_only": True,
            "credentials_used": False,
            "private_or_account_endpoints_called": False,
            "trading_or_order_endpoints_called": False,
            "retry_policy": {
                "max_attempts": MAX_ATTEMPTS,
                "retryable_http_statuses": sorted(RETRYABLE_HTTP_STATUSES),
                "no_retry_for_access_denied_or_other_nontransient_4xx": True,
            },
        },
        "execution_status": "COMPLETED" if all_http_completed else "FAILED",
        "source_acceptance": "NOT_ACCEPTED",
        "source_acceptance_note": (
            "This bounded route/schema probe does not establish historical completeness, "
            "point-in-time membership, first-publication timing, survivorship treatment, "
            "historical liquidity or defensible execution costs."
        ),
        "catalogue": {
            "response_shape": catalogue_shape,
            "row_count": len(rows),
            "full_catalogue_list_confirmed": catalogue_schema_ok,
            "active_perpetual_count": len(active_perpetuals),
            "quote_settle_group_counts": dict(sorted(quote_settle_groups.items())),
            "representative_contract": None if sample is None else {
                "symbol": sample.get("symbol"),
                "futureType": sample.get("futureType"),
                "state": sample.get("state"),
                "quoteCoin": sample.get("quoteCoin"),
                "settleCoin": sample.get("settleCoin"),
                "createTime": sample.get("createTime"),
                "openingTime": sample.get("openingTime"),
                "makerFeeRate": sample.get("makerFeeRate"),
                "takerFeeRate": sample.get("takerFeeRate"),
                "apiAllowed": sample.get("apiAllowed"),
            },
        },
        "sample_checks": {
            "funding_result_count": (
                len(funding["payload"]["data"].get("resultList", []))
                if funding_ok else None
            ),
            "funding_total_count": (
                funding["payload"]["data"].get("totalCount") if funding_ok else None
            ),
            "funding_collect_cycles_hours": sorted({
                row["collectCycle"] for row in funding["payload"]["data"].get("resultList", [])
            }) if funding_ok else [],
            "kline_interval": "Min60",
            "kline_bar_count": (
                len(kline["payload"]["data"].get("time", [])) if kline_ok else None
            ),
            "kline_window_seconds": 7 * 24 * 60 * 60,
        },
        "checks": checks,
        "endpoints": [_safe_endpoint(record) for record in endpoint_records],
        "failure_classifications": {
            record["name"]: classify_endpoint(record) for record in endpoint_records
        },
        "access_boundary": (
            "Do not route around HTTP 401/403/451, geographic/legal restrictions, "
            "account controls, API terms or authentication requirements. "
            "No proxy, VPN, IP rotation, alternate identity or private endpoint is permitted."
        ),
        "raw_artifact_directory": "mexc-perp-raw/ (see the workflow artifact)",
    }
    return manifest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--source-comment-id", required=True)
    parser.add_argument("--source-control-pr", required=True)
    parser.add_argument("--source-actor", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--raw-dir", type=Path, required=True)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if len(args.source_sha) != 40 or any(ch not in "0123456789abcdef" for ch in args.source_sha):
        raise SystemExit("source SHA must be 40 lowercase hexadecimal characters")
    if not args.source_comment_id.isdigit() or args.source_control_pr != "15":
        raise SystemExit("invalid control-PR provenance")
    if args.source_actor != "takenthatusernameis-collab":
        raise SystemExit("unauthorized source actor")

    manifest = build_preflight(
        source_sha=args.source_sha,
        run_id=args.run_id,
        source_comment_id=args.source_comment_id,
        source_control_pr=args.source_control_pr,
        source_actor=args.source_actor,
        raw_dir=args.raw_dir,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "execution_status": manifest["execution_status"],
        "source_acceptance": manifest["source_acceptance"],
        "catalogue_rows": manifest["catalogue"]["row_count"],
        "active_perpetuals": manifest["catalogue"]["active_perpetual_count"],
        "checks": manifest["checks"],
    }, indent=2, sort_keys=True))
    return 0 if manifest["execution_status"] == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
