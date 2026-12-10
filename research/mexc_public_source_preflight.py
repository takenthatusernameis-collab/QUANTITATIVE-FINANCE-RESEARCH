#!/usr/bin/env python3
"""Bounded, unauthenticated MEXC perpetual-market source route preflight.

This is an execution and schema probe, not proof of full-universe coverage,
historical listing completeness, source acceptance, or a trading hypothesis.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import pathlib
import platform
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

BASE_URL = "https://api.mexc.com"
USER_AGENT = "QFR-MEXC-ReadOnly-Source-Preflight/1.0"
TIMEOUT_SECONDS = 18
MAX_RESPONSE_BYTES = 12 * 1024 * 1024
MAX_ATTEMPTS = 2
RETRY_DELAY_SECONDS = 2
MIN_REQUEST_INTERVAL_SECONDS = 1.5
NEW_PERPETUAL_TARGETS = ("VERONA_USDT", "STRN_USDT", "CLAWDE_USDT", "TWO_USDT")


class ProbeError(RuntimeError):
    """An endpoint request or response failed a preflight check."""


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def require_success(payload: Any, endpoint: str) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ProbeError(f"{endpoint}: expected a JSON object at the response root")
    if payload.get("success") is not True:
        raise ProbeError(f"{endpoint}: API did not return success=true; code={payload.get('code')!r}")
    if payload.get("code") not in (0, "0", None):
        raise ProbeError(f"{endpoint}: unexpected API code {payload.get('code')!r}")
    return payload


def extract_contracts(payload: Any) -> tuple[list[dict[str, Any]], str]:
    require_success(payload, "contract catalogue")
    data = payload.get("data")
    if isinstance(data, list):
        rows = data
        shape = "list"
    elif isinstance(data, dict):
        rows = [data]
        shape = "object"
    else:
        raise ProbeError("contract catalogue: data must be a list or object")
    if not rows or any(not isinstance(row, dict) for row in rows):
        raise ProbeError("contract catalogue: empty result or non-object record")
    symbols = [row.get("symbol") for row in rows]
    if any(not isinstance(symbol, str) or not symbol.strip() for symbol in symbols):
        raise ProbeError("contract catalogue: one or more records lack a non-empty symbol")
    if len(set(symbols)) != len(symbols):
        raise ProbeError("contract catalogue: duplicate symbols detected in returned records")
    return rows, shape


def eligible_active_perpetuals(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return enabled perpetual contracts only; no volume/market-cap filters."""
    eligible: list[dict[str, Any]] = []
    for row in rows:
        try:
            is_perpetual = int(row.get("futureType")) == 1
            is_enabled = int(row.get("state")) == 0
        except (TypeError, ValueError):
            continue
        if is_perpetual and is_enabled and row.get("apiAllowed") is not False:
            eligible.append(row)
    return sorted(eligible, key=lambda row: row["symbol"])


def resolve_target_perpetuals(
    contracts: list[dict[str, Any]], symbols: tuple[str, ...] = NEW_PERPETUAL_TARGETS
) -> dict[str, dict[str, Any]]:
    """Resolve named candidates from the official catalogue without API/margin filters."""
    by_symbol = {str(row.get("symbol")): row for row in contracts}
    evidence: dict[str, dict[str, Any]] = {}
    for symbol in symbols:
        row = by_symbol.get(symbol)
        if row is None:
            evidence[symbol] = {"catalogue_status": "NOT_RETURNED"}
            continue
        try:
            future_type = int(row.get("futureType"))
        except (TypeError, ValueError):
            future_type = None
        try:
            state = int(row.get("state"))
        except (TypeError, ValueError):
            state = None
        try:
            margin_type = int(row.get("positionOpenType"))
        except (TypeError, ValueError):
            margin_type = None
        evidence[symbol] = {
            "catalogue_status": "RETURNED",
            "future_type": future_type,
            "is_perpetual": future_type == 1,
            "state": state,
            "is_active": state == 0,
            "position_open_type": margin_type,
            "api_allowed": row.get("apiAllowed"),
            "quote_coin": row.get("quoteCoin"),
            "settle_coin": row.get("settleCoin"),
            "opening_time_ms": row.get("openingTime"),
            "create_time_ms": row.get("createTime"),
        }
    return evidence


