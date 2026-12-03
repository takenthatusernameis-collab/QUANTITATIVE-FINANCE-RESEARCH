#!/usr/bin/env python3
"""Read-only ECB BLS and Eurostat daily sovereign-yield source preflight."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import time
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin
from urllib.request import Request, urlopen

SCREEN_ID = "QFR-2026-12-02-ECB-BLS-EUROSTAT-SOURCE-SCREEN"
TASK_ID = "FRESH-HYPOTHESIS-DISCOVERY-2026-12-02"
OWNER = "takenthatusernameis-collab"
CONTROL_PR = "15"
ECB_FNET_URL = "https://data-api.ecb.europa.eu/service/data/BLS/BLS.Q..ALL.O.E.Z.B3.ST.S.FNET"
ECB_BFNET_URL = "https://data-api.ecb.europa.eu/service/data/BLS/BLS.Q..ALL.O.E.Z.B3.ST.S.BFNET"
ECB_RELEASE_INDEX = "https://www.ecb.europa.eu/stats/ecb_surveys/bank_lending_survey/html/all-releases.en.html"
EUROSTAT_DAILY_URL = "https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/irt_lt_mcby_d"
START_DATE = "2003-01-01"
TIMEOUT_SECONDS = 40
MAX_BYTES = 60_000_000
TRANSIENT_HTTP = {429, 500, 502, 503, 504}
MISSING_VALUES = {"", ":", "NA", "N/A", "NULL", "NAN", ".."}
NUMBER_WITH_FLAG = re.compile(r"^(-?\d+(?:\.\d+)?)([A-Za-z]*)$")
DATE_TEXT = re.compile(
    r"\b(\d{1,2})\s+"
    r"(January|February|March|April|May|June|July|August|September|October|November|December)"
    r"\s+(20\d{2})\b", re.IGNORECASE,
)
ISO_DATE_TEXT = re.compile(r"\b(20\d{2}-\d{2}-\d{2})\b")
COUNTRY_CODE = re.compile(r"^[A-Z]{2}$")
AGGREGATE_AREAS = {"U2", "EA", "EA18", "EA19", "EA20", "EU", "EU27_2020", "EU28"}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def validate_provenance(source_sha: str, run_id: str, source_comment_id: str,
                        source_control_pr: str, source_actor: str) -> None:
    if not re.fullmatch(r"[0-9a-f]{40}", source_sha):
        raise ValueError("source_sha must be a lowercase 40-character commit SHA")
    if not str(run_id).isdigit():
        raise ValueError("run_id must be numeric")
    if not str(source_comment_id).isdigit():
        raise ValueError("source_comment_id must be numeric")
    if str(source_control_pr) != CONTROL_PR:
        raise ValueError("source_control_pr must be the fixed control PR")
    if source_actor != OWNER:
        raise ValueError("source_actor is not the fixed repository owner")


def fetch_bytes(url: str, timeout: int = TIMEOUT_SECONDS) -> dict:
    """Bounded public fetch; HTTP 403/404 are source-feasibility evidence."""
    for attempt in range(2):
        request = Request(url, headers={
            "User-Agent": "QFR-public-research/1.0 (read-only ECB-Eurostat source preflight)",
            "Accept": "text/csv,text/tab-separated-values,application/xml,text/html,*/*",
        })
        try:
            with urlopen(request, timeout=timeout) as response:
                body = response.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES:
                    raise RuntimeError(f"response exceeded {MAX_BYTES} bytes")
                return {"status": response.status, "body": body, "url": response.geturl(),
                        "headers": dict(response.headers.items())}
        except HTTPError as exc:
            error_body = exc.read(4096)
            error_excerpt = " ".join(error_body.decode("utf-8", errors="replace").split())[:500]
            if exc.code in TRANSIENT_HTTP and attempt == 0:
                time.sleep(1)
                continue
            if exc.code in (403, 404):
                return {"status": exc.code, "body": b"", "url": url,
                        "headers": dict(exc.headers.items()) if exc.headers else {},
                        "error": f"HTTP {exc.code}",
                        "error_body_excerpt": error_excerpt or None}
            detail = f"; server response: {error_excerpt}" if error_excerpt else ""
            raise RuntimeError(f"HTTP {exc.code} for {url}{detail}") from exc
        except (URLError, TimeoutError) as exc:
            if attempt == 0:
                time.sleep(1)
                continue
            raise RuntimeError(f"network error for {url}: {exc}") from exc
    raise RuntimeError(f"bounded retries exhausted for {url}")


def response_metadata(response: dict, requested_url: str) -> dict:
    body = response.get("body", b"")
    headers = {str(k).lower(): v for k, v in response.get("headers", {}).items()}
    return {
        "url": response.get("url", requested_url),
        "http_status": response.get("status"),
        "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest() if body else None,
        "content_type": headers.get("content-type"),
        "last_modified": headers.get("last-modified"),
        "etag": headers.get("etag"),
        "error": response.get("error"),
        "error_body_excerpt": response.get("error_body_excerpt"),
    }


def _numeric_cell(raw: str) -> tuple[bool, bool]:
    """Return numeric/flag indicators without returning the observation value."""
    value = str(raw or "").strip()
    if value.upper() in MISSING_VALUES:
        return False, False
    compact = re.sub(r"\s+", "", value)
    match = NUMBER_WITH_FLAG.fullmatch(compact)
    if not match:
        raise ValueError("observation cell is neither numeric nor a recognised missing marker")
    return True, bool(match.group(2))


def parse_ecb_bls_csv(body: bytes, aggregation: str) -> dict:
    """Validate ECB flat CSV and return counts only, never observation values."""
    try:
        text = body.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("ECB BLS CSV is not UTF-8") from exc
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("ECB BLS CSV has no header")
    field_map = {str(name).strip().upper(): name for name in reader.fieldnames}
    required = {"REF_AREA", "TIME_PERIOD", "OBS_VALUE"}
    missing = sorted(required - set(field_map))
    if missing:
        raise ValueError(f"ECB BLS CSV is missing required columns: {missing}")

    seen: set[tuple[str, str]] = set()
    country_counts: Counter[str] = Counter()
    quarter_countries: dict[str, set[str]] = defaultdict(set)
    first_period: dict[str, str] = {}
    last_period: dict[str, str] = {}
    countries: set[str] = set()
    numeric = missing_count = flagged = aggregate_rows = row_count = 0

    for row in reader:
        if not row or not any(value not in (None, "") for value in row.values()):
            continue
        row_count += 1
        area = str(row.get(field_map["REF_AREA"], "") or "").strip().upper()
        period = str(row.get(field_map["TIME_PERIOD"], "") or "").strip().upper()
        if not area or not re.fullmatch(r"20\d{2}-Q[1-4]", period):
            raise ValueError("ECB BLS row has an invalid reference area or quarterly period")
        is_numeric, is_flagged = _numeric_cell(row.get(field_map["OBS_VALUE"], ""))
        numeric += int(is_numeric)
        missing_count += int(not is_numeric)
        flagged += int(is_flagged)

        if area in AGGREGATE_AREAS or not COUNTRY_CODE.fullmatch(area):
            aggregate_rows += 1
            continue
        key = (area, period)
        if key in seen:
            raise ValueError(f"duplicate ECB BLS country/period key: {area}/{period}")
        seen.add(key)
        countries.add(area)
        country_counts[area] += 1
        quarter_countries[period].add(area)
        first_period[area] = min(first_period.get(area, period), period)
        last_period[area] = max(last_period.get(area, period), period)

    return {
        "schema_valid": True, "aggregation_method": aggregation, "rows": row_count,
        "numeric_observations": numeric, "missing_observations": missing_count,
        "flagged_observations": flagged, "aggregate_or_noncountry_rows": aggregate_rows,
        "country_count": len(countries), "country_codes": sorted(countries),
        "country_observation_counts": dict(sorted(country_counts.items())),
        "country_first_period": dict(sorted(first_period.items())),
        "country_last_period": dict(sorted(last_period.items())),
        "quarter_country_counts": {
            period: len(areas) for period, areas in sorted(quarter_countries.items())
        },
    }


class ReleaseIndexParser(HTMLParser):
    """Extract release-link metadata only; page text is not retained."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[dict] = []
        self._href: str | None = None
        self._parts: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag.lower() == "a":
            self._href = dict(attrs).get("href")
            self._parts = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a" and self._href is not None:
            href = self._href.strip()
            label = " ".join(" ".join(self._parts).split())
            lowered = href.lower()
            if href and ("bls" in lowered or "bank_lending_survey" in lowered):
                release_date = extract_release_date(label) or extract_release_date(href)
                if ".html" in lowered and "all-releases" not in lowered:
                    self.links.append({
                        "url": urljoin(ECB_RELEASE_INDEX, href),
                        "label": label[:180],
                        "release_date": release_date,
                    })
            self._href = None
            self._parts = []


