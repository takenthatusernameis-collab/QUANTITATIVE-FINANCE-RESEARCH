#!/usr/bin/env python3
"""Bounded read-only OFR tri-party collateral-rate and NY Fed SOFR source preflight."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import time
from datetime import date, datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

OFR_META_URL = "https://data.financialresearch.gov/v1/metadata/query"
OFR_SERIES_URL = "https://data.financialresearch.gov/v1/series/timeseries"
NYFED_SOFR_URL = "https://markets.newyorkfed.org/api/rates/secured/sofr/search.json"
START_DATE = "2018-04-02"
TIMEOUT_SECONDS = 35
MAX_BYTES = 20_000_000
MIN_SERIES_ROWS = 1500
MIN_PAIRED_ROWS = 1200
MIN_ALIGNED_WINDOWS = 1200
MAX_MISSING_FRACTION = 0.35
MAX_STALE_DAYS = 10

SERIES = {
    "agency_gse": {
        "mnemonic": "REPO-TRIV1_AR_AG-P",
        "expected_name_terms": ("tri-party", "agency", "preliminary"),
    },
    "treasury": {
        "mnemonic": "REPO-TRIV1_AR_T-P",
        "expected_name_terms": ("tri-party", "treasury", "preliminary"),
    },
}

OFR_REPO_DATASET_URL = "https://www.financialresearch.gov/short-term-funding-monitor/datasets/repo/"
OFR_DOCUMENTATION_URL = "https://www.financialresearch.gov/short-term-funding-monitor/documentation/"
NYFED_SOFR_URL_PAGE = "https://www.newyorkfed.org/markets/reference-rates/sofr"
NYFED_PUBLICATION_URL = "https://www.newyorkfed.org/markets/reference-rates/additional-information-about-reference-rates"


def build_url(base: str, params: dict[str, str]) -> str:
    return base + "?" + urlencode(params)


def fetch_bytes(url: str) -> dict:
    transient = {429, 500, 502, 503, 504}
    for attempt in range(2):
        request = Request(url, headers={
            "User-Agent": "QFR-public-research/1.0 (read-only OFR and NY Fed source feasibility)",
            "Accept": "application/json,*/*",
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


def fetch_json(url: str, fetcher=fetch_bytes) -> tuple[object, dict]:
    response = fetcher(url)
    if response.get("status") != 200:
        raise RuntimeError(f"HTTP {response.get('status')} for {url}")
    body = response["body"]
    payload = json.loads(body.decode("utf-8"))
    headers = {str(k).lower(): v for k, v in response.get("headers", {}).items()}
    return payload, {
        "url": response.get("url", url),
        "http_status": response["status"],
        "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
        "content_type": headers.get("content-type"),
        "last_modified": headers.get("last-modified"),
        "etag": headers.get("etag"),
    }


def parse_ofr_pairs(payload: object) -> tuple[dict[date, float | None], dict]:
    if not isinstance(payload, list):
        raise ValueError("OFR timeseries response is not a list")
    values: dict[date, float | None] = {}
    invalid = 0
    for item in payload:
        if not isinstance(item, list) or len(item) != 2:
            invalid += 1
            continue
        day = date.fromisoformat(str(item[0]))
        if day in values:
            raise ValueError(f"duplicate OFR observation date {day.isoformat()}")
        raw = item[1]
        if raw is None:
            values[day] = None
            continue
        number = float(raw)
        if not math.isfinite(number):
            invalid += 1
            continue
        values[day] = number
    if invalid:
        raise ValueError(f"OFR timeseries contains {invalid} malformed or non-finite rows")
    ordered = sorted(values)
    nonnull = sum(value is not None for value in values.values())
    return values, {
        "rows": len(values),
        "nonnull_rows": nonnull,
        "null_rows": len(values) - nonnull,
        "missing_fraction": (len(values) - nonnull) / len(values) if values else 1.0,
        "first_date": ordered[0].isoformat() if ordered else None,
        "last_date": ordered[-1].isoformat() if ordered else None,
    }


def parse_sofr_rows(payload: object) -> tuple[dict[date, dict], dict]:
    if not isinstance(payload, dict) or not isinstance(payload.get("refRates"), list):
        raise ValueError("NY Fed response lacks a refRates list")
    rows: dict[date, dict] = {}
    invalid = 0
    revised = 0
    percentile_missing = 0
    rate_missing = 0
    volume_missing = 0

    def optional_number(raw, field):
        if raw is None or str(raw).strip().upper() in ("", "NA", "N/A", "NULL"):
            return None
        number = float(raw)
        if not math.isfinite(number):
            raise ValueError(f"non-finite {field}")
        return number

    for item in payload["refRates"]:
        if not isinstance(item, dict) or item.get("type") != "SOFR":
            continue
        day = date.fromisoformat(str(item["effectiveDate"]))
        if day in rows:
            raise ValueError(f"duplicate NY Fed SOFR effective date {day.isoformat()}")
        try:
            p1 = optional_number(item.get("percentPercentile1"), "percentPercentile1")
            p99 = optional_number(item.get("percentPercentile99"), "percentPercentile99")
            rate = optional_number(item.get("percentRate"), "percentRate")
            volume = optional_number(item.get("volumeInBillions"), "volumeInBillions")
        except (TypeError, ValueError, OverflowError) as exc:
            invalid += 1
            if invalid <= 3:
                raise ValueError(
                    f"invalid NY Fed SOFR row on {day.isoformat()}: {type(exc).__name__}: {exc}; "
                    f"keys={sorted(str(key) for key in item)}"
                ) from exc
            continue
        if p1 is None or p99 is None:
            percentile_missing += 1
            dispersion = None
        else:
            if p99 < p1:
                invalid += 1
                if invalid <= 3:
                    raise ValueError(f"inverted SOFR percentile bounds on {day.isoformat()}")
                continue
            dispersion = p99 - p1
        if rate is None:
            rate_missing += 1
        if volume is None:
            volume_missing += 1
        indicator = str(item.get("revisionIndicator", "")).strip().lower()
        if indicator not in ("", "0", "false", "none", "null"):
            revised += 1
        rows[day] = {
            "p1": p1,
            "p99": p99,
            "rate": rate,
            "volume_in_billions": volume,
            "tail_dispersion": dispersion,
            "revision_indicator": item.get("revisionIndicator"),
        }
    if invalid:
        raise ValueError(f"NY Fed SOFR response contains {invalid} invalid SOFR rows")
    ordered = sorted(rows)
    return rows, {
        "rows": len(rows),
        "first_date": ordered[0].isoformat() if ordered else None,
        "last_date": ordered[-1].isoformat() if ordered else None,
        "revision_flagged_rows": revised,
        "percentile_missing_rows": percentile_missing,
        "percentile_missing_fraction": percentile_missing / len(rows) if rows else 1.0,
        "rate_missing_rows": rate_missing,
        "volume_missing_rows": volume_missing,
        "tail_dispersion_units": "percentage points (99th percentile minus 1st percentile)",
    }

def metadata_summary(payload: object, mnemonic: str, expected_terms: tuple[str, ...]) -> dict:
    if not isinstance(payload, dict):
        raise ValueError(f"metadata for {mnemonic} is not an object")
    if str(payload.get("mnemonic", "")).upper() != mnemonic.upper():
        raise ValueError(f"metadata mnemonic mismatch for {mnemonic}")
    description = payload.get("description") or {}
    schedule = payload.get("schedule") or {}
    name = str(description.get("name", ""))
    vintage = str(description.get("vintage", ""))
    vintage_approach = str(description.get("vintage_approach", ""))
    searchable = (name + " " + vintage + " " + vintage_approach).lower()
    missing_terms = [term for term in expected_terms if term.lower() not in searchable]
    if missing_terms:
        raise ValueError(f"{mnemonic} metadata missing expected terms: {missing_terms}")
    if "preliminary" not in vintage.lower() and "preliminary" not in vintage_approach.lower():
        raise ValueError(f"{mnemonic} is not identified as a preliminary series")
    return {
        "mnemonic": mnemonic,
        "name": name,
        "vintage": vintage,
        "vintage_approach": vintage_approach,
        "schedule": schedule,
        "description": description.get("description"),
        "notes": description.get("notes"),
    }


def paired_repo_coverage(
    agency: dict[date, float | None],
    treasury: dict[date, float | None],
) -> dict:
    union_dates = sorted(set(agency) | set(treasury))
    common_dates = sorted(set(agency) & set(treasury))
    complete_dates = [
        day for day in common_dates
        if agency[day] is not None and treasury[day] is not None
    ]
    return {
        "date_union_count": len(union_dates),
        "date_intersection_count": len(common_dates),
        "paired_nonnull_count": len(complete_dates),
        "paired_nonnull_fraction": len(complete_dates) / len(union_dates) if union_dates else 0.0,
    }


def align_two_business_day_lag(
    agency: dict[date, float | None],
    treasury: dict[date, float | None],
    sofr: dict[date, dict],
) -> dict:
    calendar = sorted(sofr)
    index_by_date = {day: index for index, day in enumerate(calendar)}
    aligned = []
    paired_dates = sorted(set(agency) & set(treasury))
    for day in paired_dates:
        ag = agency[day]
        tsy = treasury[day]
        if ag is None or tsy is None or day not in index_by_date:
            continue
        index = index_by_date[day]
        available_index = index + 2
        if available_index + 5 >= len(calendar):
            continue
        available_date = calendar[available_index]
        target_dates = calendar[available_index + 1:available_index + 6]
        target_values = [sofr[target_day]["tail_dispersion"] for target_day in target_dates]
        if len(target_values) != 5 or any(
            value is None or not isinstance(value, (int, float)) or not math.isfinite(value)
            for value in target_values
        ):
            continue
        if target_dates[0] <= available_date:
            raise AssertionError("look-ahead alignment error: target must follow feature availability")
        aligned.append({
            "repo_observation_date": day,
            "feature_available_date": available_date,
            "target_first_effective_date": target_dates[0],
            "target_last_effective_date": target_dates[-1],
            "collateral_rate_wedge": ag - tsy,
            "future_mean_sofr_tail_dispersion": sum(target_values) / 5.0,
        })
    return {
        "complete_forecast_windows": len(aligned),
        "first_feature_available_date": aligned[0]["feature_available_date"].isoformat() if aligned else None,
        "last_feature_available_date": aligned[-1]["feature_available_date"].isoformat() if aligned else None,
        "first_target_effective_date": aligned[0]["target_first_effective_date"].isoformat() if aligned else None,
        "last_target_effective_date": aligned[-1]["target_last_effective_date"].isoformat() if aligned else None,
        "target_window_business_days": 5,
        "repo_publication_lag_business_days": 2,
        "signal_available_time_et": "15:00",
        "sofr_publication_time_et": "approximately 08:00 on the publication day; value date is the prior business day",
        "sofr_same_day_revision_cutoff_et": "approximately 14:30; only same-day revisions above the documented threshold",
        "target_starts_after_signal_availability": True,
    }


def _age_days(now: date, last: str | None) -> int | None:
    if not last:
        return None
    return (now - date.fromisoformat(last)).days


def run_preflight(
    source_sha: str,
    run_id: str,
    source_comment_id: str,
    source_control_pr: str,
    source_actor: str,
    fetcher=fetch_bytes,
    now: datetime | None = None,
) -> dict:
    if len(source_sha) != 40 or any(ch not in "0123456789abcdef" for ch in source_sha):
        raise ValueError("source_sha must be a lowercase 40-character commit SHA")
    if source_control_pr != "15" or source_actor != "takenthatusernameis-collab":
        raise ValueError("dispatch provenance does not match the fixed control surface")
    if not source_comment_id.isdigit():
        raise ValueError("source_comment_id must be numeric")

    current = now or datetime.now(timezone.utc)
    today = current.astimezone(timezone.utc).date()
    end_date = today.isoformat()
    provenance = {
        "run_id": str(run_id),
        "source_commit_sha": source_sha,
        "source_comment_id": source_comment_id,
        "source_control_pr": source_control_pr,
        "source_actor": source_actor,
        "retrieved_at_utc": current.astimezone(timezone.utc).isoformat(timespec="seconds"),
    }

    try:
        metadata = {}
        metadata_hashes = {}
        ofr_series = {}
        ofr_artifacts = {}
        disclosure_edits = {}
        for key, spec in SERIES.items():
            mnemonic = spec["mnemonic"]
            meta_url = build_url(OFR_META_URL, {"mnemonic": mnemonic})
            meta_payload, meta_artifact = fetch_json(meta_url, fetcher)
            metadata[key] = metadata_summary(meta_payload, mnemonic, spec["expected_name_terms"])
            metadata_hashes[key] = meta_artifact

            data_url = build_url(OFR_SERIES_URL, {
                "mnemonic": mnemonic,
                "start_date": START_DATE,
                "end_date": end_date,
                "time_format": "date",
            })
            data_payload, data_artifact = fetch_json(data_url, fetcher)
            ofr_series[key], ofr_stats = parse_ofr_pairs(data_payload)
            ofr_artifacts[key] = {**data_artifact, "statistics": ofr_stats}

            edits_url = build_url(OFR_SERIES_URL, {
                "mnemonic": mnemonic,
                "label": "disclosure_edits",
                "start_date": START_DATE,
                "end_date": end_date,
                "time_format": "date",
            })
            edits_payload, edits_artifact = fetch_json(edits_url, fetcher)
            if not isinstance(edits_payload, list):
                raise ValueError(f"disclosure-edits response for {mnemonic} is not a list")
            disclosure_edits[key] = {
                "rows": len(edits_payload),
                "sha256": edits_artifact["sha256"],
                "first_date": str(edits_payload[0][0]) if edits_payload else None,
                "last_date": str(edits_payload[-1][0]) if edits_payload else None,
            }

        sofr_url = build_url(NYFED_SOFR_URL, {
            "startDate": START_DATE,
            "endDate": end_date,
            "type": "rate",
        })
        sofr_payload, sofr_artifact = fetch_json(sofr_url, fetcher)
        sofr, sofr_stats = parse_sofr_rows(sofr_payload)

        agency, treasury = ofr_series["agency_gse"], ofr_series["treasury"]
        agency_stats = ofr_artifacts["agency_gse"]["statistics"]
        treasury_stats = ofr_artifacts["treasury"]["statistics"]
        paired_dates = sorted(set(agency) & set(treasury))
        paired_coverage = paired_repo_coverage(agency, treasury)
        alignment = align_two_business_day_lag(agency, treasury, sofr)

        agency_age = _age_days(today, agency_stats["last_date"])
        treasury_age = _age_days(today, treasury_stats["last_date"])
        sofr_age = _age_days(today, sofr_stats["last_date"])
        checks = {
            "agency_series_has_minimum_history": agency_stats["rows"] >= MIN_SERIES_ROWS,
            "treasury_series_has_minimum_history": treasury_stats["rows"] >= MIN_SERIES_ROWS,
            "agency_series_starts_near_sofr_launch": bool(agency_stats["first_date"]) and agency_stats["first_date"] <= "2018-04-05",
            "treasury_series_starts_near_sofr_launch": bool(treasury_stats["first_date"]) and treasury_stats["first_date"] <= "2018-04-05",
            "agency_latest_observation_is_fresh": agency_age is not None and 0 <= agency_age <= MAX_STALE_DAYS,
            "treasury_latest_observation_is_fresh": treasury_age is not None and 0 <= treasury_age <= MAX_STALE_DAYS,
            "sofr_has_minimum_history": sofr_stats["rows"] >= MIN_SERIES_ROWS,
            "sofr_percentile_missingness_is_bounded": sofr_stats["percentile_missing_fraction"] <= 0.01,
            "sofr_starts_near_launch": bool(sofr_stats["first_date"]) and sofr_stats["first_date"] <= "2018-04-05",
            "sofr_latest_observation_is_fresh": sofr_age is not None and 0 <= sofr_age <= MAX_STALE_DAYS,
            "paired_repo_observations_are_sufficient": paired_coverage["paired_nonnull_count"] >= MIN_PAIRED_ROWS,
            "paired_repo_missingness_is_bounded": paired_coverage["paired_nonnull_fraction"] >= 1.0 - MAX_MISSING_FRACTION,
            "aligned_five_day_forecast_windows_are_sufficient": alignment["complete_forecast_windows"] >= MIN_ALIGNED_WINDOWS,
            "two_business_day_alignment_is_forward_only": alignment["target_starts_after_signal_availability"],
        }
        accepted = all(checks.values())
        return {
            "screen_id": "QFR-OFR-TRIPARTY-COLLATERAL-WEDGE-SOURCE-PREFLIGHT",
            "execution_status": "COMPLETED",
            "source_acceptance": "ACCEPTED" if accepted else "NOT_ACCEPTED",
            "hypothesis_status": "NOT_ADMITTED",
            "backtest_status": "NOT_RUN",
            **provenance,
            "research_candidate": {
                "working_question": "Does the lagged tri-party agency/GSE-minus-Treasury collateral-rate wedge predict the next-five-business-day SOFR 99th-minus-1st percentile dispersion beyond its own recent dispersion?",
                "mechanism": "Collateral-class funding-cost divergence may reveal segmentation or funding pressure that precedes wider dispersion in Treasury-collateral repo transaction rates.",
                "claim_boundary": "Predictive association only; no causal claim and no trading-strategy or profitability claim.",
                "feature": "Preliminary tri-party agency/GSE average rate minus preliminary tri-party Treasury average rate, excluding Federal Reserve transactions.",
                "target": "Mean SOFR 99th-minus-1st percentile rate spread over the five SOFR effective-date observations after the signal becomes available.",
            },
            "sources": {
                "ofr": {
                    "provider": "Office of Financial Research, U.S. Treasury",
                    "dataset": "U.S. Repo Markets Data Release",
                    "dataset_url": OFR_REPO_DATASET_URL,
                    "documentation_url": OFR_DOCUMENTATION_URL,
                    "preliminary_release_schedule": "Daily at approximately 15:00; tri-party observations generally available with a two-business-day lag.",
                    "final_series_schedule": "Quarterly; final series cover the previous quarter and are not revised in subsequent releases.",
                    "missingness_semantics": "Missing values may indicate no trading or disclosure edits to protect confidential participant information; no values are filled.",
                    "series": metadata,
                    "metadata_artifacts": metadata_hashes,
                    "data_artifacts": ofr_artifacts,
                    "disclosure_edit_summaries": disclosure_edits,
                    "vintage_policy": "The selected series are explicitly preliminary (-P). Final series are separate; preliminary observations may differ from later quarterly final values. This screen does not substitute final values for preliminary observations.",
                },
                "nyfed": {
                    "provider": "Federal Reserve Bank of New York",
                    "series": "SOFR rate and transaction-rate percentiles",
                    "api_url": sofr_artifact["url"],
                    "source_page": NYFED_SOFR_URL_PAGE,
                    "publication_information": NYFED_PUBLICATION_URL,
                    "publication_schedule": "SOFR is published approximately 08:00 ET on the business day following its value date; same-day corrections may be published approximately 14:30 ET. The signal is assumed available after 15:00 ET.",
                    "same_day_revision_policy": "Same-day only; documented threshold applies; revisionIndicator is retained and counted.",
                    "data_artifact": sofr_artifact,
                    "statistics": sofr_stats,
                },
            },
            "coverage": {
                "agency_gse": {**agency_stats, "age_days": agency_age},
                "treasury": {**treasury_stats, "age_days": treasury_age},
                "paired_repo_date_union": paired_coverage["date_union_count"],
                "paired_repo_date_intersection": paired_coverage["date_intersection_count"],
                "paired_nonnull_repo_dates": paired_coverage["paired_nonnull_count"],
                "paired_nonnull_fraction": paired_coverage["paired_nonnull_fraction"],
                "sofr": {**sofr_stats, "age_days": sofr_age},
                "aligned_forecast_windows": alignment,
            },
            "acceptance_checks": checks,
            "limitations": [
                "Preliminary OFR series may differ from later quarterly final series; the frozen research specification must use only the preliminary series.",
                "OFR missing values can reflect disclosure edits or no trading; missing values are not imputed.",
                "The collateral-rate wedge is not a pure credit-risk measure and may reflect collateral composition, transaction mix and market segmentation.",
                "SOFR percentiles summarize the published transaction-rate distribution; they are not transaction-level microdata.",
                "The research question is predictive, not causal, and does not imply a trading edge.",
            ],
            "raw_data_persisted": False,
            "no_model_or_backtest_run": True,
        }
    except Exception as exc:
        return {
            "screen_id": "QFR-OFR-TRIPARTY-COLLATERAL-WEDGE-SOURCE-PREFLIGHT",
            "execution_status": "ERROR",
            "source_acceptance": "NOT_ACCEPTED",
            "hypothesis_status": "NOT_ADMITTED",
            "backtest_status": "NOT_RUN",
            **provenance,
            "execution_errors": [f"{type(exc).__name__}: {exc}"],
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
    result = run_preflight(
        args.source_sha, args.run_id, args.source_comment_id,
        args.source_control_pr, args.source_actor,
    )
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps(result, indent=2, sort_keys=True))
    return execution_exit_code(result)


if __name__ == "__main__":
    raise SystemExit(main())