def validate_kline_payload(payload: Any) -> dict[str, Any]:
    require_success(payload, "candlesticks")
    data = payload.get("data")
    if not isinstance(data, dict):
        raise ProbeError("candlesticks: data must be an object")
    fields = ("time", "open", "high", "low", "close", "vol")
    arrays = {field: data.get(field) for field in fields}
    if any(not isinstance(value, list) for value in arrays.values()):
        raise ProbeError("candlesticks: required time/OHLCV fields must be arrays")
    lengths = {len(value) for value in arrays.values()}
    if len(lengths) != 1 or not lengths or next(iter(lengths)) == 0:
        raise ProbeError("candlesticks: empty arrays or unequal time/OHLCV lengths")
    times = arrays["time"]
    if any(not isinstance(value, (int, float)) for value in times):
        raise ProbeError("candlesticks: non-numeric timestamps")
    if times != sorted(set(times)):
        raise ProbeError("candlesticks: timestamps are not strictly increasing")
    return {"rows": len(times), "first_timestamp": times[0], "last_timestamp": times[-1]}


def validate_funding_payload(payload: Any, symbol: str) -> dict[str, Any]:
    require_success(payload, "funding history")
    data = payload.get("data")
    if not isinstance(data, dict):
        raise ProbeError("funding history: data must be an object")
    rows = data.get("resultList")
    if not isinstance(rows, list):
        raise ProbeError("funding history: resultList must be an array")
    for row in rows:
        if not isinstance(row, dict):
            raise ProbeError("funding history: non-object result record")
        if row.get("symbol") != symbol:
            raise ProbeError("funding history: returned symbol does not match request")
        if "fundingRate" not in row or "settleTime" not in row or "collectCycle" not in row:
            raise ProbeError("funding history: missing required fields")
    return {
        "rows_returned": len(rows),
        "total_count": data.get("totalCount"),
        "total_pages": data.get("totalPage"),
        "current_page": data.get("currentPage"),
    }


def validate_effective_url(requested_url: str, effective_url: str) -> None:
    requested_host = urllib.parse.urlparse(requested_url).hostname
    effective_host = urllib.parse.urlparse(effective_url).hostname
    if not requested_host or effective_host != requested_host:
        raise ProbeError(
            f"unexpected endpoint redirect: requested host={requested_host!r}, "
            f"effective host={effective_host!r}"
        )