def extract_release_date(text: str) -> str | None:
    match = ISO_DATE_TEXT.search(text)
    if match:
        try:
            return date.fromisoformat(match.group(1)).isoformat()
        except ValueError:
            pass
    match = DATE_TEXT.search(text)
    if not match:
        return None
    try:
        return datetime.strptime(
            f"{match.group(1)} {match.group(2)} {match.group(3)}", "%d %B %Y"
        ).date().isoformat()
    except ValueError:
        return None


def parse_release_index(body: bytes) -> list[dict]:
    parser = ReleaseIndexParser()
    parser.feed(body.decode("utf-8", errors="replace"))
    unique = {item["url"]: item for item in parser.links}
    return sorted(unique.values(),
                  key=lambda item: (item["release_date"] or "0000-00-00", item["url"]))


class PageTextParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def page_date_metadata(body: bytes) -> dict:
    parser = PageTextParser()
    parser.feed(body.decode("utf-8", errors="replace"))
    text = " ".join(" ".join(parser.parts).split())
    dates = []
    for match in ISO_DATE_TEXT.finditer(text):
        if match.group(1) not in dates:
            dates.append(match.group(1))
    for match in DATE_TEXT.finditer(text):
        parsed = extract_release_date(match.group(0))
        if parsed and parsed not in dates:
            dates.append(parsed)
    return {"date_tokens_found": len(dates), "first_date_token": dates[0] if dates else None}


