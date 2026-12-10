#!/usr/bin/env python3
"""Build a Trend-Quality-parity MEXC research universe from a QFR acquisition ZIP.

This is an offline transformation: it makes no network requests and preserves a
ragged per-instrument panel rather than forcing every contract into one common
history window. Instrument eligibility mirrors Trend Quality's MEXC rule:
futureType == 1, positionOpenType in {2, 3}, state == 0, apiAllowed is not False.
No asset-category, quote-currency, settlement-currency, age, or bar-count filter
is applied to universe membership.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import hashlib
import io
import json
import math
import pathlib
import zipfile
from collections import Counter
from typing import Any, Iterable

CANDLE_INPUT_FIELDS = ["time", "open", "high", "low", "close", "vol", "amount"]
FUNDING_INPUT_FIELDS = ["symbol", "settle_time_ms", "settle_time_utc", "funding_rate"]
CANDLE_OUTPUT_FIELDS = ["symbol", *CANDLE_INPUT_FIELDS]
FUNDING_OUTPUT_FIELDS = FUNDING_INPUT_FIELDS
EXPECTED_RUN_ID = "48133793141"
EXPECTED_ARTIFACT_ID = 16212166674
EXPECTED_ARTIFACT_SHA256 = "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"


class UniverseBuildError(RuntimeError):
    """Raised when the source archive or an individual series fails validation."""


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def finite_number(value: object, field: str, *, allow_zero: bool = True, allow_negative: bool = False) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise UniverseBuildError(f"invalid numeric field {field}") from exc
    if not math.isfinite(result) or (not allow_zero and result <= 0) or (not allow_negative and allow_zero and result < 0):
        raise UniverseBuildError(f"out-of-range numeric field {field}")
    return result


def is_trend_quality_eligible(row: dict[str, Any]) -> bool:
    """Exact MEXC active-cross-perpetual predicate used by Trend Quality."""
    try:
        return (
            int(row.get("futureType", 0)) == 1
            and int(row.get("positionOpenType", 0)) in {2, 3}
            and int(row.get("state", 0)) == 0
            and row.get("apiAllowed") is not False
            and bool(str(row.get("symbol", "")).strip())
        )
    except (TypeError, ValueError):
        return False


def classify_asset_class(*values: object) -> str:
    """Copy the explicit-label classifier used by Trend Quality; never infer from ticker suffixes."""
    text_parts: list[str] = []
    for value in values:
        if value is None:
            continue
        if isinstance(value, (list, tuple, set)):
            text_parts.extend(str(item).lower() for item in value)
        else:
            text_parts.append(str(value).lower())
    text = " ".join(text_parts)
    explicit = (
        ("crypto", ("crypto", "digital asset", "digital_asset", "trade-zone-mainly", "layer1", "layer 1", "layer2", "layer 2", "pow", "proof of work", "defi", "meme", "nft", "web3", "gaming", "depin", "infrastructure", "0fees")),
        ("equity", ("equity", "stock", "share", "etf")),
        ("index", ("index", "indices")),
        ("commodity", ("commodity", "commodities", "energy", "oil", "gas")),
        ("precious_metal", ("precious metal", "gold", "silver", "copper")),
        ("fx", ("forex", "foreign exchange", "fx")),
    )
    for category, markers in explicit:
        if any(marker in text for marker in markers):
            return category
    return "unclassified"


def csv_rows_from_zip(zf: zipfile.ZipFile, member: str) -> list[dict[str, str]]:
    try:
        raw = zf.read(member)
    except KeyError as exc:
        raise UniverseBuildError(f"missing ZIP member: {member}") from exc
    try:
        if member.endswith(".gz"):
            raw = gzip.decompress(raw)
        stream = io.StringIO(raw.decode("utf-8"), newline="")
        reader = csv.DictReader(stream)
        return list(reader)
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        raise UniverseBuildError(f"cannot parse CSV member {member}: {exc}") from exc


def _zip_member_sha(zf: zipfile.ZipFile, member: str) -> str:
    try:
        return sha256_bytes(zf.read(member))
    except KeyError as exc:
        raise UniverseBuildError(f"missing ZIP member: {member}") from exc


def utc_from_epoch_seconds(value: int) -> str:
    return dt.datetime.fromtimestamp(value, tz=dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def write_deterministic_gzip_csv(path: pathlib.Path, fieldnames: list[str], rows: Iterable[dict[str, Any]]) -> tuple[int, str, int]:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("wb") as raw:
        with gzip.GzipFile(fileobj=raw, mode="wb", filename="", mtime=0, compresslevel=9) as gz:
            with io.TextIOWrapper(gz, encoding="utf-8", newline="") as text:
                writer = csv.DictWriter(text, fieldnames=fieldnames, extrasaction="ignore", lineterminator="\n")
                writer.writeheader()
                for row in rows:
                    writer.writerow(row)
                    count += 1
    return count, sha256_file(path), path.stat().st_size


def build_universe(
    artifact_zip: pathlib.Path,
    output_dir: pathlib.Path,
    *,
    expected_run_id: str,
    expected_artifact_sha256: str,
    expected_artifact_id: int | None = None,
) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    actual_zip_sha = sha256_file(artifact_zip)
    if actual_zip_sha.lower() != expected_artifact_sha256.lower():
        raise UniverseBuildError(
            f"source artifact SHA-256 mismatch: expected {expected_artifact_sha256}, got {actual_zip_sha}"
        )

    try:
        zf_context = zipfile.ZipFile(artifact_zip)
    except (OSError, zipfile.BadZipFile) as exc:
        raise UniverseBuildError(f"invalid acquisition ZIP: {exc}") from exc

    with zf_context as zf:
        bad_member = zf.testzip()
        if bad_member:
            raise UniverseBuildError(f"ZIP CRC/integrity failure in {bad_member}")
        required = {"manifest.json", "coverage.csv", "raw/contract_detail.json"}
        missing = required - set(zf.namelist())
        if missing:
            raise UniverseBuildError(f"acquisition ZIP missing required members: {sorted(missing)}")

        manifest = json.loads(zf.read("manifest.json"))
        if str(manifest.get("run_id")) != str(expected_run_id):
            raise UniverseBuildError("run ID does not match the pinned source artifact")
        if manifest.get("execution_status") != "COMPLETED":
            raise UniverseBuildError("source acquisition was not marked COMPLETED")
        if manifest.get("source_acceptance") != "NOT_ESTABLISHED":
            raise UniverseBuildError("unexpected source-acceptance status; review this source before reuse")
        if manifest.get("historical_universe_acceptance") != "NOT_ESTABLISHED":
            raise UniverseBuildError("unexpected historical-universe status; review this source before reuse")

        catalogue_payload = json.loads(zf.read("raw/contract_detail.json"))
        if not isinstance(catalogue_payload, dict) or catalogue_payload.get("success") is not True:
            raise UniverseBuildError("raw MEXC contract catalogue has an unsuccessful API envelope")
        catalogue = catalogue_payload.get("data")
        if not isinstance(catalogue, list) or not catalogue:
            raise UniverseBuildError("raw MEXC contract catalogue data must be a non-empty list")

        summary = manifest.get("catalogue_summary", {})
        if len(catalogue) != int(summary.get("catalogue_records", -1)):
            raise UniverseBuildError("catalogue row count does not match acquisition manifest")
        catalogue_symbol_list = [str(x.get("symbol", "")).strip() for x in catalogue]
        if any(not symbol for symbol in catalogue_symbol_list) or len(set(catalogue_symbol_list)) != len(catalogue_symbol_list):
            raise UniverseBuildError("catalogue contains duplicate or empty symbol identities")
        if int(summary.get("future_type_unknown_records", -1)) != 0:
            raise UniverseBuildError("catalogue has unclassified product types")
        if int(summary.get("perpetual_records", -1)) != len(catalogue):
            raise UniverseBuildError("the pinned source catalogue is not an all-perpetual catalogue")

        coverage_meta = manifest.get("coverage_file", {})
        coverage_bytes = zf.read("coverage.csv")
        if coverage_meta.get("sha256") and sha256_bytes(coverage_bytes) != str(coverage_meta["sha256"]).lower():
            raise UniverseBuildError("coverage.csv SHA-256 does not match the source manifest")
        if coverage_meta.get("bytes") is not None and len(coverage_bytes) != int(coverage_meta["bytes"]):
            raise UniverseBuildError("coverage.csv byte count does not match the source manifest")
        coverage_rows = csv_rows_from_zip(zf, "coverage.csv")
        coverage_by_symbol = {str(row.get("symbol", "")): row for row in coverage_rows}
        catalogue_symbols = set(catalogue_symbol_list)
        if len(coverage_rows) != len(catalogue) or set(coverage_by_symbol) != catalogue_symbols:
            raise UniverseBuildError("coverage rows do not reconcile one-to-one with catalogue symbols")

        eligible = sorted((row for row in catalogue if is_trend_quality_eligible(row)), key=lambda row: str(row["symbol"]))
        if not eligible:
            raise UniverseBuildError("Trend Quality eligibility rule returned no instruments")

        candle_output = output_dir / "candles_panel.csv.gz"
        funding_output = output_dir / "funding_panel.csv.gz"
        universe_output = output_dir / "universe.csv"
        coverage_output = output_dir / "coverage.csv"
        catalogue_output = output_dir / "catalogue_eligibility.csv"

        catalogue_ledger_rows: list[dict[str, Any]] = []
        for row in sorted(catalogue, key=lambda x: str(x.get("symbol", ""))):
            symbol = str(row.get("symbol", "")).strip()
            is_eligible = is_trend_quality_eligible(row)
            reasons: list[str] = []
            try:
                if int(row.get("futureType", -1)) != 1:
                    reasons.append("NOT_LINEAR_PERPETUAL")
            except (TypeError, ValueError):
                reasons.append("FUTURE_TYPE_UNKNOWN")
            try:
                if int(row.get("positionOpenType", 0)) not in {2, 3}:
                    reasons.append("NO_CROSS_MARGIN_CAPABILITY")
            except (TypeError, ValueError):
                reasons.append("POSITION_OPEN_TYPE_UNKNOWN")
            try:
                if int(row.get("state", -1)) != 0:
                    reasons.append("NOT_ACTIVE_STATE")
            except (TypeError, ValueError):
                reasons.append("STATE_UNKNOWN")
            if row.get("apiAllowed") is False:
                reasons.append("API_NOT_ALLOWED")
            if not symbol:
                reasons.append("SYMBOL_MISSING")
            catalogue_ledger_rows.append({
                "symbol": symbol,
                "future_type": row.get("futureType"),
                "state": row.get("state"),
                "position_open_type": row.get("positionOpenType"),
                "api_allowed": row.get("apiAllowed"),
                "eligible_by_trend_quality_rule": is_eligible,
                "exclusion_reasons": ";".join(reasons),
            })

        universe_rows: list[dict[str, Any]] = []
        coverage_out_rows: list[dict[str, Any]] = []
        candle_rows_total = 0
        funding_rows_total = 0
        category_counts: Counter[str] = Counter()
        quote_counts: Counter[str] = Counter()
        settlement_counts: Counter[str] = Counter()
        candles_temp = output_dir / ".candles_panel.csv.gz.tmp"
        funding_temp = output_dir / ".funding_panel.csv.gz.tmp"
        with candles_temp.open("wb") as raw_candle:
            with gzip.GzipFile(fileobj=raw_candle, mode="wb", filename="", mtime=0, compresslevel=9) as gz_candle:
                with io.TextIOWrapper(gz_candle, encoding="utf-8", newline="") as text_candle:
                    candle_writer = csv.DictWriter(text_candle, fieldnames=CANDLE_OUTPUT_FIELDS, lineterminator="\n")
                    candle_writer.writeheader()
                    with funding_temp.open("wb") as raw_funding:
                        with gzip.GzipFile(fileobj=raw_funding, mode="wb", filename="", mtime=0, compresslevel=9) as gz_funding:
                            with io.TextIOWrapper(gz_funding, encoding="utf-8", newline="") as text_funding:
                                funding_writer = csv.DictWriter(text_funding, fieldnames=FUNDING_OUTPUT_FIELDS, lineterminator="\n")
                                funding_writer.writeheader()
                                for instrument in eligible:
                                    symbol = str(instrument["symbol"])
                                    cov = coverage_by_symbol[symbol]
                                    if cov.get("candle_source_status") != "COMPLETED" or cov.get("funding_source_status") != "COMPLETED":
                                        raise UniverseBuildError(f"{symbol}: source acquisition not completed for candles/funding")

                                    candle_member = str(cov.get("candle_file") or "")
                                    funding_member = str(cov.get("funding_file") or "")
                                    if not candle_member.startswith("candles/") or not funding_member.startswith("funding/"):
                                        raise UniverseBuildError(f"{symbol}: invalid per-instrument source paths")
                                    if _zip_member_sha(zf, candle_member) != str(cov.get("candle_file_sha256", "")).lower():
                                        raise UniverseBuildError(f"{symbol}: candle source SHA-256 mismatch")
                                    if _zip_member_sha(zf, funding_member) != str(cov.get("funding_file_sha256", "")).lower():
                                        raise UniverseBuildError(f"{symbol}: funding source SHA-256 mismatch")

                                    candles = csv_rows_from_zip(zf, candle_member)
                                    funding = csv_rows_from_zip(zf, funding_member)
                                    if candles and list(candles[0].keys()) != CANDLE_INPUT_FIELDS:
                                        raise UniverseBuildError(f"{symbol}: unexpected candle schema")
                                    if funding and list(funding[0].keys()) != FUNDING_INPUT_FIELDS:
                                        raise UniverseBuildError(f"{symbol}: unexpected funding schema")
                                    if not candles:
                                        if not zf.read(candle_member):
                                            raise UniverseBuildError(f"{symbol}: missing empty candle source file")
                                        header = gzip.decompress(zf.read(candle_member)).decode("utf-8").splitlines()[0]
                                        if header != ",".join(CANDLE_INPUT_FIELDS):
                                            raise UniverseBuildError(f"{symbol}: unexpected empty candle schema")
                                    if not funding:
                                        raise UniverseBuildError(f"{symbol}: funding history unexpectedly empty")

                                    expected_candles = int(cov.get("candle_rows") or 0)
                                    expected_funding = int(cov.get("funding_rows") or 0)
                                    if len(candles) != expected_candles or len(funding) != expected_funding:
                                        raise UniverseBuildError(f"{symbol}: per-symbol coverage row counts do not match source files")
                                    if expected_funding != int(cov.get("funding_total_count_reported") or 0):
                                        raise UniverseBuildError(f"{symbol}: funding totalCount does not match saved rows")
                                    if str(cov.get("funding_count_reconciliation")) != "PASS":
                                        raise UniverseBuildError(f"{symbol}: funding history is not fully page-reconciled")

                                    last_candle_time = -1
                                    for candle in candles:
                                        try:
                                            ts = int(candle["time"])
                                        except (TypeError, ValueError) as exc:
                                            raise UniverseBuildError(f"{symbol}: invalid candle timestamp") from exc
                                        if ts <= last_candle_time or ts % 86400:
                                            raise UniverseBuildError(f"{symbol}: candle timestamps not unique/increasing UTC daily bars")
                                        values = {k: finite_number(candle[k], f"{symbol}.{k}", allow_zero=(k == "vol")) for k in ("open", "high", "low", "close", "vol")}
                                        if min(values[k] for k in ("open", "high", "low", "close")) <= 0:
                                            raise UniverseBuildError(f"{symbol}: non-positive OHLC")
                                        if values["high"] < max(values["open"], values["close"], values["low"]):
                                            raise UniverseBuildError(f"{symbol}: high invariant failed")
                                        if values["low"] > min(values["open"], values["close"], values["high"]):
                                            raise UniverseBuildError(f"{symbol}: low invariant failed")
                                        if candle.get("amount") not in (None, ""):
                                            finite_number(candle["amount"], f"{symbol}.amount")
                                        candle_writer.writerow({"symbol": symbol, **candle})
                                        last_candle_time = ts

                                    last_funding_time = -1
                                    for event in funding:
                                        if str(event.get("symbol")) != symbol:
                                            raise UniverseBuildError(f"{symbol}: funding file contains a different symbol")
                                        try:
                                            ts_ms = int(event["settle_time_ms"])
                                        except (TypeError, ValueError) as exc:
                                            raise UniverseBuildError(f"{symbol}: invalid funding timestamp") from exc
                                        if ts_ms <= last_funding_time or ts_ms % 1000:
                                            raise UniverseBuildError(f"{symbol}: funding timestamps not unique/increasing to seconds")
                                        ts_s = ts_ms // 1000
                                        if utc_from_epoch_seconds(ts_s) != event["settle_time_utc"]:
                                            raise UniverseBuildError(f"{symbol}: funding UTC text does not match epoch")
                                        finite_number(event["funding_rate"], f"{symbol}.funding_rate", allow_negative=True)
                                        funding_writer.writerow(event)
                                        last_funding_time = ts_ms

                                    candle_rows_total += len(candles)
                                    funding_rows_total += len(funding)
                                    category = classify_asset_class(
                                        instrument.get("underlyingType"),
                                        instrument.get("underlyingSubType"),
                                        instrument.get("category"),
                                        instrument.get("conceptPlate"),
                                        instrument.get("assetClass"),
                                        instrument.get("displayNameEn"),
                                        instrument.get("baseCoinName"),
                                    )
                                    category_counts[category] += 1
                                    quote_counts[str(instrument.get("quoteCoin") or "")] += 1
                                    settlement_counts[str(instrument.get("settleCoin") or "")] += 1
                                    universe_rows.append({
                                        "symbol": symbol,
                                        "instrument_id": instrument.get("id", instrument.get("contractId")),
                                        "category": category,
                                        "raw_category_labels_json": json.dumps(instrument.get("conceptPlate", []), ensure_ascii=False, separators=(",", ":")),
                                        "display_name_en": instrument.get("displayNameEn"),
                                        "base_coin": instrument.get("baseCoin"),
                                        "quote_coin": instrument.get("quoteCoin"),
                                        "settle_coin": instrument.get("settleCoin"),
                                        "future_type": instrument.get("futureType"),
                                        "state": instrument.get("state"),
                                        "position_open_type": instrument.get("positionOpenType"),
                                        "api_allowed": instrument.get("apiAllowed"),
                                        "opening_time_ms": instrument.get("openingTime"),
                                        "create_time_ms": instrument.get("createTime"),
                                        "contract_size": instrument.get("contractSize"),
                                        "min_vol_contracts": instrument.get("minVol"),
                                        "max_vol_contracts": instrument.get("maxVol"),
                                        "usdt_account_eligible": (str(instrument.get("quoteCoin", "")).upper() == "USDT" and str(instrument.get("settleCoin", "")).upper() == "USDT"),
                                        "candle_rows": len(candles),
                                        "candle_bars_ge_35": len(candles) >= 35,
                                        "candle_first_utc": cov.get("candle_first_utc"),
                                        "candle_last_utc": cov.get("candle_last_utc"),
                                        "funding_rows": len(funding),
                                    })
                                    coverage_out_rows.append({
                                        "symbol": symbol,
                                        "candle_source_status": cov.get("candle_source_status"),
                                        "candle_rows": len(candles),
                                        "candle_first_utc": cov.get("candle_first_utc"),
                                        "candle_last_utc": cov.get("candle_last_utc"),
                                        "candle_missing_leading_days_before_first_bar": cov.get("candle_missing_leading_days_before_first_bar"),
                                        "candle_missing_internal_days": cov.get("candle_missing_internal_days"),
                                        "candle_quarantined_rows": cov.get("candle_quarantined_rows"),
                                        "candle_validation_status": cov.get("candle_validation_status"),
                                        "funding_source_status": cov.get("funding_source_status"),
                                        "funding_rows": len(funding),
                                        "funding_total_count_reported": cov.get("funding_total_count_reported"),
                                        "funding_total_pages_reported": cov.get("funding_total_pages_reported"),
                                        "funding_count_reconciliation": cov.get("funding_count_reconciliation"),
                                        "funding_availability_time": cov.get("funding_availability_time"),
                                    })

        candles_temp.replace(candle_output)
        funding_temp.replace(funding_output)

        def write_csv(path: pathlib.Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)

        write_csv(universe_output, universe_rows, list(universe_rows[0].keys()))
        write_csv(coverage_output, coverage_out_rows, list(coverage_out_rows[0].keys()))
        write_csv(catalogue_output, catalogue_ledger_rows, list(catalogue_ledger_rows[0].keys()))

        manifest_out = {
            "schema_version": 1,
            "dataset": "MEXC active cross-margin linear perpetual research panel",
            "construction": "offline transformation of a hash-pinned official MEXC historical acquisition artifact",
            "source": {
                "exchange": "MEXC Futures",
                "api_host": manifest.get("base_url"),
                "catalogue_endpoint": "/api/v1/contract/detail",
                "catalogue_snapshot_id": manifest.get("catalogue_snapshot_id"),
                "observed_at_utc": manifest.get("retrieved_at_utc"),
                "acquisition_run_id": manifest.get("run_id"),
                "acquisition_artifact_id": expected_artifact_id,
                "acquisition_artifact_sha256": actual_zip_sha,
                "acquisition_source_commit_sha": manifest.get("source_commit_sha"),
                "acquisition_script_sha256": manifest.get("script_sha256"),
                "catalogue_response_count": len(catalogue),
                "catalogue_pagination": summary.get("catalogue_pagination"),
                "independent_catalogue_exhaustiveness": summary.get("independent_catalogue_exhaustiveness"),
            },
            "eligibility_rule_copied_from_trend_quality": {
                "futureType": 1,
                "positionOpenType": [2, 3],
                "state": 0,
                "apiAllowed": "not false",
                "category_filter": None,
                "quote_or_settlement_filter": None,
                "minimum_history_bars_filter": None,
                "universe_membership_is_independent_of_data_readiness": True,
            },
            "counts": {
                "catalogue_perpetuals": len(catalogue),
                "active_cross_margin_perpetuals": len(eligible),
                "excluded_by_trend_quality_rule": len(catalogue) - len(eligible),
                "eligible_with_candle_rows": sum(int(x["candle_rows"]) > 0 for x in universe_rows),
                "eligible_with_zero_candle_rows": sum(int(x["candle_rows"]) == 0 for x in universe_rows),
                "eligible_with_at_least_35_bars": sum(bool(x["candle_bars_ge_35"]) for x in universe_rows),
                "eligible_with_at_least_730_bars": sum(int(x["candle_rows"]) >= 730 for x in universe_rows),
                "eligible_with_internal_candle_gaps": sum(int(x["candle_missing_internal_days"] or 0) > 0 for x in coverage_out_rows),
                "eligible_with_at_least_730_bars_and_no_internal_gaps": sum(int(x["candle_rows"]) >= 730 and int(x["candle_missing_internal_days"] or 0) == 0 for x in coverage_out_rows),
                "candle_rows": candle_rows_total,
                "funding_rows": funding_rows_total,
                "category_counts": dict(sorted(category_counts.items())),
                "quote_coin_counts": dict(sorted(quote_counts.items())),
                "settlement_coin_counts": dict(sorted(settlement_counts.items())),
            },
            "sample": {
                "requested_start_utc": manifest.get("requested_start_utc"),
                "requested_end_exclusive_utc": manifest.get("requested_end_exclusive_utc"),
                "candle_history_is_ragged": True,
                "common_intersection_window_applied": False,
                "history_length_or_gap_filter_applied": False,
            },
            "interpretation_limits": [
                "This is the active cross-margin cohort observed in one current MEXC catalogue response, not an independently proven exhaustive exchange universe.",
                "The MEXC catalogue endpoint response is a single list; the endpoint does not document pagination, and independent exhaustiveness remains NOT_ESTABLISHED.",
                "The current catalogue is not a historical listing/delisting archive; source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.",
                "Every eligible contract is retained even when candle history is short, starts late, has internal gaps, or has zero candle rows; feature/model readiness must be decided per experiment.",
                "Only provider-supplied raw category labels and explicit text metadata are used; unknown labels are kept as unclassified and no category is filtered.",
                "USDT account eligibility is a separate metadata field; non-USDT quotes and settlements remain in the research panel and must not be mixed into USDT NAV without a defensible numeraire conversion model.",
                "Funding settleTime is an event timestamp, not publication/availability time; this panel does not certify funding as a predictive feature.",
                "Six row-local malformed OHLCV rows were quarantined by the acquisition source and are not repaired or interpolated.",
            ],
            "acceptance": {
                "execution_status": "COMPLETED",
                "source_acceptance": manifest.get("source_acceptance"),
                "historical_universe_acceptance": manifest.get("historical_universe_acceptance"),
            },
            "files": {},
        }
        for name in ("candles_panel.csv.gz", "funding_panel.csv.gz", "universe.csv", "coverage.csv", "catalogue_eligibility.csv"):
            path = output_dir / name
            manifest_out["files"][name] = {"sha256": sha256_file(path), "bytes": path.stat().st_size}
        (output_dir / "manifest.json").write_text(json.dumps(manifest_out, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return manifest_out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-zip", type=pathlib.Path, required=True)
    parser.add_argument("--output-dir", type=pathlib.Path, required=True)
    parser.add_argument("--expected-run-id", default=EXPECTED_RUN_ID)
    parser.add_argument("--expected-artifact-sha256", default=EXPECTED_ARTIFACT_SHA256)
    parser.add_argument("--expected-artifact-id", type=int, default=EXPECTED_ARTIFACT_ID)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    report = build_universe(
        args.artifact_zip,
        args.output_dir,
        expected_run_id=args.expected_run_id,
        expected_artifact_sha256=args.expected_artifact_sha256,
        expected_artifact_id=args.expected_artifact_id,
    )
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