def request_json(path: str, params: dict[str, Any] | None = None) -> tuple[dict[str, Any], bytes, dict[str, Any]]:
    query = urllib.parse.urlencode(params or {})
    url = f"{BASE_URL}{path}" + (f"?{query}" if query else "")
    last_error: Exception | None = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        started = time.monotonic()
        started_utc = utc_now()
        request = urllib.request.Request(
            url,
            headers={"Accept": "application/json", "User-Agent": USER_AGENT},
            method="GET",
        )
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                effective_url = response.geturl()
                validate_effective_url(url, effective_url)
                raw = response.read(MAX_RESPONSE_BYTES + 1)
                if len(raw) > MAX_RESPONSE_BYTES:
                    raise ProbeError(f"{path}: response exceeded {MAX_RESPONSE_BYTES} bytes")
                finished_utc = utc_now()
                try:
                    payload = json.loads(raw.decode("utf-8-sig"))
                except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                    raise ProbeError(f"{path}: invalid UTF-8 JSON response: {exc}") from exc
                meta = {
                    "url": url,
                    "effective_url": effective_url,
                    "http_status": response.status,
                    "content_type": response.headers.get("Content-Type"),
                    "server_date": response.headers.get("Date"),
                    "request_started_utc": started_utc,
                    "response_received_utc": finished_utc,
                    "duration_ms": round((time.monotonic() - started) * 1000, 2),
                    "response_bytes": len(raw),
                    "response_sha256": sha256_hex(raw),
                    "attempt": attempt,
                }
                return payload, raw, meta
        except urllib.error.HTTPError as exc:
            last_error = exc
            status = exc.code
            if status in (401, 403, 451):
                raise ProbeError(f"{path}: access/legal restriction HTTP {status}; no bypass attempted") from exc
            if status == 429 or status >= 500:
                if attempt < MAX_ATTEMPTS:
                    retry_after = exc.headers.get("Retry-After") if exc.headers else None
                    try:
                        delay = min(max(float(retry_after), 1.0), 15.0) if retry_after else RETRY_DELAY_SECONDS
                    except ValueError:
                        delay = RETRY_DELAY_SECONDS
                    time.sleep(delay)
                    continue
            body = exc.read(1000).decode("utf-8", errors="replace") if exc.fp else ""
            raise ProbeError(f"{path}: HTTP {status}; response={body[:500]!r}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = exc
            if attempt < MAX_ATTEMPTS:
                time.sleep(RETRY_DELAY_SECONDS)
                continue
            break
    raise ProbeError(f"{path}: bounded request attempts exhausted: {last_error}")


def write_raw(output_dir: pathlib.Path, filename: str, raw: bytes) -> str:
    target = output_dir / filename
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    return str(target.relative_to(output_dir))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="artifacts/mexc-public-source-preflight")
    args = parser.parse_args(argv)
    output_dir = pathlib.Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    report: dict[str, Any] = {
        "schema_version": 1,
        "task": "MEXC public perpetual source route preflight",
        "retrieved_at_utc": utc_now(),
        "base_url": BASE_URL,
        "authentication": "none; public market endpoints only",
        "repository_commit_sha": os.getenv("GITHUB_SHA"),
        "workflow_run_id": os.getenv("GITHUB_RUN_ID"),
        "runner_os": os.getenv("RUNNER_OS"),
        "python_version": platform.python_version(),
        "script_sha256": sha256_hex(pathlib.Path(__file__).read_bytes()),
        "requests": {},
        "execution_status": "partial",
        "source_acceptance": "NOT_ESTABLISHED",
        "universe_acceptance": "NOT_ESTABLISHED",
        "strategy_backtest": "NOT_RUN",
        "limitations": [
            "This probes current public endpoint reachability and response schemas only.",
            "Four specifically named newly listed MEXC perpetuals are probed for current catalogue identity, hourly candles and funding page 1.",
            "API-trading-disabled contracts remain in the research-universe test; API eligibility is reported separately from public-data reachability.",
            "Current instrument status does not establish historical point-in-time listing or delisting membership.",
            "A response list does not by itself prove catalogue completeness or historical coverage.",
            "Only one deterministically selected active perpetual is sampled for candles and funding history.",
            "Funding history is sampled on page 1; full pagination and historical completeness are not tested.",
            "No strategy hypothesis, net-return estimate, or trading result is produced.",
            "Spot-market endpoints are outside this perpetual-route probe.",
        ],
    }
    raw_files: dict[str, str] = {}
    errors: list[str] = []
    last_request_started = 0.0

    def run_request(name: str, path: str, params: dict[str, Any] | None = None) -> Any | None:
        nonlocal last_request_started
        try:
            wait = MIN_REQUEST_INTERVAL_SECONDS - (time.monotonic() - last_request_started)
            if wait > 0:
                time.sleep(wait)
            last_request_started = time.monotonic()
            payload, raw, meta = request_json(path, params)
            meta["raw_file"] = write_raw(output_dir, f"raw/{name}.json", raw)
            report["requests"][name] = meta
            raw_files[name] = meta["raw_file"]
            return payload
        except Exception as exc:
            message = f"{name}: {type(exc).__name__}: {exc}"
            errors.append(message)
            report["requests"][name] = {"error": message, "observed_at_utc": utc_now()}
            return None

    ping = run_request("ping", "/api/v1/contract/ping")
    if ping is not None:
        try:
            require_success(ping, "ping")
            report["server_time_probe"] = "PASS"
        except ProbeError as exc:
            errors.append(str(exc))
            report["server_time_probe"] = "FAIL"

    catalogue = None
    if ping is not None and report.get("server_time_probe") == "PASS":
        catalogue = run_request("contract_catalogue", "/api/v1/contract/detail")
    if catalogue is not None:
        try:
            contracts, shape = extract_contracts(catalogue)
            eligible = eligible_active_perpetuals(contracts)
            report["catalogue_probe"] = "PASS"
            report["catalogue_response_shape"] = shape
            report["records_returned"] = len(contracts)
            report["active_perpetuals_in_returned_records"] = len(eligible)
            report["sample_symbol"] = eligible[0]["symbol"] if eligible else None
            report["catalogue_raw_sha256"] = report["requests"]["contract_catalogue"]["response_sha256"]
            if shape == "object":
                report["catalogue_completeness"] = "NOT_ESTABLISHED_SINGLE_RECORD_RESPONSE"
            else:
                report["catalogue_completeness"] = "NOT_ESTABLISHED_API_RESPONSE_REQUIRES_INDEPENDENT_COVERAGE_CHECK"
        except ProbeError as exc:
            errors.append(str(exc))
            report["catalogue_probe"] = "FAIL"
            eligible = []
    else:
        eligible = []
        report["catalogue_probe"] = "NOT_RUN_OR_FAILED"

    if eligible:
        symbol = eligible[0]["symbol"]
        encoded_symbol = urllib.parse.quote(symbol, safe="_")
        kline = run_request("daily_kline_sample", f"/api/v1/contract/kline/{encoded_symbol}", {"interval": "Day1"})
        if kline is not None:
            try:
                report["daily_kline_validation"] = validate_kline_payload(kline)
                report["daily_kline_probe"] = "PASS"
            except ProbeError as exc:
                errors.append(str(exc))
                report["daily_kline_probe"] = "FAIL"
        else:
            report["daily_kline_probe"] = "FAIL"

        funding = run_request("funding_history_page_1", "/api/v1/contract/funding_rate/history", {"symbol": symbol, "page_num": 1, "page_size": 100})
        if funding is not None:
            try:
                report["funding_history_validation"] = validate_funding_payload(funding, symbol)
                report["funding_history_probe"] = "PASS"
            except ProbeError as exc:
                errors.append(str(exc))
                report["funding_history_probe"] = "FAIL"
        else:
            report["funding_history_probe"] = "FAIL"

        # Separately probe newly listed perps, including apiAllowed=false pairs.
        # This tests public market-data access; it does not attempt private trading.
        target_evidence = resolve_target_perpetuals(contracts)
        report["new_perpetual_target_evidence"] = target_evidence
        now_value = ping.get("data") if isinstance(ping, dict) else None
        try:
            now_seconds = int(now_value) // 1000
        except (TypeError, ValueError):
            now_seconds = int(time.time())
        for target_symbol, evidence in target_evidence.items():
            if evidence.get("catalogue_status") != "RETURNED":
                evidence["market_data_probe"] = "NOT_RUN_NOT_IN_CATALOGUE"
                evidence["funding_probe"] = "NOT_RUN_NOT_IN_CATALOGUE"
                continue
            if not evidence.get("is_perpetual"):
                evidence["market_data_probe"] = "NOT_RUN_NOT_PERPETUAL"
                evidence["funding_probe"] = "NOT_RUN_NOT_PERPETUAL"
                continue
            if evidence.get("state") != 0:
                evidence["market_data_probe"] = "NOT_RUN_NOT_ACTIVE"
                evidence["funding_probe"] = "NOT_RUN_NOT_ACTIVE"
                continue
            try:
                opening_ms = int(evidence.get("opening_time_ms"))
            except (TypeError, ValueError):
                opening_ms = None
            start_seconds = max(0, opening_ms // 1000) if opening_ms else max(0, now_seconds - 3 * 86400)
            encoded_target = urllib.parse.quote(target_symbol, safe="_")
            target_kline = run_request(
                f"new_listing_{target_symbol.lower()}_hourly_klines",
                f"/api/v1/contract/kline/{encoded_target}",
                {"interval": "Min60", "start": start_seconds, "end": now_seconds},
            )
            if target_kline is not None:
                try:
                    candle_check = validate_kline_payload(target_kline)
                    evidence["hourly_candle_validation"] = candle_check
                    evidence["market_data_probe"] = "PASS" if candle_check["rows"] > 0 else "NO_CANDLE_ROWS_YET"
                except ProbeError as exc:
                    evidence["market_data_probe"] = "FAIL"
                    evidence["market_data_error"] = str(exc)
            else:
                evidence["market_data_probe"] = "FAIL"
            target_funding = run_request(
                f"new_listing_{target_symbol.lower()}_funding_page_1",
                "/api/v1/contract/funding_rate/history",
                {"symbol": target_symbol, "page_num": 1, "page_size": 100},
            )
            if target_funding is not None:
                try:
                    funding_check = validate_funding_payload(target_funding, target_symbol)
                    evidence["funding_validation"] = funding_check
                    evidence["funding_probe"] = "PASS" if funding_check["rows_returned"] > 0 else "NO_FUNDING_OBSERVATIONS_YET"
                except ProbeError as exc:
                    evidence["funding_probe"] = "FAIL"
                    evidence["funding_error"] = str(exc)
            else:
                evidence["funding_probe"] = "FAIL"
    else:
        report["daily_kline_probe"] = "NOT_RUN_NO_ELIGIBLE_SAMPLE_CONTRACT"
        report["funding_history_probe"] = "NOT_RUN_NO_ELIGIBLE_SAMPLE_CONTRACT"
        report["new_perpetual_target_evidence"] = {
            symbol: {"catalogue_status": "NOT_RUN_CATALOGUE_UNAVAILABLE"}
            for symbol in NEW_PERPETUAL_TARGETS
        }

    core_checks = [report.get("server_time_probe"), report.get("catalogue_probe"), report.get("daily_kline_probe"), report.get("funding_history_probe")]
    report["execution_status"] = "COMPLETED" if all(value == "PASS" for value in core_checks) else "PARTIAL_OR_FAILED"
    report["source_acceptance"] = "NOT_ESTABLISHED"
    report["universe_acceptance"] = "NOT_ESTABLISHED"
    report["raw_files"] = raw_files
    report["errors"] = errors
    report["next_required_evidence"] = [
        "Independently verify that the no-symbol contract-info response represents the complete instrument catalogue; document any pagination or country filtering.",
        "Determine historical MEXC listing, opening, suspension and delisting status at each observation date.",
        "Retrieve and validate the full funding-history pagination and relevant candle history for a preregistered hypothesis.",
        "Verify publication/availability timing, survivorship treatment, data coverage and product-specific execution costs.",
    ]
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["execution_status"] == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
