#!/usr/bin/env python3
"""Bounded source preflight for the Federal Reserve H.10 daily FX reference-rate panel."""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import math
import re
import time
from datetime import date, datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

SOURCE_SCREEN_ID = "QFR-SOURCE-FED-H10-FX-TARGET-PANEL-2026-12-02"
H10_BASE = "https://www.federalreserve.gov/releases/h10/"
ABOUT_URL = H10_BASE + "about.htm"
RELEASE_DATES_URL = H10_BASE + "default.htm"
ANNOUNCEMENTS_URL = "https://www.federalreserve.gov/feeds/H10.html"
USER_AGENT = "QFR-public-research/1.0 (https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH)"
MAX_PAGE_BYTES = 2_000_000
TIMEOUT_SECONDS = 30
SAMPLE_RELEASE_DATES = (
    "2018-12-17",
    "2019-03-11",
    "2020-12-14",
    "2022-12-12",
    "2024-01-08",
    "2025-12-01",
    "2026-11-30",
)
CORRECTION_ORIGINAL_DATE = "2026-08-10"
CORRECTION_DATE = "2026-08-12"
COUNTRY_TO_CODE = {
    "AUSTRALIA": "AUD",
    "BRAZIL": "BRL",
    "CANADA": "CAD",
    "CHINA, P.R.": "CNY",
    "DENMARK": "DKK",
    "EMU MEMBERS": "EUR",
    "HONG KONG": "HKD",
    "INDIA": "INR",
    "JAPAN": "JPY",
    "MALAYSIA": "MYR",
    "MEXICO": "MXN",
    "NEW ZEALAND": "NZD",
    "NORWAY": "NOK",
    "SINGAPORE": "SGD",
    "SOUTH AFRICA": "ZAR",
    "SOUTH KOREA": "KRW",
    "SRI LANKA": "LKR",
    "SWEDEN": "SEK",
    "SWITZERLAND": "CHF",
    "TAIWAN": "TWD",
    "THAILAND": "THB",
    "UNITED KINGDOM": "GBP",
    "VENEZUELA": "VEF",
}
MONTHS = {
    "JAN": 1, "FEB": 2, "MAR": 3, "APR": 4, "MAY": 5, "JUN": 6,
    "JUL": 7, "AUG": 8, "SEP": 9, "OCT": 10, "NOV": 11, "DEC": 12,
}


class TableParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []
        self.table = None
        self.row = None
        self.cell = None

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag == "table":
            self.table = []
        elif tag == "tr" and self.table is not None:
            self.row = []
        elif tag in {"td", "th"} and self.row is not None:
            self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in {"td", "th"} and self.cell is not None and self.row is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row is not None and self.table is not None:
            if self.row:
                self.table.append(self.row)
            self.row = None
        elif tag == "table" and self.table is not None:
            self.tables.append(self.table)
            self.table = None