def select_release_samples(links: list[dict], maximum: int = 5) -> list[dict]:
    dated = [item for item in links if item.get("release_date")]
    if not dated:
        return links[:maximum]
    chosen = []
    for target_year in (2003, 2010, 2015, 2020, 2026):
        candidate = min(dated, key=lambda item: abs(int(item["release_date"][:4]) - target_year))
        if candidate not in chosen:
            chosen.append(candidate)
    return sorted(chosen[:maximum], key=lambda item: item.get("release_date") or "")


def parse_eurostat_daily_tsv(body: bytes) -> dict:
    """Validate daily Eurostat TSV structure and summarise coverage only."""
    try:
        text = body.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("Eurostat TSV is not UTF-8") from exc
    lines = [line for line in text.splitlines() if line.strip() and not line.startswith("#")]
    if not lines:
        raise ValueError("Eurostat TSV has no header")
    header = lines[0].split("\t")
    separator = chr(92)
    if len(header) < 2 or separator not in header[0]:
        raise ValueError("Eurostat TSV header lacks dimension/time-period separator")
    dimension_text, time_dimension = header[0].split(separator, 1)
    if time_dimension.strip().upper() != "TIME_PERIOD":
        raise ValueError("Eurostat TSV does not expose TIME_PERIOD as its time dimension")
    dimensions = [name.strip().lower() for name in dimension_text.split(",")]
    if "geo" not in dimensions:
        raise ValueError("Eurostat TSV has no geo dimension")
    time_periods = [item.strip() for item in header[1:]]
    if not time_periods:
        raise ValueError("Eurostat TSV has no daily date columns")
    for period in time_periods:
        try:
            date.fromisoformat(period)
        except ValueError as exc:
            raise ValueError(f"Eurostat daily column is not an ISO date: {period}") from exc

    seen_series: set[tuple[str, ...]] = set()
    country_counts: Counter[str] = Counter()
    first_period: dict[str, str] = {}
    last_period: dict[str, str] = {}
    unit_counts: Counter[str] = Counter()
    frequency_counts: Counter[str] = Counter()
    yearly_countries: dict[str, set[str]] = defaultdict(set)
    numeric = missing_count = flagged = row_count = noncountry_rows = 0

    for line in lines[1:]:
        cells = line.split("\t")
        if len(cells) != len(time_periods) + 1:
            raise ValueError("Eurostat TSV row width does not match the header")
        keys = tuple(item.strip() for item in cells[0].split(","))
        if len(keys) != len(dimensions):
            raise ValueError("Eurostat TSV series key width does not match dimension header")
        if keys in seen_series:
            raise ValueError("Eurostat TSV contains a duplicate series key")
        seen_series.add(keys)
        row_count += 1
        key_map = dict(zip(dimensions, keys))
        geo = key_map["geo"].upper()
        unit_counts[key_map.get("unit", "UNKNOWN")] += 1
        frequency_counts[key_map.get("freq", "D")] += 1
        if key_map.get("freq", "D").upper() != "D" or not COUNTRY_CODE.fullmatch(geo):
            noncountry_rows += 1
            continue

        for period, raw in zip(time_periods, cells[1:]):
            is_numeric, is_flagged = _numeric_cell(raw)
            numeric += int(is_numeric)
            missing_count += int(not is_numeric)
            flagged += int(is_flagged)
            if is_numeric:
                country_counts[geo] += 1
                yearly_countries[period[:4]].add(geo)
                first_period[geo] = min(first_period.get(geo, period), period)
                last_period[geo] = max(last_period.get(geo, period), period)

    return {
        "schema_valid": True, "rows": row_count, "daily_columns": len(time_periods),
        "first_period": time_periods[0], "last_period": time_periods[-1],
        "numeric_observations": numeric, "missing_observations": missing_count,
        "flagged_observations": flagged, "noncountry_or_nondaily_rows": noncountry_rows,
        "country_count": len(country_counts), "country_codes": sorted(country_counts),
        "country_numeric_observation_counts": dict(sorted(country_counts.items())),
        "country_first_period": dict(sorted(first_period.items())),
        "country_last_period": dict(sorted(last_period.items())),
        "unit_series_counts": dict(sorted(unit_counts.items())),
        "frequency_series_counts": dict(sorted(frequency_counts.items())),
        "year_country_counts": {
            year: len(countries) for year, countries in sorted(yearly_countries.items())
        },
    }


