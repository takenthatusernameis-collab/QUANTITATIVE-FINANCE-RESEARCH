"""Read-only ECB all-currency FX target preflight against the pinned OFR repo source."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import re
import time
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from statistics import median
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from bisect import bisect_right
from zoneinfo import ZoneInfo

ECB_DATA_URL = "https://data-api.ecb.europa.eu/service/data/EXR/D..EUR.SP00.A"
START_DATE = "2018-04-02"
MIN_FIXING_DATES = 1800
MIN_CURRENCIES = 20
MIN_COMPLETE_FX_RV_FRACTION = 0.99
MIN_ALIGNED_WINDOWS = 1500
MAX_STALE_DAYS = 5
MAX_RESPONSE_BYTES = 60_000_000
TIMEOUT_SECONDS = 120
MAX_ATTEMPTS = 3
CURRENCY_RE = re.compile(r"^[A-Z]{3}$")


def build_ecb_url(
    start_date: str = START_DATE,
    end_date: str | None = None,
    updated_after: str | None = None,
    include_history: bool = False,
    output_format: str = "csvdata",
) -> str:
    params = {
        "startPeriod": start_date,
        "endPeriod": end_date or date.today().isoformat(),
        "format": output_format,
    }
    if updated_after:
        params["updatedAfter"] = updated_after
    if include_history:
        params["includeHistory"] = "true"
    return ECB_DATA_URL + "?" + urlencode(params)


def fetch_bytes(url: str) -> dict:
    last_error = None
    for attempt in range(MAX_ATTEMPTS):
        request = Request(
            url,
            headers={
                "User-Agent": "QFR-public-research/1.0 (read-only ECB FX source preflight)",
                "Accept": "text/csv, text/plain;q=0.9, */*;q=0.8",
            },
        )
        try:
            with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                body = response.read(MAX_RESPONSE_BYTES + 1)
                if len(body) > MAX_RESPONSE_BYTES:
                    raise RuntimeError(
                        f"ECB response exceeds the {MAX_RESPONSE_BYTES}-byte safety ceiling"
                    )
                return {
                    "status": int(response.status),
                    "body": body,
                    "url": response.geturl(),
                    "headers": dict(response.headers.items()),
                }
        except HTTPError as exc:
            last_error = f"HTTP {exc.code} for {url}"
            if exc.code not in (408, 425, 429, 500, 502, 503, 504) or attempt + 1 >= MAX_ATTEMPTS:
                raise RuntimeError(last_error) from exc
        except (URLError, TimeoutError) as exc:
            last_error = f"network error for {url}: {exc}"
            if attempt + 1 >= MAX_ATTEMPTS:
                raise RuntimeError(last_error) from exc
        time.sleep(2 ** attempt)
    raise RuntimeError(f"bounded retries exhausted: {last_error}")


def parse_ecb_csv(body: bytes | str) -> tuple[dict[date, dict[str, float | None]], dict]:
    raw = body.encode("utf-8") if isinstance(body, str) else body
    text = raw.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    fields = {str(field).strip().upper() for field in (reader.fieldnames or [])}
    required = {"CURRENCY", "TIME_PERIOD", "OBS_VALUE"}
    if not required.issubset(fields):
        raise ValueError(f"ECB CSV schema missing required fields: {sorted(required - fields)}")

    values: dict[date, dict[str, float | None]] = {}
    status_counts: Counter[str] = Counter()
    missing_value_rows = 0
    row_count = 0
    for row in reader:
        normalized = {str(key).strip().upper(): value for key, value in row.items() if key is not None}
        currency = str(normalized.get("CURRENCY", "")).strip().upper()
        if not CURRENCY_RE.fullmatch(currency):
            raise ValueError(f"invalid ECB currency code {currency!r}")
        day = date.fromisoformat(str(normalized.get("TIME_PERIOD", "")).strip())
        denominator = str(normalized.get("CURRENCY_DENOM", "EUR")).strip().upper()
        frequency = str(normalized.get("FREQ", "D")).strip().upper()
        exr_type = str(normalized.get("EXR_TYPE", "SP00")).strip().upper()
        exr_suffix = str(normalized.get("EXR_SUFFIX", "A")).strip().upper()
        if frequency != "D" or denominator != "EUR" or exr_type != "SP00" or exr_suffix != "A":
            raise ValueError(
                f"unexpected ECB series semantics on {day.isoformat()} {currency}: "
                f"frequency={frequency}, denominator={denominator}, type={exr_type}, suffix={exr_suffix}"
            )
        raw_value = str(normalized.get("OBS_VALUE", "")).strip()
        if raw_value in ("", ".", "NA", "N/A"):
            value = None
            missing_value_rows += 1
        else:
            value = float(raw_value)
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"non-positive or non-finite ECB rate on {day} {currency}")
        if currency in values.setdefault(day, {}):
            raise ValueError(f"duplicate ECB currency/date row: {currency} {day.isoformat()}")
        values[day][currency] = value
        status = str(normalized.get("OBS_STATUS", "")).strip()
        if status:
            status_counts[status] += 1
        row_count += 1

    ordered_dates = sorted(values)
    currencies = sorted({currency for day_values in values.values() for currency in day_values})
    if not ordered_dates:
        raise ValueError("ECB CSV contains no observations")
    stats = {
        "rows": row_count,
        "fixing_dates": len(ordered_dates),
        "currencies_including_usd": len(currencies),
        "currency_codes": currencies,
        "first_date": ordered_dates[0].isoformat(),
        "last_date": ordered_dates[-1].isoformat(),
        "missing_value_rows": missing_value_rows,
        "observation_status_counts": dict(status_counts),
    }
    return values, stats


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _parse_validity_timestamp(value: str | None) -> datetime | None:
    if not value:
        return None
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed if parsed.tzinfo is not None else None


def parse_ecb_history_xml(body: bytes | str) -> tuple[list[dict], dict, list[dict]]:
    """Parse SDMX GenericData includeHistory versions and validity intervals."""
    raw = body.encode("utf-8") if isinstance(body, str) else body
    root = ET.fromstring(raw)
    datasets = [element for element in root.iter() if _local_name(element.tag) == "DataSet"]
    if not datasets:
        raise ValueError("ECB includeHistory XML contains no DataSet elements")

    rows = []
    action_counts: Counter[str] = Counter()
    for dataset in datasets:
        dataset_valid_from = dataset.attrib.get("validFromDate") or dataset.attrib.get("validFrom")
        dataset_valid_to = dataset.attrib.get("validToDate") or dataset.attrib.get("validTo")
        dataset_action = dataset.attrib.get("action", "")
        for series in dataset.iter():
            if _local_name(series.tag) != "Series":
                continue
            dimensions = {}
            for child in series:
                if _local_name(child.tag) == "SeriesKey":
                    for value_element in child:
                        if _local_name(value_element.tag) == "Value":
                            dimensions[value_element.attrib.get("id", "")] = value_element.attrib.get("value", "")
            currency = dimensions.get("CURRENCY", "").strip().upper()
            if not currency:
                continue
            if not CURRENCY_RE.fullmatch(currency):
                raise ValueError(f"invalid ECB history currency code {currency!r}")
            denominator = dimensions.get("CURRENCY_DENOM", "EUR").strip().upper()
            frequency = dimensions.get("FREQ", "D").strip().upper()
            exr_type = dimensions.get("EXR_TYPE", "SP00").strip().upper()
            exr_suffix = dimensions.get("EXR_SUFFIX", "A").strip().upper()
            if frequency != "D" or denominator != "EUR" or exr_type != "SP00" or exr_suffix != "A":
                raise ValueError(
                    f"unexpected ECB history series semantics for {currency}: "
                    f"frequency={frequency}, denominator={denominator}, type={exr_type}, suffix={exr_suffix}"
                )
            series_valid_from = series.attrib.get("validFromDate") or dataset_valid_from
            series_valid_to = series.attrib.get("validToDate") or dataset_valid_to
            series_action = series.attrib.get("action") or dataset_action
            for observation in series.iter():
                if _local_name(observation.tag) != "Obs":
                    continue
                observation_date = None
                observation_value = None
                for child in observation:
                    child_name = _local_name(child.tag)
                    if child_name == "ObsDimension":
                        observation_date = child.attrib.get("value")
                    elif child_name == "ObsValue":
                        observation_value = child.attrib.get("value")
                if not observation_date:
                    continue
                day = date.fromisoformat(observation_date)
                raw_value = "" if observation_value is None else str(observation_value).strip()
                value = None if raw_value in ("", ".", "NA", "N/A") else float(raw_value)
                if value is not None and (not math.isfinite(value) or value <= 0):
                    raise ValueError(f"invalid ECB history rate on {day} {currency}")
                valid_from = observation.attrib.get("validFromDate") or series_valid_from
                valid_to = observation.attrib.get("validToDate") or series_valid_to
                action = observation.attrib.get("action") or series_action or ""
                action_counts[action or "UNSPECIFIED"] += 1
                rows.append({
                    "currency": currency,
                    "date": day,
                    "value": value,
                    "valid_from": valid_from,
                    "valid_to": valid_to,
                    "action": action,
                })

    if not rows:
        raise ValueError("ECB includeHistory XML contains no parseable observations")
    groups = defaultdict(list)
    for row in rows:
        groups[(row["currency"], row["date"])].append(row)
    first_versions = []
    for group in groups.values():
        dated = [(row, _parse_validity_timestamp(row["valid_from"])) for row in group]
        dated = [(row, stamp) for row, stamp in dated if stamp is not None]
        if dated:
            first_versions.append(min(dated, key=lambda item: item[1])[0])
    rows_with_valid_from = sum(_parse_validity_timestamp(row["valid_from"]) is not None for row in rows)
    stats = {
        "dataset_count": len(datasets),
        "observation_rows": len(rows),
        "unique_currency_date_observations": len(groups),
        "duplicate_version_groups": sum(len(group) > 1 for group in groups.values()),
        "observations_with_multiple_versions": sum(len(group) > 1 for group in groups.values()),
        "changed_value_groups": sum(len({row["value"] for row in group}) > 1 for group in groups.values()),
        "rows_with_valid_from": rows_with_valid_from,
        "valid_from_fraction": rows_with_valid_from / len(rows),
        "rows_with_valid_to": sum(bool(row["valid_to"]) for row in rows),
        "delete_rows": sum(row["action"].lower() == "delete" for row in rows),
        "action_counts": dict(action_counts),
        "first_valid_from_min": min((row["valid_from"] for row in first_versions), default=None),
        "first_valid_from_max": max((row["valid_from"] for row in first_versions), default=None),
        "first_version_observations": len(first_versions),
    }
    return rows, stats, first_versions


def evaluate_recent_publication_timing(
    first_versions: list[dict],
    recent_observation_dates: list[date],
) -> dict:
    by_key = {
        (row["currency"], row["date"]): row
        for row in first_versions
    }

    def inspect(row: dict | None, day: date) -> dict:
        stamp = _parse_validity_timestamp(row.get("valid_from") if row else None)
        if stamp is None:
            return {
                "observation_date": day.isoformat(),
                "first_valid_from": row.get("valid_from") if row else None,
                "same_local_date": False,
                "within_publication_window": False,
            }
        local = stamp.astimezone(ZoneInfo("Europe/Brussels"))
        return {
            "observation_date": day.isoformat(),
            "first_valid_from": stamp.isoformat(),
            "local_time": local.isoformat(),
            "same_local_date": local.date() == day,
            "within_publication_window": 14 <= local.hour <= 20,
        }

    samples = [inspect(by_key.get(("USD", day)), day) for day in recent_observation_dates]
    recent_fraction = (
        sum(sample["same_local_date"] and sample["within_publication_window"] for sample in samples) / len(samples)
        if samples else 0.0
    )
    all_usd_rows = [row for row in first_versions if row["currency"] == "USD"]
    all_samples = [inspect(row, row["date"]) for row in all_usd_rows]
    all_fraction = (
        sum(sample["same_local_date"] and sample["within_publication_window"] for sample in all_samples) / len(all_samples)
        if all_samples else 0.0
    )
    return {
        "samples": samples,
        "matching_fraction": recent_fraction,
        "required_fraction": 0.8,
        "all_history_usd_observations": len(all_samples),
        "all_history_matching_fraction": all_fraction,
        "all_history_same_date_fraction": (
            sum(sample["same_local_date"] for sample in all_samples) / len(all_samples)
            if all_samples else 0.0
        ),
        "all_history_publication_hour_fraction": (
            sum(sample["within_publication_window"] for sample in all_samples) / len(all_samples)
            if all_samples else 0.0
        ),
        "status": "PASS" if len(samples) >= 5 and recent_fraction >= 0.8 else "NOT_VERIFIED",
        "interpretation": "Compares first validFromDate for recent and full-history USD observations with the ECB's usual around-16:00 Central European publication time; validity timestamps are not assumed to be public-release timestamps without this check.",
    }


def build_usd_cross_rates(
    rates_by_date: dict[date, dict[str, float | None]],
) -> dict[date, dict[str, float]]:
    """Convert all ECB EUR-base reference rates into USD-per-currency crosses."""
    result: dict[date, dict[str, float]] = {}
    for day, rates in sorted(rates_by_date.items()):
        usd_per_eur = rates.get("USD")
        if usd_per_eur is None or usd_per_eur <= 0:
            continue
        crosses = {"EUR": float(usd_per_eur)}
        for currency, currency_per_eur in rates.items():
            if currency == "USD" or currency_per_eur is None:
                continue
            if currency_per_eur <= 0:
                raise ValueError(f"non-positive EUR-base rate on {day} {currency}")
            crosses[currency] = float(usd_per_eur) / float(currency_per_eur)
        result[day] = crosses
    return result


def build_daily_fx_rv(
    cross_rates: dict[date, dict[str, float]],
    min_currencies: int = MIN_CURRENCIES,
) -> list[dict]:
    """Median cross-sectional squared log return over consecutive ECB fixing dates."""
    fixing_dates = sorted(cross_rates)
    rows = []
    for index in range(1, len(fixing_dates)):
        previous_date = fixing_dates[index - 1]
        current_date = fixing_dates[index]
        previous = cross_rates[previous_date]
        current = cross_rates[current_date]
        common = sorted(set(previous) & set(current))
        squared_returns = []
        for currency in common:
            old = previous[currency]
            new = current[currency]
            if old <= 0 or new <= 0:
                raise ValueError(f"non-positive USD cross on {current_date} {currency}")
            change = math.log(new / old)
            squared_returns.append(change * change)
        count = len(squared_returns)
        value = median(squared_returns) if count >= min_currencies else None
        rows.append({
            "start_date": previous_date,
            "date": current_date,
            "fx_rv": value,
            "currency_count": count,
        })
    return rows


def _feature_source_loader() -> dict:
    from research.ofr_collateral_wedge_sofr_dispersion import fetch_pinned_sources
    return fetch_pinned_sources()


def _write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({
                key: value.isoformat() if hasattr(value, "isoformat") else value
                for key, value in row.items()
            })


def align_forecast_windows(
    agency: dict,
    treasury: dict,
    sofr: dict,
    fixing_dates: list[date],
    daily_fx_rv: list[dict],
) -> tuple[list[dict], list[dict]]:
    """Align the FX target strictly after the OFR signal is available at 15:00 ET."""
    calendar = sorted(sofr)
    index_by_date = {day: index for index, day in enumerate(calendar)}
    rows: list[dict] = []
    exclusions: list[dict] = []
    if len(daily_fx_rv) != max(0, len(fixing_dates) - 1):
        raise ValueError("daily FX RV rows do not match consecutive ECB fixing dates")

    for repo_day in sorted(set(agency) & set(treasury)):
        if agency[repo_day] is None or treasury[repo_day] is None:
            exclusions.append({"repo_observation_date": repo_day.isoformat(), "reason": "missing_repo_rate"})
            continue
        if repo_day not in index_by_date:
            exclusions.append({"repo_observation_date": repo_day.isoformat(), "reason": "repo_date_not_in_sofr_calendar"})
            continue
        repo_index = index_by_date[repo_day]
        if repo_index + 2 >= len(calendar):
            exclusions.append({"repo_observation_date": repo_day.isoformat(), "reason": "insufficient_feature_availability_calendar"})
            continue
        if repo_index < 5:
            exclusions.append({"repo_observation_date": repo_day.isoformat(), "reason": "insufficient_five_observation_wedge_history"})
            continue

        available_date = calendar[repo_index + 2]
        baseline_fix_index = bisect_right(fixing_dates, available_date) - 1
        baseline_row_index = baseline_fix_index - 1
        first_future_fix_index = bisect_right(fixing_dates, available_date)
        if baseline_row_index < 21:
            exclusions.append({"repo_observation_date": repo_day.isoformat(), "reason": "insufficient_22_fixing_baseline_history"})
            continue
        baseline_rows = daily_fx_rv[baseline_row_index - 21:baseline_row_index + 1]
        target_rows = daily_fx_rv[first_future_fix_index:first_future_fix_index + 5]
        if len(baseline_rows) != 22 or len(target_rows) != 5:
            exclusions.append({"repo_observation_date": repo_day.isoformat(), "reason": "incomplete_forward_fx_window"})
            continue
        if any(row["fx_rv"] is None for row in baseline_rows):
            exclusions.append({"repo_observation_date": repo_day.isoformat(), "reason": "incomplete_baseline_currency_coverage"})
            continue
        if any(row["fx_rv"] is None for row in target_rows):
            exclusions.append({"repo_observation_date": repo_day.isoformat(), "reason": "incomplete_future_currency_coverage"})
            continue
        if first_future_fix_index >= len(fixing_dates):
            exclusions.append({"repo_observation_date": repo_day.isoformat(), "reason": "no_future_fixing_after_signal"})
            continue

        wedge_dates = calendar[repo_index - 5:repo_index + 1]
        if len(wedge_dates) != 6 or any(
            day not in agency or day not in treasury or agency[day] is None or treasury[day] is None
            for day in wedge_dates
        ):
            exclusions.append({"repo_observation_date": repo_day.isoformat(), "reason": "incomplete_wedge_variation_history"})
            continue
        wedge_values = [float(agency[day]) - float(treasury[day]) for day in wedge_dates]
        wedge_changes = [wedge_values[i] - wedge_values[i - 1] for i in range(1, len(wedge_values))]
        wedge_vol5 = math.sqrt(sum(change * change for change in wedge_changes) / len(wedge_changes))

        baseline_end_date = baseline_rows[-1]["date"]
        target_first_start = fixing_dates[first_future_fix_index]
        target_first_end = target_rows[0]["date"]
        target_last_end = target_rows[-1]["date"]
        if baseline_end_date > available_date or target_first_start <= available_date:
            raise AssertionError("look-ahead detected in ECB fixing alignment")
        if target_first_start != target_rows[0]["start_date"]:
            raise AssertionError("target's first return interval does not begin after signal availability")

        baseline_values = [float(row["fx_rv"]) for row in baseline_rows]
        target_values = [float(row["fx_rv"]) for row in target_rows]
        rows.append({
            "repo_observation_date": repo_day,
            "feature_available_date": available_date,
            "baseline_latest_fixing_date": baseline_end_date,
            "target_first_start_fixing_date": target_first_start,
            "target_first_end_fixing_date": target_first_end,
            "target_last_end_fixing_date": target_last_end,
            "wedge_level_pp": float(wedge_values[-1]),
            "wedge_rms_change_5_pp": wedge_vol5,
            "fx_rv_lag1": baseline_values[-1],
            "fx_rv_mean5": sum(baseline_values[-5:]) / 5.0,
            "fx_rv_mean22": sum(baseline_values) / 22.0,
            "future_mean_fx_rv5": sum(target_values) / 5.0,
            "baseline_currency_count_min": min(row["currency_count"] for row in baseline_rows),
            "target_currency_count_min": min(row["currency_count"] for row in target_rows),
        })

    rows.sort(key=lambda row: row["feature_available_date"])
    if any(rows[i]["feature_available_date"] >= rows[i + 1]["feature_available_date"] for i in range(len(rows) - 1)):
        raise ValueError("feature-availability dates are not strictly increasing")
    return rows, exclusions


def _artifact_summary(artifacts: dict) -> dict:
    summary = {}
    for key, value in artifacts.items():
        if key == "sofr":
            data = value.get("data", {})
            summary[key] = {"data_sha256": data.get("sha256"), "url": data.get("url")}
            continue
        summary[key] = {
            subkey: {
                "sha256": value.get(subkey, {}).get("sha256"),
                "url": value.get(subkey, {}).get("url"),
            }
            for subkey in ("metadata", "data", "disclosure_edits")
        }
    return summary


def run_preflight(
    source_sha: str,
    run_id: str,
    source_comment_id: str,
    source_control_pr: str,
    source_actor: str,
    *,
    fetcher=fetch_bytes,
    feature_source_loader=_feature_source_loader,
    now: datetime | None = None,
    artifact_dir: Path | None = None,
) -> dict:
    if len(source_sha) != 40 or any(ch not in "0123456789abcdef" for ch in source_sha):
        raise ValueError("source_sha must be a lowercase 40-character commit SHA")
    if not str(run_id).isdigit() or not str(source_comment_id).isdigit():
        raise ValueError("run_id and source_comment_id must be numeric")
    if source_control_pr != "15" or source_actor != "takenthatusernameis-collab":
        raise ValueError("source preflight must originate from the authorized control PR and actor")

    current = now or datetime.now(timezone.utc)
    today = current.astimezone(timezone.utc).date()
    end_date = today.isoformat()
    result = {
        "screen_id": "QFR-OFR-COLLATERAL-WEDGE-ECB-USD-FX-SOURCE-PREFLIGHT",
        "hypothesis_id": "QFR-2026-12-02-OFR-WEDGE-VARIATION-ECB-USD-FX-RV-01",
        "run_id": int(run_id),
        "source_commit_sha": source_sha,
        "source_comment_id": source_comment_id,
        "source_control_pr": source_control_pr,
        "source_actor": source_actor,
        "retrieved_at_utc": current.astimezone(timezone.utc).isoformat(timespec="seconds"),
        "execution_status": "ERROR",
        "source_acceptance": "NOT_ACCEPTED",
        "evidence_tier": "PROVISIONAL",
        "hypothesis_status": "NOT_ADMITTED",
        "backtest_status": "NOT_RUN",
        "raw_data_committed_to_git": False,
        "raw_data_artifact_prepared": True,
        "sources": {},
        "coverage": {},
        "acceptance_checks": {},
        "limitations": [
            "The pinned OFR series are a current preliminary snapshot, not an archive of every historical first publication.",
            "The ECB includeHistory validity timestamps must be compared with the public release schedule; database-validity time is not automatically public-release time.",
            "ECB reference rates are information-only fixings and are not executable transaction prices.",
            "The equal-weight cross-currency target uses all available ECB-published currencies except USD; daily currency membership can vary and is recorded.",
            "No values are forward-filled, interpolated or treated as zero.",
        ],
    }
    try:
        feature_source = feature_source_loader()
        agency = feature_source["agency"]
        treasury = feature_source["treasury"]
        sofr = feature_source["sofr"]
        if not agency or not treasury or not sofr:
            raise ValueError("pinned OFR feature source returned an empty series")

        primary_url = build_ecb_url(end_date=end_date)
        response = fetcher(primary_url)
        if int(response.get("status", 0)) != 200:
            raise RuntimeError(f"ECB primary source returned HTTP {response.get('status')}")
        body = response.get("body", b"")
        if isinstance(body, str):
            body = body.encode("utf-8")
        if len(body) > MAX_RESPONSE_BYTES:
            raise RuntimeError("ECB primary response exceeded the byte ceiling")
        rates, rate_stats = parse_ecb_csv(body)
        history_url = build_ecb_url(end_date=end_date, include_history=True, output_format="genericdata")
        history_response = fetcher(history_url)
        if int(history_response.get("status", 0)) != 200:
            raise RuntimeError(f"ECB includeHistory request returned HTTP {history_response.get('status')}")
        history_body = history_response.get("body", b"")
        if isinstance(history_body, str):
            history_body = history_body.encode("utf-8")
        if len(history_body) > MAX_RESPONSE_BYTES:
            raise RuntimeError("ECB includeHistory response exceeded the byte ceiling")
        history_rows, history_stats, first_versions = parse_ecb_history_xml(history_body)
        crosses = build_usd_cross_rates(rates)
        fixing_dates = sorted(crosses)
        if len(fixing_dates) < 2:
            raise ValueError("ECB response has fewer than two usable USD fixing dates")
        daily_fx_rv = build_daily_fx_rv(crosses)
        aligned_rows, exclusions = align_forecast_windows(
            agency, treasury, sofr, fixing_dates, daily_fx_rv
        )

        delta_probe = {
            "status": "NOT_TESTED",
            "rows": None,
            "url": None,
            "sha256": None,
            "interpretation": "A delta query is not a complete revision-history archive.",
        }
        try:
            updated_after = (today - timedelta(days=7)).isoformat() + "T00:00:00Z"
            delta_url = build_ecb_url(
                start_date=(today - timedelta(days=14)).isoformat(),
                end_date=end_date,
                updated_after=updated_after,
            )
            delta_response = fetcher(delta_url)
            if int(delta_response.get("status", 0)) == 200:
                delta_body = delta_response.get("body", b"")
                if isinstance(delta_body, str):
                    delta_body = delta_body.encode("utf-8")
                _, delta_stats = parse_ecb_csv(delta_body)
                delta_probe = {
                    "status": "HTTP_200",
                    "rows": delta_stats["rows"],
                    "url": delta_response.get("url", delta_url),
                    "sha256": hashlib.sha256(delta_body).hexdigest(),
                    "updated_after": updated_after,
                    "interpretation": "Recent delta retrieval works if rows are returned; this does not establish a complete historical vintage archive.",
                }
            else:
                delta_probe = {
                    "status": f"HTTP_{delta_response.get('status')}",
                    "rows": None,
                    "url": delta_url,
                    "sha256": None,
                    "updated_after": updated_after,
                    "interpretation": "Delta capability was not confirmed; primary history remains independently assessed.",
                }
        except Exception as exc:
            delta_probe = {
                "status": "PROBE_ERROR",
                "rows": None,
                "url": None,
                "sha256": None,
                "error": f"{type(exc).__name__}: {exc}",
                "interpretation": "The optional delta probe failed; no claim of revision-history completeness is made.",
            }

        recent_dates = sorted(day for day, values in rates.items() if values.get("USD") is not None)[-5:]
        publication_timing = evaluate_recent_publication_timing(first_versions, recent_dates)
        currency_codes = sorted({currency for values in crosses.values() for currency in values})
        currency_coverage = {}
        for currency in currency_codes:
            currency_coverage[currency] = sum(currency in values for values in crosses.values()) / len(crosses)
        eligible_currency_count = sum(fraction >= 0.95 for fraction in currency_coverage.values())
        complete_daily = [row for row in daily_fx_rv if row["fx_rv"] is not None]
        complete_fraction = len(complete_daily) / len(daily_fx_rv) if daily_fx_rv else 0.0
        currency_counts = [row["currency_count"] for row in daily_fx_rv]
        last_fixing_age = (today - fixing_dates[-1]).days

        base_checks = {
            "pinned_ofr_feature_snapshot_verified": True,
            "ecb_current_history_has_minimum_fixing_dates": len(fixing_dates) >= MIN_FIXING_DATES,
            "ecb_has_minimum_currency_breadth": len(currency_codes) >= MIN_CURRENCIES,
            "at_least_20_currencies_have_95pct_history": eligible_currency_count >= MIN_CURRENCIES,
            "daily_fx_rv_coverage_is_at_least_99pct": complete_fraction >= MIN_COMPLETE_FX_RV_FRACTION,
            "aligned_forward_windows_meet_minimum": len(aligned_rows) >= MIN_ALIGNED_WINDOWS,
            "latest_ecb_fixing_is_fresh": 0 <= last_fixing_age <= MAX_STALE_DAYS,
            "all_aligned_targets_start_after_signal": all(
                row["target_first_start_fixing_date"] > row["feature_available_date"]
                and row["baseline_latest_fixing_date"] <= row["feature_available_date"]
                for row in aligned_rows
            ),
        }
        history_checks = {
            "ecb_include_history_returns_parseable_observations": history_stats["observation_rows"] > 0,
            "ecb_history_has_valid_from_for_at_least_99pct": history_stats["valid_from_fraction"] >= 0.99,
            "recent_first_valid_from_aligns_with_publication_window": publication_timing["status"] == "PASS",
            "full_history_first_valid_from_aligns_with_publication_window": (
                publication_timing["all_history_usd_observations"] >= MIN_FIXING_DATES
                and publication_timing["all_history_matching_fraction"] >= 0.95
            ),
        }
        checks = {**base_checks, **history_checks}
        result["sources"] = {
            "ofr_feature": {
                "status": "PINNED_HASHES_VERIFIED",
                "source_preflight_run_id": 46327506183,
                "source_preflight_commit": "352512f03feb00423d95b5c160a2454c0f71aee1",
                "artifacts": _artifact_summary(feature_source.get("artifacts", {})),
                "semantics": "Preliminary tri-party agency/GSE average rate minus preliminary tri-party Treasury average rate.",
                "availability_policy": "15:00 ET on the second subsequent SOFR business/effective-date index, inherited from the accepted OFR source preflight.",
            },
            "ecb": {
                "dataset": "EXR",
                "series_key": "D..EUR.SP00.A",
                "request_url": response.get("url", primary_url),
                "sha256": hashlib.sha256(body).hexdigest(),
                "bytes": len(body),
                "statistics": rate_stats,
                "history_request_url": history_response.get("url", history_url),
                "history_sha256": hashlib.sha256(history_body).hexdigest(),
                "history_bytes": len(history_body),
                "history_statistics": history_stats,
                "first_release_timing_probe": publication_timing,
                "currency_cross_method": "USD per currency = USD per EUR divided by currency units per EUR; EUR cross uses the published USD-per-EUR rate; USD itself is excluded.",
                "target_definition": "For each consecutive ECB fixing interval, median squared log return across all available USD crosses, requiring at least 20 currencies. No forward-fill.",
                "publication_timing": "ECB reference rates are normally published around 16:00 CET, based on the daily concertation around 14:10 CET; this is before the OFR feature's 15:00 ET availability time.",
                "revision_probe": delta_probe,
                "revision_history_status": (
                    "AVAILABLE_WITH_VALIDITY_INTERVALS"
                    if history_stats["valid_from_fraction"] >= 0.99
                    else "PARTIAL_OR_UNVERIFIED"
                ),
                "currency_coverage_fraction": currency_coverage,
            },
        }
        result["coverage"] = {
            "start_date": START_DATE,
            "requested_end_date": end_date,
            "first_fixing_date": fixing_dates[0].isoformat(),
            "last_fixing_date": fixing_dates[-1].isoformat(),
            "fixing_dates": len(fixing_dates),
            "currency_codes_including_eur_cross": currency_codes,
            "currency_count": len(currency_codes),
            "eligible_currency_count_95pct": eligible_currency_count,
            "daily_fx_rv_rows": len(daily_fx_rv),
            "daily_fx_rv_complete_rows": len(complete_daily),
            "daily_fx_rv_complete_fraction": complete_fraction,
            "daily_currency_count_min": min(currency_counts) if currency_counts else None,
            "daily_currency_count_median": median(currency_counts) if currency_counts else None,
            "daily_currency_count_max": max(currency_counts) if currency_counts else None,
            "aligned_forecast_windows": len(aligned_rows),
            "excluded_forecast_windows": len(exclusions),
            "first_feature_available_date": aligned_rows[0]["feature_available_date"].isoformat() if aligned_rows else None,
            "last_feature_available_date": aligned_rows[-1]["feature_available_date"].isoformat() if aligned_rows else None,
            "first_target_start_fixing_date": aligned_rows[0]["target_first_start_fixing_date"].isoformat() if aligned_rows else None,
            "last_target_end_fixing_date": aligned_rows[-1]["target_last_end_fixing_date"].isoformat() if aligned_rows else None,
            "latest_fixing_age_calendar_days": last_fixing_age,
        }
        result["acceptance_checks"] = checks
        if all(checks.values()):
            result["source_acceptance"] = "ACCEPTED"
            result["evidence_tier"] = "POINT_IN_TIME"
        elif (
            all(base_checks.values())
            and history_checks["ecb_include_history_returns_parseable_observations"]
            and history_checks["recent_first_valid_from_aligns_with_publication_window"]
        ):
            result["source_acceptance"] = "PROVISIONAL_ACCEPTED"
            result["evidence_tier"] = "PROVISIONAL"
        else:
            result["source_acceptance"] = "NOT_ACCEPTED"
            result["evidence_tier"] = "PROVISIONAL"
        result["execution_status"] = "COMPLETED"

        if artifact_dir is not None:
            artifact_dir.mkdir(parents=True, exist_ok=True)
            (artifact_dir / "ecb_reference_rates.csv").write_bytes(body)
            (artifact_dir / "ecb_history.xml").write_bytes(history_body)
            _write_csv(
                artifact_dir / "daily_fx_rv.csv",
                daily_fx_rv,
                ["start_date", "date", "fx_rv", "currency_count"],
            )
            _write_csv(
                artifact_dir / "forecast_alignment.csv",
                aligned_rows,
                [
                    "repo_observation_date", "feature_available_date",
                    "baseline_latest_fixing_date", "target_first_start_fixing_date",
                    "target_first_end_fixing_date", "target_last_end_fixing_date",
                    "wedge_level_pp", "wedge_rms_change_5_pp", "fx_rv_lag1",
                    "fx_rv_mean5", "fx_rv_mean22", "future_mean_fx_rv5",
                    "baseline_currency_count_min", "target_currency_count_min",
                ],
            )
            _write_csv(
                artifact_dir / "forecast_exclusions.csv",
                exclusions,
                ["repo_observation_date", "reason"],
            )
        return result
    except Exception as exc:
        result["execution_status"] = "ERROR"
        result["source_acceptance"] = "NOT_ACCEPTED"
        result["error"] = f"{type(exc).__name__}: {exc}"
        return result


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
    parser.add_argument("--artifact-dir", required=True)
    args = parser.parse_args()
    output = Path(args.output)
    result = run_preflight(
        args.source_sha,
        args.run_id,
        args.source_comment_id,
        args.source_control_pr,
        args.source_actor,
        artifact_dir=Path(args.artifact_dir),
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    return execution_exit_code(result)


if __name__ == "__main__":
    raise SystemExit(main())