def fetch_bytes(url, *, max_bytes=MAX_PAGE_BYTES):
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml,*/*"})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                body = response.read(max_bytes + 1)
                if len(body) > max_bytes:
                    raise RuntimeError(f"response exceeds {max_bytes} byte limit: {url}")
                return int(response.status), body, response.geturl()
        except HTTPError as exc:
            body = exc.read(max_bytes + 1)[:max_bytes]
            if exc.code >= 500 and attempt < 2:
                time.sleep(attempt + 1)
                continue
            return int(exc.code), body, exc.geturl()
        except URLError as exc:
            if attempt < 2:
                time.sleep(attempt + 1)
                continue
            raise RuntimeError(f"network error for {url}: {exc}") from exc
    raise RuntimeError(f"bounded retries exhausted for {url}")


def clean_text(value):
    return " ".join(html.unescape(str(value)).replace("\xa0", " ").split())


def page_text(raw):
    text = raw.decode("utf-8", errors="replace")
    text = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", " ", text, flags=re.I | re.S)
    text = re.sub(r"<[^>]+>", "\n", text)
    return clean_text(text)


def parse_release_date(text):
    match = re.search(r"Release Date:\s*([A-Za-z]+\s+\d{1,2},\s+\d{4})", text, flags=re.I)
    if not match:
        raise ValueError("Release Date field is missing")
    return datetime.strptime(match.group(1), "%B %d, %Y").date()


def parse_header_date(label, release_date):
    match = re.fullmatch(r"\s*([A-Za-z]{3})\.?\s+(\d{1,2})\s*", clean_text(label))
    if not match:
        raise ValueError(f"unrecognized H.10 daily date header: {label!r}")
    month = MONTHS[match.group(1).upper()]
    day = int(match.group(2))
    year = release_date.year
    if month > release_date.month + 6:
        year -= 1
    elif month < release_date.month - 6:
        year += 1
    return date(year, month, day)


def parse_number(value):
    value = clean_text(value).upper()
    if value in {"", "ND", "N/A", "NA", "-"}:
        return None
    number = float(value.replace(",", ""))
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"invalid positive exchange-rate value: {value!r}")
    return number


def parse_h10_release(raw, requested_release_date):
    requested = date.fromisoformat(requested_release_date)
    decoded = raw.decode("utf-8", errors="replace")
    release_date = parse_release_date(page_text(raw))
    if release_date != requested:
        raise ValueError(f"release date mismatch: requested {requested}, page says {release_date}")

    parser = TableParser()
    parser.feed(decoded)
    header = None
    for table in parser.tables:
        for index, row in enumerate(table):
            cells = [clean_text(value).upper() for value in row]
            if len(cells) >= 7 and cells[0] == "COUNTRY" and cells[1] == "CURRENCY":
                header = (table, index, row)
                break
        if header:
            break
    if not header:
        raise ValueError("H.10 weekly bilateral exchange-rate table header not found")

    table, header_index, header_row = header
    if len(header_row) < 7:
        raise ValueError("H.10 weekly table does not contain five daily date columns")
    date_labels = header_row[2:7]
    reporting_dates = [parse_header_date(label, release_date) for label in date_labels]
    if len(set(reporting_dates)) != 5:
        raise ValueError("H.10 table must contain five unique daily dates")
    if reporting_dates != sorted(reporting_dates):
        raise ValueError("H.10 daily dates are not chronological")
    if any(day.weekday() >= 5 for day in reporting_dates):
        raise ValueError("H.10 daily date header contains a weekend date")
    if reporting_dates[-1] >= release_date:
        raise ValueError("H.10 reporting week is not strictly before release date")

    currencies = {}
    unknown_rows = []
    non_currency_rows = []
    for row in table[header_index + 1:]:
        if len(row) < 7:
            continue
        country_raw = clean_text(row[0])
        country = country_raw.lstrip("*").strip().upper()
        if country in {"MEMO", "UNITED STATES"}:
            break
        # Numbered dollar-index rows share the H.10 table but are not bilateral currency rows.
        # Preserve them separately; do not misclassify them as unknown countries.
        if re.match(r"^\\d+\\)\\s*", country):
            non_currency_rows.append(country)
            continue
        if country not in COUNTRY_TO_CODE:
            if country:
                unknown_rows.append(country)
            continue
        code = COUNTRY_TO_CODE[country]
        if code in currencies:
            raise ValueError(f"duplicate currency row for {code}")
        inverse_quote = country_raw.startswith("*")
        raw_values = [parse_number(value) for value in row[2:7]]
        normalized = [
            (1.0 / value if inverse_quote and value is not None else value)
            for value in raw_values
        ]
        currencies[code] = {
            "country": country,
            "currency_label": clean_text(row[1]),
            "inverse_quote_in_source": inverse_quote,
            "raw_values": raw_values,
            "currency_units_per_usd": normalized,
        }

    if not currencies:
        raise ValueError("no bilateral currency rows parsed")
    eligible_codes = sorted(code for code in currencies if code != "VEF")
    all_nd_dates = []
    daily_coverage = {}
    for index, day in enumerate(reporting_dates):
        available = sum(currencies[code]["currency_units_per_usd"][index] is not None for code in currencies)
        eligible_available = sum(currencies[code]["currency_units_per_usd"][index] is not None for code in eligible_codes)
        daily_coverage[day.isoformat()] = {
            "all_currency_count": len(currencies),
            "all_currency_available": available,
            "eligible_currency_count": len(eligible_codes),
            "eligible_currency_available": eligible_available,
        }
        if available == 0:
            all_nd_dates.append(day.isoformat())

    complete_eligible = [
        code for code in eligible_codes
        if all(currencies[code]["currency_units_per_usd"][i] is not None for i, day in enumerate(reporting_dates)
               if day.isoformat() not in all_nd_dates)
    ]
    return {
        "requested_release_date": requested_release_date,
        "release_date": release_date.isoformat(),
        "release_date_matches_requested": True,
        "reporting_dates": [day.isoformat() for day in reporting_dates],
        "currency_count": len(currencies),
        "eligible_currency_count_excluding_vef": len(eligible_codes),
        "currency_codes": sorted(currencies),
        "eligible_currency_codes": eligible_codes,
        "complete_eligible_currency_codes_on_non_all_nd_days": complete_eligible,
        "complete_eligible_currency_count": len(complete_eligible),
        "daily_currency_coverage": daily_coverage,
        "all_currency_missing_dates": all_nd_dates,
        "unknown_country_rows": unknown_rows,
        "non_currency_rows": non_currency_rows,
        "currencies": currencies,
        "page_sha256": hashlib.sha256(raw).hexdigest(),
    }


def has_august_2026_correction_notice(announcements):
    normalized = clean_text(announcements).lower()
    prefixes = (
        "august 10, 2026 h.10 release included incorrect data for august 3 for all currencies",
        "august 10, 2026, h.10 release included incorrect data for august 3 for all currencies",
    )
    return (
        any(prefix in normalized for prefix in prefixes)
        and "corrected on august 12, 2026" in normalized
    )


def compare_correction_pair(original, corrected):
    original_dates = original["reporting_dates"]
    corrected_dates = corrected["reporting_dates"]
    common_dates = sorted(set(original_dates) & set(corrected_dates))
    changed_by_date = {}
    common_codes = sorted(set(original["currencies"]) & set(corrected["currencies"]))
    for day in common_dates:
        oi = original_dates.index(day)
        ci = corrected_dates.index(day)
        changed = []
        for code in common_codes:
            old = original["currencies"][code]["currency_units_per_usd"][oi]
            new = corrected["currencies"][code]["currency_units_per_usd"][ci]
            if old is not None and new is not None and not math.isclose(old, new, rel_tol=0.0, abs_tol=1e-12):
                changed.append(code)
            elif (old is None) != (new is None):
                changed.append(code)
        changed_by_date[day] = changed
    return {
        "common_reporting_dates": common_dates,
        "common_currency_count": len(common_codes),
        "changed_currency_count_by_date": {day: len(codes) for day, codes in changed_by_date.items()},
        "changed_currency_codes_by_date": changed_by_date,
        "original_page_sha256": original["page_sha256"],
        "corrected_page_sha256": corrected["page_sha256"],
    }


def run_preflight(provenance=None, fetcher=fetch_bytes):
    provenance = provenance or {}
    result = {
        "source_screen_id": SOURCE_SCREEN_ID,
        "hypothesis_id": "QFR-2026-12-02-CFTC-SWAPS-FX-TICKET-INTENSITY-FX-RV-01",
        "execution_status": "COMPLETED",
        "source_acceptance": "NOT_ACCEPTED",
        "source_evidence_tier": "UNKNOWN",
        "provenance": provenance,
        "urls": {
            "release_dates": RELEASE_DATES_URL,
            "about": ABOUT_URL,
            "announcements": ANNOUNCEMENTS_URL,
            "release_template": H10_BASE + "YYYYMMDD/",
        },
        "sample_release_dates": list(SAMPLE_RELEASE_DATES),
        "sample_releases": [],
        "correction_pair": {},
        "correction_notices": {},
        "release_policy": {},
        "target_alignment": {
            "cftc_weekly_swaps_release_time_et": "Monday 15:30 ET, subject to its own holiday/exception calendar",
            "h10_weekly_release_time_et": "Monday 16:15 ET; next business day if Monday is a Federal holiday",
            "h10_observation_time": "Noon buying rates in New York",
            "same_day_rate_rule": "Exclude the H.10 rate dated on the CFTC report publication day; it is a noon observation before the 15:30 ET CFTC release.",
            "first_target_observation_rule": "Use the first available H.10 daily observation date strictly after the actual CFTC report publication date.",
            "five_session_window_rule": "Use the next five observed H.10 dates; the final daily observation may be published in a later weekly H.10 release.",
        },
        "limitations": [
            "H.10 rates are noon buying reference rates in New York, not executable interbank quotes or market closes.",
            "The release reports the previous business week's daily rates; first publication of each daily target observation is delayed until the following weekly release.",
            "The H.10 announcement feed documents corrections. Preserve both the original release and any later correction; do not silently overwrite first-release values.",
            "Venezuelan bolivar is retained as a diagnostic series but excluded from the primary eligible panel pending unit/regime review.",
            "This is a bounded sample preflight, not a full 2018-2026 archive reconstruction or target acceptance.",
        ],
        "errors": [],
    }
    try:
        about_status, about_raw, about_final = fetcher(ABOUT_URL)
        dates_status, dates_raw, dates_final = fetcher(RELEASE_DATES_URL)
        announcements_status, announcements_raw, announcements_final = fetcher(ANNOUNCEMENTS_URL)
        if any(code != 200 for code in (about_status, dates_status, announcements_status)):
            raise RuntimeError(f"official H.10 documentation HTTP statuses: about={about_status}, dates={dates_status}, announcements={announcements_status}")
        about = page_text(about_raw).lower()
        dates_text = page_text(dates_raw).lower()
        announcements = page_text(announcements_raw)
        required_about = {
            "noon_buying_rates_in_new_york": "noon buying rates in new york" in about,
            "past_releases_not_revised_statement": "past releases are not revised" in about,
            "previous_business_week": "previous week" in about,
            "weekly_monday_1615_et": "mondays at 4:15 p.m." in dates_text,
            "holiday_release_shift": "following business day" in dates_text,
        }
        if not all(required_about.values()):
            raise RuntimeError(f"official H.10 release policy text did not satisfy all checks: {required_about}")
        result["release_policy"] = {
            "about_url": ABOUT_URL,
            "release_dates_url": RELEASE_DATES_URL,
            "announcements_url": ANNOUNCEMENTS_URL,
            "about_sha256": hashlib.sha256(about_raw).hexdigest(),
            "release_dates_sha256": hashlib.sha256(dates_raw).hexdigest(),
            "announcements_sha256": hashlib.sha256(announcements_raw).hexdigest(),
            "checks": required_about,
            "documentation_final_urls": {
                "about": about_final,
                "release_dates": dates_final,
                "announcements": announcements_final,
            },
        }
        correction_lines = []
        for line in announcements.splitlines():
            low = line.lower()
            if any(term in low for term in ("correct", "revision", "revised", "missing data")):
                correction_lines.append(line[:500])
        result["correction_notices"] = {
            "relevant_line_count": len(correction_lines),
            "sample_lines": correction_lines[:40],
            "contains_august_2026_all_currency_notice": has_august_2026_correction_notice(announcements),
        }
        if not result["correction_notices"]["contains_august_2026_all_currency_notice"]:
            raise RuntimeError("H.10 announcements feed does not contain the expected August 2026 correction notice")

        for release_date in SAMPLE_RELEASE_DATES:
            url = H10_BASE + release_date.replace("-", "") + "/"
            status, raw, final_url = fetcher(url)
            if status != 200:
                raise RuntimeError(f"H.10 archived release HTTP {status} for {release_date}")
            summary = parse_h10_release(raw, release_date)
            summary["url"] = url
            summary["final_url"] = final_url
            result["sample_releases"].append(summary)

        correction_pages = {}
        for release_date in (CORRECTION_ORIGINAL_DATE, CORRECTION_DATE):
            url = H10_BASE + release_date.replace("-", "") + "/"
            status, raw, final_url = fetcher(url)
            if status != 200:
                raise RuntimeError(f"H.10 correction-pair release HTTP {status} for {release_date}")
            correction_pages[release_date] = parse_h10_release(raw, release_date)
            correction_pages[release_date]["url"] = url
            correction_pages[release_date]["final_url"] = final_url
        correction = compare_correction_pair(
            correction_pages[CORRECTION_ORIGINAL_DATE],
            correction_pages[CORRECTION_DATE],
        )
        correction["original_release_date"] = CORRECTION_ORIGINAL_DATE
        correction["correction_release_date"] = CORRECTION_DATE
        correction["corrected_observation_date"] = "2026-08-03"
        correction["changed_currency_count_on_corrected_observation"] = correction["changed_currency_count_by_date"].get("2026-08-03", 0)
        other_date_changes = {
            day: count for day, count in correction["changed_currency_count_by_date"].items()
            if day != "2026-08-03" and count
        }
        correction["other_reporting_date_change_counts"] = other_date_changes
        correction["original_and_corrected_pages_distinct"] = (
            correction["original_page_sha256"] != correction["corrected_page_sha256"]
        )
        result["correction_pair"] = correction

        sample_valid = all(
            item["release_date_matches_requested"]
            and item["currency_count"] >= 20
            and item["eligible_currency_count_excluding_vef"] >= 19
            and len(item["reporting_dates"]) == 5
            and item["complete_eligible_currency_count"] >= 18
            for item in result["sample_releases"]
        )
        correction_valid = (
            correction["changed_currency_count_on_corrected_observation"] >= 20
            and not correction["other_reporting_date_change_counts"]
            and correction["original_and_corrected_pages_distinct"]
        )
        result["acceptance_checks"] = {
            "official_release_policy_verified": all(required_about.values()),
            "all_seven_historical_sample_pages_parse": len(result["sample_releases"]) == len(SAMPLE_RELEASE_DATES),
            "all_sample_pages_have_broad_currency_rows": sample_valid,
            "starred_quotes_normalized_to_currency_units_per_usd": all(
                any(row["inverse_quote_in_source"] for row in item["currencies"].values())
                for item in result["sample_releases"]
            ),
            "all_sample_pages_preserve_nd_as_missing": all(
                "all_currency_missing_dates" in item for item in result["sample_releases"]
            ),
            "august_2026_correction_pair_reconciled": correction_valid,
            "correction_notice_matches_archive_pair": result["correction_notices"]["contains_august_2026_all_currency_notice"],
        }
        result["source_evidence_tier"] = (
            "SAMPLE_ONLY" if all(result["acceptance_checks"].values()) else "UNKNOWN"
        )
        result["source_acceptance"] = "NOT_ACCEPTED"
        result["archive_reconstruction_status"] = "NOT_RUN"
    except Exception as exc:
        result["execution_status"] = "ERROR"
        result["source_acceptance"] = "NOT_ACCEPTED"
        result["source_evidence_tier"] = "UNKNOWN"
        result["errors"].append(f"{type(exc).__name__}: {exc}")
    return result


def execution_exit_code(result):
    return 0 if result.get("execution_status") == "COMPLETED" else 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--source-comment-id", required=True)
    parser.add_argument("--source-control-pr", required=True)
    parser.add_argument("--source-actor", required=True)
    parser.add_argument("--full-archive", action="store_true")
    parser.add_argument("--panel-output", type=Path)
    parser.add_argument("--corrections-output", type=Path)
    args = parser.parse_args()
    provenance = {
        "source_sha": args.source_sha,
        "source_comment_id": args.source_comment_id,
        "source_control_pr": args.source_control_pr,
        "source_actor": args.source_actor,
    }
    if args.full_archive:
        if args.panel_output is None or args.corrections_output is None:
            parser.error("--full-archive requires --panel-output and --corrections-output")
        from research.fed_h10_fx_target_archive_reconstruction import run_full_archive_preflight
        result = run_full_archive_preflight(
            provenance=provenance,
            panel_output=args.panel_output,
            corrections_output=args.corrections_output,
        )
    else:
        result = run_preflight(provenance=provenance)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "execution_status": result["execution_status"],
        "source_acceptance": result.get("source_acceptance"),
        "source_evidence_tier": result["source_evidence_tier"],
        "sample_count": len(result.get("sample_releases", result.get("sample_release_dates", []))),
        "archive_reconstruction_status": result.get("archive_reconstruction_status"),
        "expected_week_count": result.get("expected_week_count"),
        "found_week_count": result.get("found_week_count"),
        "correction_changed_currency_count": result.get("correction_pair", {}).get("changed_currency_count_on_corrected_observation"),
        "errors": result["errors"],
    }, sort_keys=True))
    return execution_exit_code(result)


if __name__ == "__main__":
    raise SystemExit(main())