def _build_ecb_url(aggregation: str, end_period: str) -> str:
    if aggregation not in {"FNET", "BFNET"}:
        raise ValueError("unsupported ECB BLS aggregation method")
    base = ECB_FNET_URL if aggregation == "FNET" else ECB_BFNET_URL
    return f"{base}?startPeriod=2003-Q1&endPeriod={end_period}&format=csvdata"


def _build_eurostat_url(end_date: str) -> str:
    return f"{EUROSTAT_DAILY_URL}?format=TSV&startPeriod={START_DATE}&endPeriod={end_date}"


def run_preflight(source_sha: str, run_id: str, source_comment_id: str,
                  source_control_pr: str, source_actor: str, fetcher=fetch_bytes,
                  as_of_date: date | None = None) -> dict:
    validate_provenance(source_sha, run_id, source_comment_id, source_control_pr, source_actor)
    started = utc_now()
    current_date = as_of_date or datetime.now(timezone.utc).date()
    current_quarter = (current_date.month - 1) // 3 + 1
    end_period = f"{current_date.year}-Q{current_quarter}"
    end_date = current_date.isoformat()
    urls = {
        "ecb_fnet": _build_ecb_url("FNET", end_period),
        "ecb_bfnet": _build_ecb_url("BFNET", end_period),
        "eurostat_daily_yields": _build_eurostat_url(end_date),
        "ecb_release_index": ECB_RELEASE_INDEX,
    }
    source_results: dict[str, dict] = {}
    parsed: dict[str, dict] = {}

    for name in ("ecb_fnet", "ecb_bfnet", "eurostat_daily_yields", "ecb_release_index"):
        response = fetcher(urls[name])
        source_results[name] = response_metadata(response, urls[name])
        if response.get("status") != 200:
            source_results[name]["source_route_status"] = "UNAVAILABLE"
            continue
        body = response.get("body", b"")
        if name == "ecb_fnet":
            parsed[name] = parse_ecb_bls_csv(body, "FNET")
        elif name == "ecb_bfnet":
            parsed[name] = parse_ecb_bls_csv(body, "BFNET")
        elif name == "eurostat_daily_yields":
            parsed[name] = parse_eurostat_daily_tsv(body)
        else:
            links = parse_release_index(body)
            sample_pages = []
            for item in select_release_samples(links):
                page_response = fetcher(item["url"])
                page_result = {
                    **response_metadata(page_response, item["url"]),
                    "release_date_from_index": item.get("release_date"),
                    "release_label": item.get("label", ""),
                }
                if page_response.get("status") == 200:
                    page_result.update(page_date_metadata(page_response.get("body", b"")))
                sample_pages.append(page_result)
            dated = [item["release_date"] for item in links if item.get("release_date")]
            parsed[name] = {
                "schema_valid": bool(links),
                "release_link_count": len(links),
                "dated_release_link_count": len(dated),
                "date_range": {
                    "first": min(dated, default=None), "last": max(dated, default=None)
                },
                "sample_pages": sample_pages,
            }

    fnet = set(parsed.get("ecb_fnet", {}).get("country_codes", []))
    bfnet = set(parsed.get("ecb_bfnet", {}).get("country_codes", []))
    eurostat = set(parsed.get("eurostat_daily_yields", {}).get("country_codes", []))
    common_fnet_bfnet = fnet & bfnet
    common_with_yields = (fnet | bfnet) & eurostat
    gates = {
        "ecb_fnet_http_200_and_schema": source_results["ecb_fnet"].get("http_status") == 200
            and parsed.get("ecb_fnet", {}).get("schema_valid") is True
            and parsed.get("ecb_fnet", {}).get("rows", 0) > 0,
        "ecb_bfnet_http_200_and_schema": source_results["ecb_bfnet"].get("http_status") == 200
            and parsed.get("ecb_bfnet", {}).get("schema_valid") is True
            and parsed.get("ecb_bfnet", {}).get("rows", 0) > 0,
        "eurostat_daily_http_200_and_schema": source_results["eurostat_daily_yields"].get("http_status") == 200
            and parsed.get("eurostat_daily_yields", {}).get("schema_valid") is True
            and parsed.get("eurostat_daily_yields", {}).get("numeric_observations", 0) > 0,
        "ecb_release_index_http_200_and_dated_links": source_results["ecb_release_index"].get("http_status") == 200
            and parsed.get("ecb_release_index", {}).get("dated_release_link_count", 0) > 0,
        "country_panel_overlap": bool(common_with_yields),
    }
    limitations = [
        "This is a bounded source-feasibility screen, not source acceptance or hypothesis admission.",
        "The ECB BLS queries use the fixed standard question for enterprise credit standards over the past three months; FNET and BFNET country coverage is measured separately.",
        "The ECB guide states that most country results are unweighted FNET, while weighted national results are published for Bulgaria, Malta and Slovakia; BFNET does not itself establish a stable comparable panel.",
        "ECB BLS Data Portal series are disseminated when the dated BLS report is published, but current API responses do not establish immutable historical first-release vintages.",
        "Eurostat SDMX exposes the latest dataset version only; prior observation versions are not retained by that API. The daily yield series cannot independently establish historical point-in-time target vintages.",
        "Eurostat yields can differ in bond definitions across countries; series availability and overlapping country coverage do not establish economic comparability.",
        "Only hashes, response metadata, aggregate counts and coverage are retained. Raw source bodies and observation values are not persisted.",
        "No target spread construction, model, backtest, holdout inspection, PnL, strategy ranking or trading decision is performed.",
    ]
    return {
        "screen_id": SCREEN_ID, "task_id": TASK_ID,
        "execution_status": "COMPLETED", "source_acceptance": "NOT_ACCEPTED",
        "evidence_tier": "PROVISIONAL_TECHNICAL_ONLY",
        "hypothesis_status": "IDEA_NOT_ADMITTED", "model_status": "NOT_RUN",
        "backtest_status": "NOT_RUN", "raw_source_bodies_persisted": False,
        "observation_values_persisted": False, "source_sha": source_sha,
        "run_id": str(run_id), "source_comment_id": str(source_comment_id),
        "source_control_pr": str(source_control_pr), "source_actor": source_actor,
        "started_at_utc": started, "finished_at_utc": utc_now(),
        "requested_interval": {"start": START_DATE, "end": end_date, "ecb_end_period": end_period},
        "sources": source_results, "coverage": parsed,
        "country_panel_comparison": {
            "ecb_fnet_country_count": len(fnet),
            "ecb_bfnet_country_count": len(bfnet),
            "ecb_fnet_bfnet_intersection_count": len(common_fnet_bfnet),
            "ecb_fnet_bfnet_intersection": sorted(common_fnet_bfnet),
            "eurostat_daily_country_count": len(eurostat),
            "ecb_any_to_eurostat_country_intersection_count": len(common_with_yields),
            "ecb_any_to_eurostat_country_intersection": sorted(common_with_yields),
            "fnet_country_codes_without_eurostat_match": sorted(fnet - eurostat),
            "eurostat_country_codes_without_fnet_match": sorted(eurostat - fnet),
        },
        "source_gates": gates, "limitations": limitations,
        "disposition": (
            "Keep the candidate IDEA — NOT ADMITTED. Do not admit or backtest from technical "
            "endpoint success alone. Source vintage, sample composition, country-panel stability, "
            "bond comparability and target timing require separate review."
        ),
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
    output = Path(args.output)
    try:
        result = run_preflight(
            args.source_sha, args.run_id, args.source_comment_id,
            args.source_control_pr, args.source_actor,
        )
        output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps({
            "execution_status": result["execution_status"],
            "source_acceptance": result["source_acceptance"],
            "source_gates": result["source_gates"],
            "country_panel_comparison": result["country_panel_comparison"],
        }, indent=2, sort_keys=True))
        return execution_exit_code(result)
    except Exception as exc:
        error = {
            "screen_id": SCREEN_ID, "task_id": TASK_ID,
            "execution_status": "ERROR", "source_acceptance": "NOT_ACCEPTED",
            "evidence_tier": "INCONCLUSIVE", "hypothesis_status": "IDEA_NOT_ADMITTED",
            "model_status": "NOT_RUN", "backtest_status": "NOT_RUN",
            "source_sha": args.source_sha, "run_id": str(args.run_id),
            "source_comment_id": str(args.source_comment_id),
            "source_control_pr": str(args.source_control_pr), "source_actor": args.source_actor,
            "error_type": type(exc).__name__, "error": str(exc),
            "finished_at_utc": utc_now(),
        }
        output.write_text(json.dumps(error, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps(error, indent=2, sort_keys=True))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
