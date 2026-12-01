#!/usr/bin/env python3
"""Bounded, metadata-only feasibility screen for EIA weekly gas storage and NYMEX futures prices."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import re
import time
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from decimal import Decimal, InvalidOperation
from urllib.parse import urlencode, urlsplit, urlunsplit, parse_qsl

from research.h41_alfred_initial_release_preflight import (
    eligible_vintage_dates as eligible_alfred_vintage_dates,
    fetch_request as fetch_alfred_request,
    parse_download as parse_alfred_download,
    parse_download_form as parse_alfred_download_form,
    summarize_download_response as summarize_alfred_download_response,
    summarize_download_form as summarize_alfred_download_form,
)

try:
    import xlrd
except ImportError:  # Installed by the task-specific source-preflight workflow.
    xlrd = None

SOURCE_SCREEN_ID = "QFR-SOURCE-EIA-WNGSR-REGIONAL-STORAGE-2026-12-01"
USER_AGENT = "QFR-public-research/1.0 (https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH)"
URLS = {
    "current_release_csv": "https://ir.eia.gov/ngs/wngsr.csv",
    "history_xls": "https://ir.eia.gov/ngs/ngshistory.xls",
    "revision_history_xls": "https://ir.eia.gov/ngs/revisions.xls",
    "sampling_variability_xls": "https://ir.eia.gov/ngs/cvhistory.xls",
    "schedule_html": "https://ir.eia.gov/ngs/schedule.html",
    "revision_policy_html": "https://ir.eia.gov/ngs/revisions.html",
    "methodology_html": "https://ir.eia.gov/ngs/methodology.html",
    "sample_reselection_2024_html": "https://ir.eia.gov/ngs/samplechanges2024.html",
    "spot_prices_html": "https://www.eia.gov/dnav/ng/hist/rngwhhdD.htm",
    "spot_series_html": "https://www.eia.gov/dnav/ng/ng_pri_fut_s1_d.htm",
    "spot_price_methodology_pdf": "https://www.eia.gov/naturalgas/monthly/pdf/appendix_a.pdf",
    "eia_2023_release_delay_html": "https://www.eia.gov/pressroom/releases/press545.php",
    "futures_definitions_html": "https://www.eia.gov/dnav/ng/TblDefs/ng_pri_fut_tbldef2.asp",
    "region_transition_2015_html": "https://ir.eia.gov/ngs/faqregions.html",
    "sample_reselection_2018_html": "https://ir.eia.gov/ngs/samplechanges2018.html",
    "futures_contract_1_html": "https://www.eia.gov/dnav/ng/hist/rngc1d.htm",
    "futures_contract_2_html": "https://www.eia.gov/dnav/ng/hist/rngc2d.htm",
    "futures_contract_3_html": "https://www.eia.gov/dnav/ng/hist/rngc3d.htm",
}
MAX_BYTES = 30_000_000
ALFRED_TRACKING_BOUNDARY = "2014-12-17"
ALFRED_SERIES_FIRST_DATE = "2014-12-10"
ALFRED_OBSERVATION_FIRST_DATE = "1997-01-07"
ALFRED_MAX_DOWNLOAD_BYTES = 20_000_000
ALFRED_MAX_VINTAGES_PER_REQUEST = 450
ALFRED_URLS = {
    "download_form": "https://alfred.stlouisfed.org/series/downloaddata?seid=DHHNGSP",
    "series_page": "https://alfred.stlouisfed.org/series?seid=DHHNGSP",
    "release_page": "https://alfred.stlouisfed.org/release?rid=342",
}
TIMEOUT_SECONDS = 35
DATE_FORMATS = (
    "%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%d-%b-%Y", "%d-%b-%y",
    "%b %d, %Y", "%B %d, %Y", "%Y-%m-%d %H:%M:%S",
)
MONTHS = {name.lower(): number for number, name in enumerate(
    ("", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
) if name}
REGIONAL_FEATURE_FIELDS = ("east", "midwest", "mountain", "pacific", "south_central")
FUTURES_CONSTANT_MATURITY_DAYS = 45
FUTURES_HISTORY_LAST_DATE = "2024-04-05"
FIRST_REGULAR_FIVE_REGION_WEEK_ENDING = "2015-11-13"
SPECIAL_EIA_SCHEDULE_DATES = {date(2018, 12, 5), date(2023, 11, 9), date(2023, 11, 16)}
CO_RELEASED_WEEK_ENDINGS = {date(2023, 11, 3), date(2023, 11, 10)}
EIA_SPECIAL_RELEASE_EVENTS = [{
    "event": "2023 EIA systems-upgrade delay",
    "original_scheduled_release_date": "2023-11-09",
    "actual_release_date": "2023-11-16",
    "affected_week_endings_inferred_from_friday_reporting_cadence": ["2023-11-03", "2023-11-10"],
    "treatment": "Exclude both co-released week-ending rows and conservatively exclude adjacent event windows.",
    "source_url": URLS["eia_2023_release_delay_html"],
}]


def fetch_bytes(url: str, *, max_bytes: int = MAX_BYTES):
    request = Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": "text/html,text/csv,application/vnd.ms-excel,*/*",
    })
    for attempt in range(3):
        try:
            with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                body = response.read(max_bytes + 1)
                if len(body) > max_bytes:
                    raise RuntimeError(f"response exceeds {max_bytes} byte limit: {url}")
                headers = {str(k).lower(): str(v) for k, v in response.headers.items()}
                return int(response.status), body, response.geturl(), headers
        except HTTPError as exc:
            body = exc.read(max_bytes + 1)[:max_bytes]
            if exc.code >= 500 and attempt < 2:
                time.sleep(attempt + 1)
                continue
            return int(exc.code), body, exc.geturl(), {str(k).lower(): str(v) for k, v in exc.headers.items()}
        except URLError as exc:
            if attempt < 2:
                time.sleep(attempt + 1)
                continue
            raise RuntimeError(f"network error for {url}: {exc}") from exc
    raise RuntimeError(f"bounded retries exhausted for {url}")


def parse_date_text(value):
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if not isinstance(value, str):
        return None
    text = re.sub(r"\s+", " ", value.strip())
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            pass
    return None


class TableRowParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows = []
        self._row = None
        self._cell = None

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag == "tr":
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in ("td", "th") and self._cell is not None and self._row is not None:
            self._row.append(re.sub(r"\s+", " ", "".join(self._cell)).strip())
            self._cell = None
        elif tag == "tr" and self._row is not None:
            if self._row:
                self.rows.append(self._row)
            self._row = None
            self._cell = None


def parse_wngsr_csv(raw: bytes):
    text = raw.decode("utf-8-sig", errors="strict")
    match = re.search(
        r"Released:\s*(.+?)\s+for the Week Ending\s+([^\"\r\n]+)",
        text, re.IGNORECASE,
    )
    if not match:
        raise ValueError("current WNGSR CSV does not expose a parseable release timestamp and week-ending date")
    release_text = re.sub(r"\s*\(eastern time\)\s*$", "", match.group(1).strip(), flags=re.IGNORECASE)
    release_text = release_text.replace("a.m.", "AM").replace("p.m.", "PM").replace("A.M.", "AM").replace("P.M.", "PM")
    release_dt = None
    for fmt in ("%B %d, %Y at %I:%M %p", "%b %d, %Y at %I:%M %p"):
        try:
            release_dt = datetime.strptime(release_text, fmt)
            break
        except ValueError:
            pass
    if release_dt is None:
        raise ValueError(f"unrecognized WNGSR release timestamp: {release_text!r}")
    week_end = parse_date_text(match.group(2).strip())
    if not week_end:
        raise ValueError(f"unrecognized WNGSR week-ending date: {match.group(2)!r}")
    rows = list(csv.reader(io.StringIO(text)))
    known_regions = {"east", "midwest", "mountain", "pacific", "south central", "salt", "nonsalt", "total"}
    regions = []
    for row in rows:
        if row and row[0].strip().lower() in known_regions:
            regions.append(row[0].strip())
    return {
        "release_timestamp_local": release_dt.isoformat(timespec="minutes"),
        "release_timezone": "America/New_York",
        "week_ending": week_end,
        "region_rows": regions,
        "region_row_count": len(regions),
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }


def parse_daily_price_html(raw: bytes, *, label: str, min_observations: int = 100):
    html = raw.decode("utf-8", errors="replace")
    parser = TableRowParser()
    parser.feed(html)
    pattern = re.compile(r"^(\d{4})\s+([A-Za-z]{3})-\s*(\d{1,2})\s+to\s+[A-Za-z]{3}-\s*(\d{1,2})$")
    observations = []
    for row in parser.rows:
        if len(row) < 6:
            continue
        row_label = row[0].replace("\xa0", " ").strip()
        match = pattern.match(row_label)
        if not match:
            continue
        year, month_name, first_day, last_day = match.groups()
        month = MONTHS.get(month_name.lower())
        if month is None:
            continue
        start = date(int(year), month, int(first_day))
        end = start + timedelta(days=4)
        if end.day != int(last_day):
            end_month = start.month + 1 if start.month < 12 else 1
            end_year = start.year if start.month < 12 else start.year + 1
            end = date(end_year, end_month, int(last_day))
        for offset, raw_value in enumerate(row[1:6]):
            value_text = raw_value.replace(",", "").strip()
            if not value_text or value_text in {"-", "--", "NA", "W"}:
                continue
            try:
                value = float(value_text)
            except ValueError as exc:
                raise ValueError(f"unparseable {label} value {value_text!r} on {start + timedelta(days=offset)}") from exc
            day = start + timedelta(days=offset)
            if day <= end:
                if value <= 0 or not math.isfinite(value):
                    raise ValueError(f"invalid {label} value on {day}")
                observations.append({"date": day.isoformat(), "value": value})
    observations.sort(key=lambda item: item["date"])
    dates = [item["date"] for item in observations]
    if len(dates) != len(set(dates)):
        raise ValueError(f"{label} page contains duplicate daily observations")
    if len(observations) < min_observations:
        raise ValueError(f"{label} parser found too few observations: {len(observations)}")
    return {
        "observation_count": len(observations),
        "first_date": dates[0],
        "last_date": dates[-1],
        "duplicate_dates": 0,
        "nonpositive_values": 0,
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "observations": observations,
    }


def parse_spot_prices_html(raw: bytes, *, min_observations: int = 100):
    parsed = parse_daily_price_html(raw, label="Henry Hub spot price", min_observations=min_observations)
    parsed.pop("observations")
    parsed["target_source_note"] = (
        "EIA daily Henry Hub spot series; EIA NGM Appendix A identifies the series as an average of daily closing spot prices from Refinitiv."
    )
    return parsed


def _first_day_of_month_after(day: date, months_after: int):
    month_index = day.year * 12 + day.month - 1 + months_after
    year, month_zero = divmod(month_index, 12)
    return date(year, month_zero + 1, 1)


def _easter_sunday(year):
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return date(year, month, day)


def _nymex_holidays_for_calendar_year(year):
    holidays = set()
    new_year = date(year, 1, 1)
    if new_year.weekday() == 5:
        holidays.add(new_year - timedelta(days=1))
    elif new_year.weekday() == 6:
        holidays.add(new_year + timedelta(days=1))
    else:
        holidays.add(new_year)

    fixed = [
        date(year, 7, 4),
        date(year, 12, 25),
    ]
    if year >= 2022:
        fixed.append(date(year, 6, 19))
    holidays.update(_observed_fixed_holiday(day) for day in fixed)
    holidays.update({
        _nth_weekday(year, 1, 0, 3),
        _nth_weekday(year, 2, 0, 3),
        _easter_sunday(year) - timedelta(days=2),
        _last_weekday(year, 5, 0),
        _nth_weekday(year, 9, 0, 1),
        _nth_weekday(year, 11, 3, 4),
    })
    return holidays


def nymex_settlement_holidays(year):
    candidates = set()
    for calendar_year in (year - 1, year, year + 1):
        candidates.update(_nymex_holidays_for_calendar_year(calendar_year))
    return {day for day in candidates if day.year == year}


def _add_nymex_business_days(day, offset):
    if offset == 0:
        return day
    step = 1 if offset > 0 else -1
    remaining = abs(offset)
    cursor = day
    while remaining:
        cursor += timedelta(days=step)
        holidays = nymex_settlement_holidays(cursor.year)
        if cursor.weekday() < 5 and cursor not in holidays:
            remaining -= 1
    return cursor


def _contract1_delivery_month(trade_date):
    for months_after in range(1, 7):
        delivery_month = _first_day_of_month_after(trade_date, months_after)
        last_trade_day = _add_nymex_business_days(delivery_month, -3)
        if trade_date <= last_trade_day:
            return delivery_month
    raise ValueError(f"unable to identify NYMEX Contract 1 delivery month on {trade_date}")


def build_constant_maturity_series(contract_observations, target_days=FUTURES_CONSTANT_MATURITY_DAYS):
    if target_days <= 0:
        raise ValueError("constant-maturity target must be positive")
    maps = {}
    for contract in (1, 2, 3):
        observations = contract_observations.get(contract)
        if not observations:
            raise ValueError(f"missing NYMEX contract {contract} observations")
        mapping = {}
        for item in observations:
            day = item["date"]
            if day in mapping:
                raise ValueError(f"duplicate NYMEX contract {contract} date {day}")
            value = float(item["value"])
            if value <= 0 or not math.isfinite(value):
                raise ValueError(f"invalid NYMEX contract {contract} value on {day}")
            mapping[day] = value
        maps[contract] = mapping

    all_dates = sorted(set().union(*(set(mapping) for mapping in maps.values())))
    result = []
    pair_counts = Counter()
    missing_pair_dates = []
    for day_text in all_dates:
        day = date.fromisoformat(day_text)
        first_delivery_month = _contract1_delivery_month(day)
        delivery_months = {
            contract: _first_day_of_month_after(first_delivery_month, contract - 1)
            for contract in (1, 2, 3)
        }
        delivery_days = {
            contract: (delivery_months[contract] - day).days
            for contract in (1, 2, 3)
        }
        if delivery_days[1] <= target_days <= delivery_days[2]:
            left, right = 1, 2
        elif delivery_days[2] <= target_days <= delivery_days[3]:
            left, right = 2, 3
        else:
            raise ValueError(f"45-day-to-delivery maturity is not bracketed by adjacent contracts on {day_text}")
        if day_text not in maps[left] or day_text not in maps[right]:
            missing_pair_dates.append(day_text)
            continue
        left_days, right_days = delivery_days[left], delivery_days[right]
        fraction = (target_days - left_days) / (right_days - left_days)
        value = maps[left][day_text] + fraction * (maps[right][day_text] - maps[left][day_text])
        if value <= 0 or not math.isfinite(value):
            raise ValueError(f"invalid constant-maturity price on {day_text}")
        result.append({"date": day_text, "value": value})
        pair_counts[f"{left}-{right}"] += 1

    if not result:
        raise ValueError("no valid 45-day-to-delivery observations were constructed")
    canonical = "".join(f'{item["date"]},{item["value"]:.12f}\n' for item in result).encode()
    return {
        "target_maturity_days_to_delivery_start": target_days,
        "observation_count": len(result),
        "first_date": result[0]["date"],
        "last_date": result[-1]["date"],
        "interpolation_pair_counts": dict(sorted(pair_counts.items())),
        "missing_pair_date_count": len(missing_pair_dates),
        "missing_pair_date_examples": missing_pair_dates[:20],
        "sha256": hashlib.sha256(canonical).hexdigest(),
        "synthetic_not_executable": True,
        "construction": (
            "Linear calendar-day interpolation to 45 days before delivery-month start. Contract 1 "
            "is selected using the NYMEX third-business-day-prior last-trading-day rule and the "
            "NYMEX settlement holiday calendar; Contract 2 and 3 are successive delivery months."
        ),
        "observations": result,
    }

def _nth_weekday(year, month, weekday, occurrence):
    first = date(year, month, 1)
    return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (occurrence - 1))


def _last_weekday(year, month, weekday):
    if month == 12:
        last = date(year, 12, 31)
    else:
        last = date(year, month + 1, 1) - timedelta(days=1)
    return last - timedelta(days=(last.weekday() - weekday) % 7)


def _observed_fixed_holiday(day):
    if day.weekday() == 5:
        return day - timedelta(days=1)
    if day.weekday() == 6:
        return day + timedelta(days=1)
    return day


def _federal_holidays_for_calendar_year(year):
    fixed = [
        date(year, 1, 1),
        date(year, 7, 4),
        date(year, 11, 11),
        date(year, 12, 25),
    ]
    if year >= 2021:
        fixed.append(date(year, 6, 19))
    holidays = {_observed_fixed_holiday(day) for day in fixed}
    holidays.update({
        _nth_weekday(year, 1, 0, 3),
        _nth_weekday(year, 2, 0, 3),
        _last_weekday(year, 5, 0),
        _nth_weekday(year, 9, 0, 1),
        _nth_weekday(year, 10, 0, 2),
        _nth_weekday(year, 11, 3, 4),
    })
    return holidays


def us_federal_holidays(year):
    candidates = set()
    for calendar_year in (year - 1, year, year + 1):
        candidates.update(_federal_holidays_for_calendar_year(calendar_year))
    return {day for day in candidates if day.year == year}


def _monday_friday_window(day):
    monday = day - timedelta(days=day.weekday())
    return [monday + timedelta(days=offset) for offset in range(5)]


def build_forecast_window_audit(revision_records, futures_observations):
    price_map = {item["date"]: float(item["value"]) for item in futures_observations}
    if len(price_map) != len(futures_observations):
        raise ValueError("constant-maturity futures target contains duplicate dates")
    if not price_map:
        raise ValueError("constant-maturity futures target is empty")
    first_price_date = min(price_map)
    last_price_date = max(price_map)
    records_by_date = defaultdict(list)
    for record in revision_records:
        records_by_date[record["date"]].append(record)

    pre_cutoff = 0
    duplicate_weeks = 0
    missing_region_rows = 0
    holiday_exclusions = 0
    special_schedule_exclusions = 0
    co_released_week_rows = 0
    missing_target_windows = 0
    outside_target_history = 0
    eligible = []
    sample_regime_counts = Counter()
    candidate_rows = 0
    start = date.fromisoformat(FIRST_REGULAR_FIVE_REGION_WEEK_ENDING)
    special_dates = set(SPECIAL_EIA_SCHEDULE_DATES)

    for day_text in sorted(records_by_date):
        week_ending = date.fromisoformat(day_text)
        if week_ending < start:
            pre_cutoff += 1
            continue
        rows = records_by_date[day_text]
        if len(rows) != 1:
            duplicate_weeks += 1
            continue
        record = rows[0]
        if any(record.get("values", {}).get(field) is None for field in REGIONAL_FEATURE_FIELDS):
            missing_region_rows += 1
            continue
        candidate_rows += 1
        if week_ending in CO_RELEASED_WEEK_ENDINGS:
            co_released_week_rows += 1
            continue
        if week_ending.weekday() != 4:
            missing_target_windows += 1
            continue

        release_date = week_ending + timedelta(days=6)
        if release_date + timedelta(days=6) > date.fromisoformat(last_price_date):
            outside_target_history += 1
            continue
        if release_date.weekday() != 3:
            missing_target_windows += 1
            continue
        current_release_week = _monday_friday_window(release_date)
        next_release_date = release_date + timedelta(days=7)
        next_release_week = _monday_friday_window(next_release_date)
        holiday_dates = set()
        for year in {release_date.year, next_release_date.year}:
            holiday_dates.update(us_federal_holidays(year))
        schedule_window = current_release_week + next_release_week
        special_hits = [day for day in schedule_window if day in special_dates]
        if any(day in holiday_dates for day in schedule_window) or special_hits:
            holiday_exclusions += 1
            if special_hits:
                special_schedule_exclusions += 1
            continue

        target_dates = []
        cursor = release_date
        while len(target_dates) < 5:
            if cursor.weekday() < 5:
                target_dates.append(cursor)
            cursor += timedelta(days=1)
        target_nymex_holidays = set()
        for year in {day.year for day in target_dates}:
            target_nymex_holidays.update(nymex_settlement_holidays(year))
        if any(day in target_nymex_holidays for day in target_dates):
            holiday_exclusions += 1
            continue
        price_dates = [release_date - timedelta(days=1)] + target_dates
        if any(day.isoformat() not in price_map for day in price_dates):
            missing_target_windows += 1
            continue

        prices = [price_map[day.isoformat()] for day in price_dates]
        returns = [math.log(prices[index + 1] / prices[index]) for index in range(5)]
        realized_variance = sum(value * value for value in returns)
        sample_regime = classify_sample_regime(week_ending)
        sample_regime_counts[sample_regime] += 1
        eligible.append({
            "week_ending": day_text,
            "release_date": release_date.isoformat(),
            "sample_regime": sample_regime,
            "target_first_session": target_dates[0].isoformat(),
            "target_last_session": target_dates[-1].isoformat(),
            "realized_variance": realized_variance,
        })

    if not eligible:
        raise ValueError("no complete five-session WNGSR-to-NYMEX target windows were found")
    canonical = "".join(
        f'{row["week_ending"]},{row["release_date"]},{row["realized_variance"]:.16g}\n'
        for row in eligible
    ).encode()
    return {
        "first_regular_five_region_week_ending": FIRST_REGULAR_FIVE_REGION_WEEK_ENDING,
        "revision_rows_before_five_region_start_excluded": pre_cutoff,
        "candidate_complete_region_rows": candidate_rows,
        "duplicate_week_rows_excluded": duplicate_weeks,
        "missing_regional_value_rows_excluded": missing_region_rows,
        "holiday_or_special_schedule_weeks_excluded": holiday_exclusions,
        "special_schedule_weeks_excluded": special_schedule_exclusions,
        "co_released_week_rows_excluded": co_released_week_rows,
        "missing_or_incomplete_futures_target_windows_excluded": missing_target_windows,
        "outside_target_history_rows_excluded": outside_target_history,
        "complete_forecast_window_count": len(eligible),
        "sample_regime_counts": dict(sorted(sample_regime_counts.items())),
        "first_week_ending": eligible[0]["week_ending"],
        "last_week_ending": eligible[-1]["week_ending"],
        "first_release_date": eligible[0]["release_date"],
        "last_release_date": eligible[-1]["release_date"],
        "target_first_session": eligible[0]["target_first_session"],
        "target_last_session": eligible[-1]["target_last_session"],
        "target_horizon_trading_sessions": 5,
        "target_definition": (
            "Sum of five squared daily log returns in the 45-calendar-day-to-delivery-start NYMEX series, "
            "from the prior Wednesday 2:30 p.m. close through the next Wednesday 2:30 p.m. close. "
            "The Thursday 2:30 p.m. close is after the regular 10:30 a.m. WNGSR release; the target "
            "ends before the next standard Thursday release."
        ),
        "target_price_first_date": first_price_date,
        "target_price_last_date": last_price_date,
        "forecast_window_sha256": hashlib.sha256(canonical).hexdigest(),
        "holiday_policy": (
            "Conservatively exclude a forecast if a U.S. federal holiday, the known 2018-12-05 "
            "national day of mourning, or the 2023-11-09/2023-11-16 WNGSR systems-upgrade schedule "
            "exception occurs in its release week or the following report-release week; also exclude "
            "the two co-released 2023 week-ending rows and any NYMEX settlement-holiday target session. "
            "Require all five target sessions and the prior Wednesday close."
        ),
        "sample_rows": eligible[:3] + eligible[-3:] if len(eligible) > 6 else eligible,
    }

def summarize_xls(raw: bytes, label: str):
    if xlrd is None:
        raise RuntimeError("xlrd==2.0.2 is required for legacy XLS inspection")
    if not raw or raw[:8].startswith(b"<!DOCTYP") or raw[:8].startswith(b"<html"):
        raise ValueError(f"{label} download is not an XLS workbook")
    book = xlrd.open_workbook(file_contents=raw, on_demand=True)
    sheet_summaries = []
    all_dates = []
    keyword_counts = Counter()
    for sheet in book.sheets():
        headers = []
        rows_to_scan = min(sheet.nrows, 30000)
        columns_to_scan = min(sheet.ncols, 40)
        nonempty_rows = 0
        for row_index in range(rows_to_scan):
            values = []
            row_nonempty = False
            for col_index in range(columns_to_scan):
                value = sheet.cell_value(row_index, col_index)
                if value in ("", None):
                    values.append("")
                    continue
                row_nonempty = True
                text = str(value).strip()
                values.append(text[:120])
                if isinstance(value, str):
                    lower = value.lower()
                    for term in ("original estimate", "reclassification", "revision", "week ending", "working gas"):
                        if term in lower:
                            keyword_counts[term] += 1
                date_value = None
                if sheet.cell_type(row_index, col_index) == xlrd.XL_CELL_DATE:
                    try:
                        date_value = xlrd.xldate_as_datetime(value, book.datemode).date().isoformat()
                    except Exception:
                        date_value = None
                else:
                    date_value = parse_date_text(text)
                if date_value:
                    all_dates.append(date_value)
            if row_nonempty:
                nonempty_rows += 1
            if row_index < 8:
                headers.append(values)
        sheet_summaries.append({
            "name": sheet.name,
            "rows": sheet.nrows,
            "columns": sheet.ncols,
            "rows_scanned": rows_to_scan,
            "scan_truncated": sheet.nrows > rows_to_scan or sheet.ncols > columns_to_scan,
            "nonempty_rows_scanned": nonempty_rows,
            "top_rows": headers,
        })
    if hasattr(book, "release_resources"):
        book.release_resources()
    unique_dates = sorted(set(all_dates))
    return {
        "label": label,
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "sheet_count": len(sheet_summaries),
        "sheets": sheet_summaries,
        "date_cell_count": len(all_dates),
        "unique_date_count": len(unique_dates),
        "first_detected_date": unique_dates[0] if unique_dates else None,
        "last_detected_date": unique_dates[-1] if unique_dates else None,
        "keyword_counts": dict(sorted(keyword_counts.items())),
    }




REGION_FIELDS = ("east", "midwest", "mountain", "pacific", "south_central", "salt", "nonsalt", "total_lower48")


def normalize_header(value):
    clean = re.sub(r"[^a-z0-9]+", "", str(value).strip().lower())
    if clean in {"weekending", "weekendingdate"}:
        return "date"
    if clean in {"east", "eastregion"}:
        return "east"
    if clean in {"midwest", "midwestregion"}:
        return "midwest"
    if clean in {"mountain", "mountainregion"}:
        return "mountain"
    if clean in {"pacific", "pacificregion"}:
        return "pacific"
    if clean in {"southcentral", "southcentralregion"}:
        return "south_central"
    if clean == "salt":
        return "salt"
    if clean in {"nonsalt", "nonsaltregion"}:
        return "nonsalt"
    if clean in {"totallower48", "lower48total"}:
        return "total_lower48"
    if clean == "source":
        return "source"
    if clean == "explanation":
        return "explanation"
    return clean


def _numeric_cell(value):
    if isinstance(value, (int, float)):
        number = float(value)
        return number if math.isfinite(number) else None
    if isinstance(value, str):
        try:
            number = float(value.strip().replace(",", ""))
            return number if math.isfinite(number) else None
        except ValueError:
            return None
    return None


def extract_weekly_records(raw: bytes, label: str, sheet_index: int = 0):
    if xlrd is None:
        raise RuntimeError("xlrd==2.0.2 is required for weekly vintage extraction")
    book = xlrd.open_workbook(file_contents=raw, on_demand=True)
    sheets = book.sheets()
    if sheet_index >= len(sheets):
        raise ValueError(f"{label} is missing sheet index {sheet_index}")
    sheet = sheets[sheet_index]
    header_row = None
    headers = []
    normalized = []
    for row_index in range(min(sheet.nrows, 40)):
        candidate = [str(sheet.cell_value(row_index, col)).strip() for col in range(sheet.ncols)]
        lowered = [value.lower() for value in candidate]
        if candidate and "week ending" in lowered[0] and any("east" in value for value in lowered):
            header_row = row_index
            headers = candidate
            normalized = [normalize_header(value) for value in headers]
            break
    if header_row is None or "date" not in normalized:
        raise ValueError(f"{label} has no identifiable weekly date/region header")
    date_col = normalized.index("date")
    source_col = normalized.index("source") if "source" in normalized else None
    explanation_col = normalized.index("explanation") if "explanation" in normalized else None
    field_cols = {field: normalized.index(field) for field in REGION_FIELDS if field in normalized}
    records = []
    for row_index in range(header_row + 1, sheet.nrows):
        raw_date = sheet.cell_value(row_index, date_col)
        if raw_date in ("", None):
            continue
        if sheet.cell_type(row_index, date_col) == xlrd.XL_CELL_DATE:
            try:
                date_text = xlrd.xldate_as_datetime(raw_date, book.datemode).date().isoformat()
            except Exception:
                continue
        else:
            date_text = parse_date_text(str(raw_date))
        if not date_text:
            continue
        source = str(sheet.cell_value(row_index, source_col)).strip() if source_col is not None else ""
        explanation = str(sheet.cell_value(row_index, explanation_col)).strip() if explanation_col is not None else ""
        values = {
            field: _numeric_cell(sheet.cell_value(row_index, col))
            for field, col in field_cols.items()
        }
        records.append({
            "date": date_text,
            "row_index": row_index,
            "source": source,
            "explanation": explanation,
            "values": values,
        })
    if hasattr(book, "release_resources"):
        book.release_resources()
    if not records:
        raise ValueError(f"{label} weekly table contains no dated records")
    return records


def _weekly_record_summary(records):
    grouped = defaultdict(list)
    for record in records:
        grouped[record["date"]].append(record)
    dates = sorted(grouped)
    gaps = []
    missing_weeks = 0
    irregular_intervals = 0
    for previous, current in zip(dates, dates[1:]):
        delta = (date.fromisoformat(current) - date.fromisoformat(previous)).days
        if delta != 7:
            gaps.append({"previous": previous, "current": current, "days": delta})
            if delta > 7 and delta % 7 == 0:
                missing_weeks += delta // 7 - 1
            else:
                irregular_intervals += 1
    duplicate_dates = {
        day: [
            {
                "row_index": item["row_index"],
                "source": item["source"],
                "explanation": item["explanation"][:300],
                "values": item["values"],
            }
            for item in items
        ]
        for day, items in grouped.items() if len(items) > 1
    }
    source_counts = Counter(record["source"] for record in records if record["source"])
    return {
        "row_count": len(records),
        "unique_date_count": len(dates),
        "duplicate_date_count": len(duplicate_dates),
        "duplicate_dates": duplicate_dates,
        "first_date": dates[0],
        "last_date": dates[-1],
        "dates_contiguous_weekly": bool(dates) and not gaps,
        "missing_week_count_between_observed_dates": missing_weeks,
        "irregular_interval_count": irregular_intervals,
        "gap_samples": gaps[:20],
        "rows_with_explanation": sum(bool(record["explanation"]) for record in records),
        "explanation_examples": [
            {"date": record["date"], "text": record["explanation"][:500]}
            for record in records if record["explanation"]
        ][:12],
        "source_counts": dict(sorted(source_counts.items())),
        "records": records,
    }


def audit_weekly_vintages(history_records, revision_records):
    history = _weekly_record_summary(history_records)
    revision = _weekly_record_summary(revision_records)
    history_by_date = defaultdict(list)
    revision_by_date = defaultdict(list)
    for record in history_records:
        history_by_date[record["date"]].append(record)
    for record in revision_records:
        revision_by_date[record["date"]].append(record)
    history_dates = set(history_by_date)
    revision_dates = set(revision_by_date)
    overlap_dates = history_dates & revision_dates
    comparisons = 0
    equal_values = 0
    changed_values = 0
    field_counts = Counter()
    changed_examples = []
    ambiguous_history_dates = []
    for day in sorted(overlap_dates):
        current_rows = history_by_date[day]
        if len(current_rows) != 1:
            ambiguous_history_dates.append(day)
            continue
        current = current_rows[0]
        for original in revision_by_date[day]:
            for field in REGION_FIELDS:
                original_value = original["values"].get(field)
                current_value = current["values"].get(field)
                if original_value is None or current_value is None:
                    continue
                comparisons += 1
                field_counts[field] += 1
                if abs(original_value - current_value) <= 1e-9:
                    equal_values += 1
                else:
                    changed_values += 1
                    if len(changed_examples) < 20:
                        changed_examples.append({
                            "date": day,
                            "revision_row_index": original["row_index"],
                            "field": field,
                            "original_archive_value": original_value,
                            "current_history_value": current_value,
                            "explanation": original["explanation"][:300],
                        })
    revision_first = date.fromisoformat(revision["first_date"])
    revision_last = date.fromisoformat(revision["last_date"])
    history_within_revision_range = {
        day for day in history_dates
        if revision_first <= date.fromisoformat(day) <= revision_last
    }
    history_after_revision_last = sorted(
        day for day in history_dates if date.fromisoformat(day) > revision_last
    )
    history_before_revision_first = sorted(
        day for day in history_dates if date.fromisoformat(day) < revision_first
    )
    official_five_region_cutoff = "2015-11-06"
    return {
        "history": {key: value for key, value in history.items() if key != "records"},
        "revision_archive": {key: value for key, value in revision.items() if key != "records"},
        "revision_dates_missing_from_current_history": sorted(revision_dates - history_dates)[:50],
        "revision_dates_missing_from_current_history_count": len(revision_dates - history_dates),
        "revision_date_coverage_fraction_within_its_observed_range": (
            len(revision_dates & history_within_revision_range) / len(history_within_revision_range)
            if history_within_revision_range else None
        ),
        "revision_dates_before_official_five_region_cutoff": sum(day < official_five_region_cutoff for day in revision_dates),
        "revision_dates_on_or_after_official_five_region_cutoff": sum(day >= official_five_region_cutoff for day in revision_dates),
        "history_dates_before_revision_archive_start_count": len(history_before_revision_first),
        "history_dates_after_revision_archive_tail_count": len(history_after_revision_last),
        "history_dates_after_revision_archive_tail_first": history_after_revision_last[0] if history_after_revision_last else None,
        "history_dates_after_revision_archive_tail_last": history_after_revision_last[-1] if history_after_revision_last else None,
        "overlap_unique_date_count": len(overlap_dates),
        "ambiguous_current_history_dates": ambiguous_history_dates[:20],
        "value_comparison": {
            "numeric_comparisons": comparisons,
            "equal_values": equal_values,
            "changed_values": changed_values,
            "changed_fraction": changed_values / comparisons if comparisons else None,
            "compared_by_field": dict(sorted(field_counts.items())),
            "changed_examples": changed_examples,
        },
        "interpretation": (
            "The revision workbook has a continuous weekly date panel over its observed range; "
            "this is consistent with, but does not prove, an original-estimate archive. "
            "Duplicate dates, explanation rows and original-versus-current value differences "
            "must be interpreted against EIA's revision policy before any first-release reconstruction."
            if revision["dates_contiguous_weekly"] else
            "The revision workbook is not a continuous weekly panel; gaps and duplicate dates require a sparse-revision interpretation."
        ),
    }



def classify_sample_regime(week_ending):
    day = date.fromisoformat(week_ending) if isinstance(week_ending, str) else week_ending
    if day < date(2018, 7, 13):
        return "2015_sample_first_release"
    if day <= date(2018, 8, 31):
        return "2018_transition_2015_sample_first_release"
    if day < date(2024, 9, 20):
        return "2018_sample_first_release"
    if day <= date(2024, 11, 8):
        return "2024_transition_2018_sample_first_release"
    return "2024_sample_first_release"


def build_first_release_panel(revision_records):
    archive = _weekly_record_summary(revision_records)
    if archive["duplicate_date_count"] or not archive["dates_contiguous_weekly"]:
        raise ValueError("original-estimate archive must be unique and contiguous weekly")
    eligible = []
    invalid_source = []
    missing_values = []
    for record in sorted(revision_records, key=lambda item: item["date"]):
        day = date.fromisoformat(record["date"])
        if day < date.fromisoformat(FIRST_REGULAR_FIVE_REGION_WEEK_ENDING):
            continue
        if day.weekday() != 4:
            raise ValueError(f"first-release archive contains a non-Friday week ending: {record['date']}")
        if record.get("source") != "EIA-912":
            invalid_source.append({"date": record["date"], "source": record.get("source")})
            continue
        values = record.get("values", {})
        if any(
            field not in values
            or values[field] is None
            or not math.isfinite(float(values[field]))
            or float(values[field]) < 0
            for field in REGIONAL_FEATURE_FIELDS
        ):
            missing_values.append(record["date"])
            continue
        eligible.append(record)
    if invalid_source:
        raise ValueError(f"original-estimate archive contains non-EIA-912 rows: {len(invalid_source)}")
    if missing_values:
        raise ValueError(f"original-estimate archive has missing/invalid regional values: {len(missing_values)}")
    if not eligible:
        raise ValueError("no regular five-region first-release rows remain after cutoff")
    eligible_summary = _weekly_record_summary(eligible)
    if eligible_summary["duplicate_date_count"] or not eligible_summary["dates_contiguous_weekly"]:
        raise ValueError("eligible first-release feature panel is not unique and contiguous weekly")
    canonical = "".join(
        record["date"] + "," + ",".join(
            f'{float(record["values"][field]):.12g}' for field in REGIONAL_FEATURE_FIELDS
        ) + "\\n"
        for record in eligible
    ).encode()
    regime_counts = Counter(classify_sample_regime(record["date"]) for record in eligible)
    return {
        "records": eligible,
        "summary": {
            "source": "revision_history_xls",
            "value_semantics": "original EIA-912 estimates before published revisions",
            "archive_row_count": archive["row_count"],
            "archive_unique_date_count": archive["unique_date_count"],
            "archive_duplicate_date_count": archive["duplicate_date_count"],
            "archive_dates_contiguous_weekly": archive["dates_contiguous_weekly"],
            "archive_first_date": archive["first_date"],
            "archive_last_date": archive["last_date"],
            "eligible_rows_before_first_regular_five_region_cutoff": archive["row_count"] - len(eligible),
            "first_regular_five_region_week_ending": eligible[0]["date"],
            "last_first_release_week_ending": eligible[-1]["date"],
            "eligible_first_release_row_count": len(eligible),
            "eligible_duplicate_date_count": eligible_summary["duplicate_date_count"],
            "eligible_dates_contiguous_weekly": eligible_summary["dates_contiguous_weekly"],
            "missing_or_invalid_regional_rows": len(missing_values),
            "non_eia_912_rows": len(invalid_source),
            "sample_regime_counts": dict(sorted(regime_counts.items())),
            "regional_fields": list(REGIONAL_FEATURE_FIELDS),
            "sha256": hashlib.sha256(canonical).hexdigest(),
            "policy": (
                "Use the revision workbook's original estimates, never current-history values, for first-release features. "
                "The archive ends at its last observed date; later current-history rows without an original-estimate "
                "vintage are excluded rather than backfilled."
            ),
        },
    }


def build_spot_forecast_window_audit(
    first_release_records, spot_observations, *, availability_by_date=None,
    tracking_boundary=None, target_vintage="CURRENT_VINTAGE_OUTCOME_ONLY", allow_empty=False,
):
    price_map = {}
    for item in spot_observations:
        day = item["date"]
        if day in price_map:
            raise ValueError(f"Henry Hub spot target contains duplicate date {day}")
        if item.get("value") is None:
            continue
        value = float(item["value"])
        if value <= 0 or not math.isfinite(value):
            raise ValueError(f"invalid Henry Hub spot target value on {day}")
        price_map[day] = value
    if not price_map:
        raise ValueError("Henry Hub spot target is empty")
    price_dates = sorted(date.fromisoformat(day) for day in price_map)
    records_by_date = defaultdict(list)
    for record in first_release_records:
        records_by_date[record["date"]].append(record)

    duplicate_weeks = missing_region_rows = holiday_exclusions = 0
    special_schedule_exclusions = co_released_week_rows = 0
    missing_target_windows = outside_target_history = 0
    missing_target_vintage_windows = pre_tracking_vintage_windows = pre_event_vintage_windows = 0
    eligible = []
    regime_counts = Counter()
    start = date.fromisoformat(FIRST_REGULAR_FIVE_REGION_WEEK_ENDING)
    special_dates = set(SPECIAL_EIA_SCHEDULE_DATES)
    boundary = date.fromisoformat(tracking_boundary) if tracking_boundary else None

    for week_text in sorted(records_by_date):
        week_ending = date.fromisoformat(week_text)
        if week_ending < start:
            continue
        rows = records_by_date[week_text]
        if len(rows) != 1:
            duplicate_weeks += 1
            continue
        record = rows[0]
        if any(record.get("values", {}).get(field) is None for field in REGIONAL_FEATURE_FIELDS):
            missing_region_rows += 1
            continue
        if week_ending in CO_RELEASED_WEEK_ENDINGS:
            co_released_week_rows += 1
            continue
        if week_ending.weekday() != 4:
            missing_target_windows += 1
            continue

        release_date = week_ending + timedelta(days=6)
        next_release_date = release_date + timedelta(days=7)
        if next_release_date > price_dates[-1]:
            outside_target_history += 1
            continue
        current_release_week = _monday_friday_window(release_date)
        next_release_week = _monday_friday_window(next_release_date)
        holiday_dates = set()
        for year in {release_date.year, next_release_date.year}:
            holiday_dates.update(us_federal_holidays(year))
        schedule_window = current_release_week + next_release_week
        special_hits = [day for day in schedule_window if day in special_dates]
        if any(day in holiday_dates for day in schedule_window) or special_hits:
            holiday_exclusions += 1
            if special_hits:
                special_schedule_exclusions += 1
            continue

        if release_date.isoformat() not in price_map:
            missing_target_windows += 1
            continue
        target_dates = [day for day in price_dates if day > release_date][:5]
        if len(target_dates) != 5:
            if next_release_date.isoformat() in price_map:
                missing_target_windows += 1
            else:
                outside_target_history += 1
            continue
        if target_dates[-1] != next_release_date:
            missing_target_windows += 1
            continue
        if any(day.weekday() >= 5 or day in holiday_dates or day in special_dates for day in target_dates):
            holiday_exclusions += 1
            continue

        price_days = [release_date] + target_dates
        availability_dates = None
        if availability_by_date is not None:
            availability_dates = [availability_by_date.get(day.isoformat()) for day in price_days]
            if any(value is None for value in availability_dates):
                missing_target_vintage_windows += 1
                continue
            parsed = [date.fromisoformat(value) for value in availability_dates]
            if boundary is not None and any(value <= boundary for value in parsed):
                pre_tracking_vintage_windows += 1
                continue
            # Same-day date-only vintages cannot be ordered relative to the 10:30 ET event.
            if any(value <= release_date for value in parsed):
                pre_event_vintage_windows += 1
                continue

        prices = [price_map[day.isoformat()] for day in price_days]
        returns = [math.log(prices[i + 1] / prices[i]) for i in range(5)]
        regime = classify_sample_regime(week_ending)
        regime_counts[regime] += 1
        sample = {
            "week_ending": week_text, "release_date": release_date.isoformat(),
            "sample_regime": regime, "target_first_session": target_dates[0].isoformat(),
            "target_last_session": target_dates[-1].isoformat(),
            "realized_variance": sum(value * value for value in returns),
        }
        if availability_dates is not None:
            sample["initial_release_dates"] = availability_dates
        eligible.append(sample)

    if not eligible and not allow_empty:
        raise ValueError("no complete five-session WNGSR-to-Henry-Hub-spot target windows were found")
    canonical = "".join(
        f'{row["week_ending"]},{row["release_date"]},{row["realized_variance"]:.16g}\n'
        for row in eligible
    ).encode()
    regimes = dict(sorted(regime_counts.items()))
    first, last = (eligible[0], eligible[-1]) if eligible else ({}, {})
    if availability_by_date is not None:
        definition = (
            "Five squared daily log returns using ALFRED DHHNGSP Initial Release Only values: "
            "the Thursday WNGSR release-date close is the baseline, followed by the next five weekday "
            "observations. All six realtime_start_date values must be strictly later than the WNGSR "
            "release date; same-day date-only vintages are excluded."
        )
        source = "ALFRED DHHNGSP Observations, Initial Release Only; EIA-sourced daily Henry Hub spot price"
    else:
        definition = (
            "Five squared log changes in the EIA Henry Hub daily spot-price series, using the Thursday "
            "release-date observation as baseline and the next five weekday spot observations. EIA Appendix A "
            "identifies daily closing spot prices from Refinitiv; exact assessment cutoff, date-label "
            "convention and historical revision policy remain unverified."
        )
        source = "EIA daily Henry Hub spot series; Refinitiv source per EIA definitions"
    return {
        "complete_forecast_window_count": len(eligible),
        "sample_regime_counts": regimes,
        "transition_window_count": sum(v for k,v in regimes.items() if "transition" in k),
        "first_week_ending": first.get("week_ending"), "last_week_ending": last.get("week_ending"),
        "first_release_date": first.get("release_date"), "last_release_date": last.get("release_date"),
        "target_first_session": first.get("target_first_session"), "target_last_session": last.get("target_last_session"),
        "target_horizon_trading_sessions": 5, "target_return_count": 5,
        "target_definition": definition,
        "target_price_first_date": price_dates[0].isoformat(), "target_price_last_date": price_dates[-1].isoformat(),
        "target_source": source, "target_vintage": target_vintage,
        "target_is_executable": False, "target_assessment_time_verified": False,
        "holiday_or_special_schedule_weeks_excluded": holiday_exclusions,
        "special_schedule_weeks_excluded": special_schedule_exclusions,
        "co_released_week_rows_excluded": co_released_week_rows,
        "missing_or_incomplete_spot_target_windows_excluded": missing_target_windows,
        "outside_target_history_rows_excluded": outside_target_history,
        "duplicate_week_rows_excluded": duplicate_weeks,
        "missing_regional_value_rows_excluded": missing_region_rows,
        "missing_target_vintage_windows_excluded": missing_target_vintage_windows,
        "pre_tracking_backfill_windows_excluded": pre_tracking_vintage_windows,
        "same_day_or_pre_event_vintage_windows_excluded": pre_event_vintage_windows,
        "forecast_window_sha256": hashlib.sha256(canonical).hexdigest(),
        "holiday_policy": (
            "Exclude U.S. federal holidays, the known 2018-12-05 national day of mourning, and "
            "the 2023-11-09/2023-11-16 EIA systems-upgrade exception in the release week or following "
            "release week. Exclude the co-released 2023-11-03 and 2023-11-10 week-ending rows. Require "
            "the release-date baseline and all five subsequent weekday spot observations through the "
            "next standard Thursday."
        ),
        "sample_rows": eligible[:3] + eligible[-3:] if len(eligible) > 6 else eligible,
    }


def html_text(raw: bytes):
    text = raw.decode("utf-8", errors="replace")
    plain = re.sub(r"<[^>]+>", " ", text)
    return unescape(re.sub(r"\s+", " ", plain)).strip()


def parse_dhhngsp_initial_release_rows(payload: bytes, *, allow_empty: bool = False):
    text = payload.decode("utf-8-sig", errors="strict")
    first = next((line for line in text.splitlines() if line.strip()), "")
    reader = csv.DictReader(io.StringIO(text), delimiter="\t" if "\t" in first else ",")
    if not reader.fieldnames:
        raise ValueError("DHHNGSP initial-release file has no header")
    normalized = {}
    for header in reader.fieldnames:
        key = re.sub(r"[^a-z0-9]+", "_", header.strip().lower()).strip("_")
        if key in normalized:
            raise ValueError(f"ambiguous duplicate normalized DHHNGSP column: {key}")
        normalized[key] = header

    def choose(names, label):
        matches = [normalized[name] for name in names if name in normalized]
        if len(matches) != 1:
            raise ValueError(f"initial-release file requires exactly one {label} column; found {matches or 'none'}")
        return matches[0]

    date_key = choose(("period_start_date", "observation_date"), "observation-date")
    value_key = choose(("dhhngsp", "value"), "DHHNGSP value")
    realtime_key = choose(("realtime_start_date",), "realtime_start_date")
    rows = []
    for line, raw in enumerate(reader, start=2):
        obs, realtime = str(raw.get(date_key, "")).strip(), str(raw.get(realtime_key, "")).strip()
        if not obs or not realtime:
            raise ValueError(f"missing observation or realtime date at CSV line {line}")
        try:
            obs_date, realtime_date = date.fromisoformat(obs), date.fromisoformat(realtime)
        except ValueError as exc:
            raise ValueError(f"invalid ISO date at CSV line {line}: {exc}") from exc
        value_text = str(raw.get(value_key, "")).strip().replace(",", "")
        if value_text in {"", ".", "NA", "N/A", "null", "NULL"}:
            value, value_status = None, "missing_blank"
        else:
            try:
                value = Decimal(value_text)
            except InvalidOperation as exc:
                raise ValueError(f"invalid DHHNGSP value at CSV line {line}: {value_text!r}") from exc
            if not value.is_finite():
                raise ValueError(f"non-finite DHHNGSP value at CSV line {line}: {value_text!r}")
            if value == 0:
                # Preserve an ALFRED first-release zero as the published initial value,
                # but never feed it into a logarithmic return.
                value_status = "zero_first_release_unusable_for_log"
            elif value < 0:
                raise ValueError(f"negative DHHNGSP price at CSV line {line}: {value_text!r}")
            else:
                value_status = "valid"
        rows.append({
            "observation_date": obs_date.isoformat(),
            "realtime_start_date": realtime_date.isoformat(),
            "value": value,
            "value_status": value_status,
        })
    if not rows and not allow_empty:
        raise ValueError("DHHNGSP initial-release file contains no observations")
    duplicates = sorted(day for day,count in Counter(r["observation_date"] for r in rows).items() if count > 1)
    if duplicates:
        raise ValueError(f"duplicate DHHNGSP observation dates: {duplicates[:10]}")
    return rows, list(reader.fieldnames)


def reconcile_dhhngsp_initial_release(rows, current_spot_observations):
    boundary = date.fromisoformat(ALFRED_TRACKING_BOUNDARY)
    current = {}
    for item in current_spot_observations:
        day = date.fromisoformat(item["date"]).isoformat()
        if day in current:
            raise ValueError(f"current EIA spot snapshot has duplicate date {day}")
        value = Decimal(str(item["value"]))
        if not value.is_finite() or value <= 0:
            raise ValueError(f"invalid current EIA spot price on {day}")
        current[day] = value
    by_date = {}
    for row in rows:
        if row["observation_date"] in by_date:
            raise ValueError(f"duplicate DHHNGSP observation date {row['observation_date']}")
        by_date[row["observation_date"]] = row

    expected = sorted(day for day in current if date.fromisoformat(day) >= boundary)
    missing = sorted(set(expected) - set(by_date))
    extra = sorted(
        row["observation_date"] for row in rows
        if row["value"] is not None
        and date.fromisoformat(row["observation_date"]) >= boundary
        and row["observation_date"] not in current
    )
    expected_set = set(expected)
    missing_values = sorted(
        row["observation_date"] for row in rows
        if row["value"] is None and row["observation_date"] in expected_set
    )
    blank_missing_dates = sorted(
        row["observation_date"] for row in rows
        if row.get("value_status") in {"missing_blank", "missing_blank_confirmed", "missing_not_returned"}
    )
    zero_sentinel_dates = sorted(
        row["observation_date"] for row in rows
        if row.get("value_status") in {
            "zero_first_release_unusable_for_log",
            "zero_first_release_unusable_for_log_confirmed",
            "invalid_zero_sentinel",
            "invalid_zero_sentinel_confirmed",
        }
    )
    invalid_target_value_dates = sorted(
        row["observation_date"] for row in rows
        if row["observation_date"] in expected_set
        and row["value"] is not None
        and row["value"] <= 0
    )
    recovered_dates = sorted(
        row["observation_date"] for row in rows
        if row.get("value_status") == "recovered_from_new_revised_first_vintage"
    )
    noncurrent_missing_dates = sorted(
        row["observation_date"] for row in rows
        if row["value"] is None and row["observation_date"] not in current
    )
    zero_sentinel_current_snapshot_comparisons = [
        {
            "observation_date": row["observation_date"],
            "realtime_start_date": row["realtime_start_date"],
            "current_snapshot_value": str(current[row["observation_date"]]),
        }
        for row in rows
        if row.get("value_status") in {
            "zero_first_release_unusable_for_log",
            "zero_first_release_unusable_for_log_confirmed",
            "invalid_zero_sentinel",
            "invalid_zero_sentinel_confirmed",
        } and row["observation_date"] in current
    ]
    comparisons = exact = changed = 0
    examples = []
    for day in expected:
        row = by_date.get(day)
        if row is None or row["value"] is None:
            continue
        comparisons += 1
        initial, latest = Decimal(str(row["value"])), current[day]
        if initial == latest:
            exact += 1
        else:
            changed += 1
            if len(examples) < 25:
                examples.append({
                    "observation_date": day,
                    "initial_release_value": str(initial),
                    "current_snapshot_value": str(latest),
                    "initial_minus_current": str(initial-latest),
                })

    ordered = sorted(rows, key=lambda row: row["observation_date"])
    lags = [
        (date.fromisoformat(row["realtime_start_date"])-date.fromisoformat(row["observation_date"])).days
        for row in ordered
    ]
    non_monotone = [
        {
            "previous_observation_date": a["observation_date"],
            "previous_realtime_start_date": a["realtime_start_date"],
            "observation_date": b["observation_date"],
            "realtime_start_date": b["realtime_start_date"],
        }
        for a,b in zip(ordered,ordered[1:])
        if date.fromisoformat(b["realtime_start_date"]) < date.fromisoformat(a["realtime_start_date"])
    ]
    sorted_lags = sorted(lags)
    if sorted_lags:
        p90 = sorted_lags[max(0, math.ceil(.9*len(sorted_lags))-1)]
        median = sorted_lags[len(sorted_lags)//2] if len(sorted_lags)%2 else (
            sorted_lags[len(sorted_lags)//2-1]+sorted_lags[len(sorted_lags)//2]
        )/2
        lag_summary = {
            "minimum_days": sorted_lags[0], "median_days": median, "p90_days": p90,
            "maximum_days": sorted_lags[-1],
            "negative_lag_count": sum(v<0 for v in lags),
            "same_day_count": sum(v==0 for v in lags),
            "positive_lag_count": sum(v>0 for v in lags),
            "lag_day_counts": dict(sorted(Counter(lags).items())),
        }
    else:
        lag_summary = {"minimum_days":None,"median_days":None,"p90_days":None,"maximum_days":None,
                       "negative_lag_count":0,"same_day_count":0,"positive_lag_count":0,"lag_day_counts":{}}
    backfill = [r for r in rows if date.fromisoformat(r["realtime_start_date"]) <= boundary]
    post = [r for r in rows if date.fromisoformat(r["realtime_start_date"]) > boundary]
    obs_dates = sorted(r["observation_date"] for r in rows)
    rt_dates = sorted(r["realtime_start_date"] for r in rows)
    complete = (
        not missing and not missing_values and not invalid_target_value_dates
        and len(by_date)==len(rows) and bool(expected)
    )
    return {
        "tracking_boundary": ALFRED_TRACKING_BOUNDARY,
        "current_snapshot_observation_count_after_boundary": len(expected),
        "initial_release_row_count": len(rows),
        "initial_release_rows_after_boundary": len(post),
        "initial_release_backfill_rows_on_or_before_boundary": len(backfill),
        "observation_date_range": {"first":obs_dates[0] if obs_dates else None,"last":obs_dates[-1] if obs_dates else None},
        "realtime_start_date_range": {"first":rt_dates[0] if rt_dates else None,"last":rt_dates[-1] if rt_dates else None},
        "current_snapshot_dates_compared": comparisons,
        "exact_value_matches": exact,
        "changed_value_count": changed,
        "changed_value_examples": examples,
        "missing_current_snapshot_dates": missing[:50],
        "missing_current_snapshot_date_count": len(missing),
        "extra_initial_release_dates_not_in_current_snapshot": extra[:50],
        "extra_initial_release_date_count": len(extra),
        "missing_value_dates": missing_values[:50],
        "missing_value_count": len(missing_values),
        "blank_missing_value_count": len(blank_missing_dates),
        "blank_missing_value_dates": blank_missing_dates[:50],
        "zero_sentinel_value_count": len(zero_sentinel_dates),
        "zero_sentinel_value_dates": zero_sentinel_dates[:50],
        "recovered_from_new_revised_first_vintage_count": len(recovered_dates),
        "recovered_from_new_revised_first_vintage_dates": recovered_dates[:50],
        "zero_sentinel_current_snapshot_comparison_count": len(zero_sentinel_current_snapshot_comparisons),
        "zero_sentinel_current_snapshot_comparisons": zero_sentinel_current_snapshot_comparisons[:50],
        "invalid_target_value_count": len(invalid_target_value_dates),
        "invalid_target_value_dates": invalid_target_value_dates[:50],
        "noncurrent_missing_value_count": len(noncurrent_missing_dates),
        "noncurrent_missing_value_dates": noncurrent_missing_dates[:50],
        "duplicate_observation_date_count": 0,
        "invalid_row_count": 0,
        "release_lag_distribution_days": lag_summary,
        "non_monotone_realtime_start_sequence_count": len(non_monotone),
        "non_monotone_realtime_start_sequence_examples": non_monotone[:25],
        "complete_current_snapshot_date_coverage": complete,
        "value_policy": "Initial-release values remain the target. Missing Initial Release Only cells are cross-checked only at their exact ALFRED first-vintage date using New and Revised Observations Only; later-vintage or current EIA values never overwrite initial values. Zero first-release values are preserved as published but excluded from logarithmic returns.",
    }


def _alfred_page_summary(response):
    headers = {str(k).lower():str(v) for k,v in response.headers.items()}
    return {
        "http_status": response.status, "content_type": headers.get("content-type"),
        "last_modified": headers.get("last-modified"), "final_url": response.final_url,
        "bytes": len(response.body), "sha256": hashlib.sha256(response.body).hexdigest(),
    }


def _alfred_page_contains_date(payload, iso_date):
    parsed = date.fromisoformat(iso_date)
    body = payload.decode("utf-8", errors="replace").lower()
    return any(s.lower() in body for s in (
        iso_date, f"{parsed.strftime('%b')} {parsed.day}, {parsed.year}",
        f"{parsed.strftime('%B')} {parsed.day}, {parsed.year}",
    ))


def _set_alfred_observation_range(params, start_date, end_date):
    starts, ends = [], []
    for name in list(params):
        key = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
        if key in {"observation_start","observationstart","cosd","start_date"} or key.endswith("obs_start_date"):
            params[name]=start_date; starts.append(name)
        elif key in {"observation_end","observationend","coed","end_date"} or key.endswith("obs_end_date"):
            params[name]=end_date; ends.append(name)
    if not starts or not ends:
        raise ValueError("ALFRED form lacks identifiable observation start/end parameters")
    return starts, ends


def chunk_alfred_vintage_dates(vintages, max_per_request=ALFRED_MAX_VINTAGES_PER_REQUEST):
    dates = list(vintages)
    if not dates:
        raise ValueError("ALFRED returned no eligible vintage dates")
    if len(set(dates)) != len(dates):
        raise ValueError("ALFRED vintage-date list contains duplicates")
    if dates != sorted(dates):
        raise ValueError("ALFRED vintage dates must be sorted before batching")
    for value in dates:
        date.fromisoformat(value)
    if max_per_request < 1 or max_per_request > ALFRED_MAX_VINTAGES_PER_REQUEST:
        raise ValueError(
            f"ALFRED daily vintage batch size must be between 1 and {ALFRED_MAX_VINTAGES_PER_REQUEST}"
        )
    return [dates[index:index + max_per_request] for index in range(0, len(dates), max_per_request)]


def merge_dhhngsp_initial_release_batches(batch_rows):
    by_date = {}
    duplicate_count = 0
    for batch_index, rows in batch_rows:
        for row in rows:
            day = row["observation_date"]
            previous = by_date.get(day)
            if previous is None:
                by_date[day] = row
                continue
            if (
                previous["realtime_start_date"] == row["realtime_start_date"]
                and previous["value"] == row["value"]
                and previous.get("value_status", "valid") == row.get("value_status", "valid")
            ):
                duplicate_count += 1
                continue
            raise ValueError(
                f"conflicting duplicate DHHNGSP initial-release observation across batches "
                f"at {day} (batch {batch_index})"
            )
    merged = sorted(by_date.values(), key=lambda row: row["observation_date"])
    return merged, duplicate_count


def alfred_option_value_for_label(page_bytes, select_name, target_label):
    class OptionParser(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.in_target_select = False
            self.option_value = None
            self.option_text = []
            self.matches = []

        def handle_starttag(self, tag, attrs):
            attributes = dict(attrs)
            if tag.lower() == "select":
                self.in_target_select = attributes.get("name") == select_name
            elif tag.lower() == "option" and self.in_target_select:
                self.option_value = attributes.get("value")
                self.option_text = []

        def handle_data(self, data):
            if self.in_target_select and self.option_value is not None:
                self.option_text.append(data)

        def handle_endtag(self, tag):
            if tag.lower() == "option" and self.in_target_select and self.option_value is not None:
                label = unescape("".join(self.option_text)).strip()
                if label.casefold() == target_label.casefold():
                    self.matches.append(self.option_value)
                self.option_value = None
                self.option_text = []
            elif tag.lower() == "select":
                self.in_target_select = False

    parser = OptionParser()
    parser.feed(page_bytes.decode("utf-8", errors="replace"))
    if len(parser.matches) != 1:
        raise ValueError(
            f"ALFRED form must contain exactly one {target_label!r} option for {select_name}; "
            f"found {parser.matches}"
        )
    return parser.matches[0]


def parse_alfred_new_revised_vintage_values(payload, observation_dates, vintage_dates):
    text = payload.decode("utf-8-sig", errors="strict")
    first = next((line for line in text.splitlines() if line.strip()), "")
    reader = csv.DictReader(io.StringIO(text), delimiter="\t" if "\t" in first else ",")
    raw_headers = reader.fieldnames or []
    normalized_headers = {header.strip(): header for header in raw_headers if header}
    observation_column = next(
        (normalized_headers[name] for name in ("period_start_date", "observation_date") if name in normalized_headers),
        None,
    )
    if observation_column is None:
        raise ValueError("ALFRED new/revised output lacks an observation-date column")
    vintage_header_by_date = {}
    for normalized, raw_header in normalized_headers.items():
        match = re.fullmatch(r"DHHNGSP_(\d{8})", normalized, flags=re.IGNORECASE)
        if match:
            vintage_date = datetime.strptime(match.group(1), "%Y%m%d").date().isoformat()
            vintage_header_by_date[vintage_date] = raw_header
        elif re.fullmatch(r"\d{4}-\d{2}-\d{2}", normalized):
            vintage_header_by_date[normalized] = raw_header
    missing_vintage_columns = [vintage for vintage in vintage_dates if vintage not in vintage_header_by_date]
    if missing_vintage_columns:
        raise ValueError(
            f"ALFRED new/revised output lacks requested vintage columns: {missing_vintage_columns}"
        )
    requested_observations = set(observation_dates)
    values_by_observation = {}
    row_count = 0
    for line, raw in enumerate(reader, start=2):
        row_count += 1
        raw_date = str(raw.get(observation_column, "")).strip()
        if not raw_date:
            continue
        observation_date = date.fromisoformat(raw_date).isoformat()
        if observation_date not in requested_observations:
            continue
        if observation_date in values_by_observation:
            raise ValueError(
                f"duplicate observation date in ALFRED new/revised output at CSV line {line}: {observation_date}"
            )
        values_by_observation[observation_date] = {
            vintage: str(raw.get(vintage_header_by_date[vintage], "")).strip()
            for vintage in vintage_dates
        }
    return raw_headers, values_by_observation, row_count

def crosscheck_missing_initial_release_rows_with_new_revised(
    *, rows, current_spot_observations, form_response, form, base_params,
    output_base, fetcher,
):
    boundary = date.fromisoformat(ALFRED_TRACKING_BOUNDARY)
    current_dates = {
        date.fromisoformat(item["date"]).isoformat()
        for item in current_spot_observations
        if date.fromisoformat(item["date"]) >= boundary
    }
    missing_rows = [
        row for row in rows
        if (row["value"] is None or row["value"] <= 0)
        and row["observation_date"] in current_dates
    ]
    if not missing_rows:
        return {
            "status":"SKIPPED_NO_MISSING_CURRENT_VALUES",
            "selected_vintage_dates":[],
            "recovered_value_count":0,
            "observations":[],
        }

    result = {
        "status":"ERROR",
        "representation":"Observations by Vintage Date, New and Revised Observations Only",
        "observation_count":len(missing_rows),
        "observation_dates":sorted(row["observation_date"] for row in missing_rows),
        "selected_vintage_dates":sorted({row["realtime_start_date"] for row in missing_rows}),
        "recovered_value_count":0,
        "observations":[],
    }
    try:
        vintage_dates = result["selected_vintage_dates"]
        option_value = alfred_option_value_for_label(
            form_response.body,
            "form[file_type]",
            "Observations by Vintage Date, New and Revised Observations Only",
        )
        params = dict(base_params)
        params["form[file_type]"] = option_value
        params["form[selected_vintage_dates][]"] = vintage_dates
        if form["method"] == "GET":
            parts = urlsplit(form["action"])
            query = list(parse_qsl(parts.query, keep_blank_values=True)) + list(params.items())
            request_url = urlunsplit(
                (parts.scheme, parts.netloc, parts.path, urlencode(query, doseq=True), parts.fragment)
            )
            response = fetcher(request_url, 90, None, {
                "Referer":ALFRED_URLS["download_form"],
                "Accept":"application/zip, application/octet-stream, */*",
            })
        elif form["method"] == "POST":
            response = fetcher(form["action"], 90, urlencode(params, doseq=True).encode(), {
                "Referer":ALFRED_URLS["download_form"],
                "Origin":"https://alfred.stlouisfed.org",
                "Accept":"application/zip, application/octet-stream, */*",
                "Content-Type":"application/x-www-form-urlencoded",
            })
        else:
            raise ValueError(f"unsupported ALFRED form method: {form['method']}")

        response_summary = summarize_alfred_download_response(response)
        result["response"] = response_summary
        result["request"] = {
            "method":form["method"],
            "action_path":urlsplit(form["action"]).path,
            "file_type_value":option_value,
            "selected_vintage_date_count":len(vintage_dates),
            "selected_vintage_dates":vintage_dates,
            "parameter_names":sorted(params),
        }
        if response.status != 200 or not response.body:
            raise RuntimeError(f"ALFRED new/revised cross-check HTTP {response.status}")
        if len(response.body) > ALFRED_MAX_DOWNLOAD_BYTES:
            raise ValueError("ALFRED new/revised cross-check ZIP exceeds the download byte bound")
        if not response_summary.get("is_zip"):
            excerpt = response_summary.get("html_diagnostic",{}).get("visible_text_excerpt","")
            raise ValueError(f"ALFRED new/revised cross-check response is not a ZIP: {excerpt[:500]}")

        suffix = output_base.suffix or ".zip"
        archive_path = output_base.with_name(
            f"{output_base.stem}-new-revised-first-vintage-crosscheck{suffix}"
        )
        archive_path.parent.mkdir(parents=True, exist_ok=True)
        archive_path.write_bytes(response.body)
        data_payload, readme_payload, members = parse_alfred_download(response.body)
        headers, values_by_observation, row_count = parse_alfred_new_revised_vintage_values(
            data_payload, result["observation_dates"], vintage_dates
        )
        updates = []
        observations = []
        for row in missing_rows:
            observation_date = row["observation_date"]
            realtime_date = row["realtime_start_date"]
            row_values = values_by_observation.get(observation_date)
            raw_value = None if row_values is None else row_values.get(realtime_date)
            if raw_value is None:
                status, parsed_value = "not_returned", None
            elif raw_value in {"", ".", "NA", "N/A", "null", "NULL"}:
                status, parsed_value = "blank", None
            else:
                try:
                    parsed_value = Decimal(raw_value.replace(",", ""))
                except InvalidOperation as exc:
                    raise ValueError(
                        f"invalid new/revised first-vintage value for {observation_date}: {raw_value!r}"
                    ) from exc
                if not parsed_value.is_finite() or parsed_value < 0:
                    raise ValueError(
                        f"non-finite or negative new/revised first-vintage value for {observation_date}: {raw_value!r}"
                    )
                status = "zero" if parsed_value == 0 else "positive"
            observations.append({
                "observation_date":observation_date,
                "realtime_start_date":realtime_date,
                "initial_release_only_status":row.get("value_status"),
                "new_revised_first_vintage_value":raw_value,
                "crosscheck_status":status,
            })
            updates.append((row, parsed_value, status))

        for row, parsed_value, status in updates:
            if status == "positive":
                row["value"] = parsed_value
                row["value_status"] = "recovered_from_new_revised_first_vintage"
            elif status == "zero":
                row["value"] = parsed_value
                row["value_status"] = "zero_first_release_unusable_for_log_confirmed"
            elif status == "blank":
                row["value"] = None
                row["value_status"] = "missing_blank_confirmed"
            else:
                row["value"] = None
                row["value_status"] = "missing_not_returned"

        result.update({
            "status":"COMPLETED",
            "archive":{
                "artifact_path":str(archive_path),
                "bytes":len(response.body),
                "sha256":hashlib.sha256(response.body).hexdigest(),
                "archive_members":members,
                "data_file_sha256":hashlib.sha256(data_payload).hexdigest(),
                "readme_sha256":hashlib.sha256(readme_payload).hexdigest() if readme_payload else None,
            },
            "csv_headers":headers,
            "csv_row_count":row_count,
            "recovered_value_count":sum(status == "positive" for _,_,status in updates),
            "confirmed_zero_count":sum(status == "zero" for _,_,status in updates),
            "blank_or_not_returned_count":sum(status in {"blank","not_returned"} for _,_,status in updates),
            "observations":observations,
        })
    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
    return result


def run_dhhngsp_alfred_preflight(*, first_release_records, current_spot_observations,
                                  download_output_path, as_of_date, fetcher=fetch_alfred_request):
    result = {
        "execution_status":"ERROR", "target_vintage_status":"NOT_ACCEPTED", "series_id":"DHHNGSP",
        "tracking_boundary":ALFRED_TRACKING_BOUNDARY, "source_urls":ALFRED_URLS, "errors":[],
        "download_batches":[],
        "limitations":[
            "ALFRED realtime_start_date is date-only and does not prove intraday availability relative to the 10:30 a.m. ET WNGSR release.",
            "ALFRED release dates may be original-source, data-provider or first-FRED-availability dates; exact Refinitiv assessment timing remains unverified.",
            "Overall EIA source acceptance remains NOT_ACCEPTED even if this target passes its date-level gate.",
        ],
    }
    stage = "download_form"
    try:
        form_response = fetcher(ALFRED_URLS["download_form"],30,None,{"Referer":ALFRED_URLS["series_page"]})
        result["download_form_page"] = _alfred_page_summary(form_response)
        if form_response.status!=200 or not form_response.body:
            raise RuntimeError(f"ALFRED download form HTTP {form_response.status}")
        form = parse_alfred_download_form(form_response.body,form_response.final_url or ALFRED_URLS["download_form"])
        selected_by_name = {item.get("name"): item for item in form["selected_controls"]}
        for required_name in ("form[units]", "form[file_type]", "form[file_format]"):
            if required_name not in selected_by_name:
                raise ValueError(f"ALFRED form did not select required control {required_name}")
        if "dollars per million btu" not in selected_by_name["form[units]"].get("label", "").lower():
            raise ValueError("ALFRED DHHNGSP download must use level units: Dollars per Million BTU")
        if "observations, initial release only" not in selected_by_name["form[file_type]"].get("label", "").lower():
            raise ValueError("ALFRED DHHNGSP output is not Observations, Initial Release Only")
        if "zipped csv" not in selected_by_name["form[file_format]"].get("label", "").lower():
            raise ValueError("ALFRED DHHNGSP output is not Zipped CSV")

        stage = "series_and_release_metadata"
        series_response = fetcher(ALFRED_URLS["series_page"],30,None,{"Referer":ALFRED_URLS["download_form"]})
        release_response = fetcher(ALFRED_URLS["release_page"],30,None,{"Referer":ALFRED_URLS["series_page"]})
        result["series_page"] = _alfred_page_summary(series_response)
        result["release_page"] = _alfred_page_summary(release_response)
        if series_response.status!=200 or not series_response.body:
            raise RuntimeError(f"DHHNGSP series page HTTP {series_response.status}")
        if release_response.status!=200 or not release_response.body:
            raise RuntimeError(f"ALFRED release page HTTP {release_response.status}")
        st, rt = html_text(series_response.body).lower(), html_text(release_response.body).lower()
        metadata = {
            "series_id_present":"dhhngsp" in series_response.body.decode("utf-8",errors="replace").lower(),
            "daily_frequency_present":"daily" in st,
            "dollars_per_million_btu_units_present":("dollars per million btu" in st or "dollars per million british thermal units" in st or "$/mmbtu" in st),
            "series_first_date_2014_12_10_present":_alfred_page_contains_date(series_response.body,ALFRED_SERIES_FIRST_DATE),
            "release_first_date_2014_12_17_present":_alfred_page_contains_date(release_response.body,ALFRED_TRACKING_BOUNDARY),
            "release_title_present":"natural gas spot and futures prices" in rt,
        }
        result["metadata_checks"] = metadata
        result["series_metadata_date_tokens"] = sorted(set(re.findall(r"\b\d{4}-\d{2}-\d{2}\b",series_response.body.decode("utf-8",errors="replace"))))
        result["release_metadata_date_tokens"] = sorted(set(re.findall(r"\b\d{4}-\d{2}-\d{2}\b",release_response.body.decode("utf-8",errors="replace"))))

        stage = "download_request"
        base_params = dict(form["params"])
        observation_end = max(item["date"] for item in current_spot_observations)
        starts, ends = _set_alfred_observation_range(base_params,ALFRED_OBSERVATION_FIRST_DATE,observation_end)
        submit_names = [name for name in base_params if name.lower().endswith("[download_data]")]
        if len(submit_names) != 1:
            raise ValueError("ALFRED download form must expose exactly one download submit control")
        submit_name = submit_names[0]
        if not str(base_params[submit_name] or "").strip():
            submit_control = next((item for item in form["selected_controls"] if item.get("name") == submit_name), {})
            base_params[submit_name] = submit_control.get("label") or submit_control.get("text") or "Download data"
        vintages = eligible_alfred_vintage_dates(form["available_vintage_dates"],as_of_date)
        batches = chunk_alfred_vintage_dates(vintages)
        vintage_hash = hashlib.sha256("\n".join(vintages).encode()).hexdigest()
        base_params.setdefault("form[entered_vintage_dates]","")
        result["download_request"] = {
            "method":form["method"],"action_path":urlsplit(form["action"]).path,
            "action_query_parameter_names":sorted(k for k,_ in parse_qsl(urlsplit(form["action"]).query,keep_blank_values=True)),
            "parameter_names":sorted(set(base_params) | {"form[selected_vintage_dates][]"}),
            "observation_start_parameter_names":starts,"observation_end_parameter_names":ends,
            "observation_start":ALFRED_OBSERVATION_FIRST_DATE,"observation_end":observation_end,
            "observation_end_source":"last date in the hash-matched current EIA spot snapshot",
            "preflight_date":as_of_date.isoformat(),"available_vintage_date_count":len(form["available_vintage_dates"]),
            "selected_vintage_date_count":len(vintages),"selected_vintage_date_first":vintages[0],
            "selected_vintage_date_last":vintages[-1],"selected_vintage_dates_sha256":vintage_hash,
            "max_vintages_per_request":ALFRED_MAX_VINTAGES_PER_REQUEST,
            "batch_count":len(batches),"batch_sizes":[len(batch) for batch in batches],
            "form_structure":form["form_structure"],"selected_controls":form["selected_controls"],
            "download_submit_control":{"name":submit_name,"value":base_params[submit_name]},
        }

        output_base = Path(download_output_path)
        batch_rows = []
        batch_headers = None
        archive_summaries = []
        total_zip_bytes = 0
        for batch_index, batch_vintages in enumerate(batches, start=1):
            stage = f"download_batch_{batch_index}_request"
            batch_params = dict(base_params)
            batch_params["form[selected_vintage_dates][]"] = batch_vintages
            batch_hash = hashlib.sha256("\n".join(batch_vintages).encode()).hexdigest()
            batch_record = {
                "batch_index":batch_index,
                "selected_vintage_date_count":len(batch_vintages),
                "selected_vintage_date_first":batch_vintages[0],
                "selected_vintage_date_last":batch_vintages[-1],
                "selected_vintage_dates_sha256":batch_hash,
            }
            result["download_batches"].append(batch_record)
            if form["method"] == "GET":
                parts = urlsplit(form["action"])
                query = list(parse_qsl(parts.query,keep_blank_values=True)) + list(batch_params.items())
                request_url = urlunsplit((parts.scheme,parts.netloc,parts.path,urlencode(query,doseq=True),parts.fragment))
                download_response = fetcher(request_url,90,None,{
                    "Referer":ALFRED_URLS["download_form"],
                    "Accept":"application/zip, application/octet-stream, */*",
                })
            elif form["method"] == "POST":
                download_response = fetcher(form["action"],90,urlencode(batch_params,doseq=True).encode(),{
                    "Referer":ALFRED_URLS["download_form"],"Origin":"https://alfred.stlouisfed.org",
                    "Accept":"application/zip, application/octet-stream, */*",
                    "Content-Type":"application/x-www-form-urlencoded",
                })
            else:
                raise ValueError(f"unsupported ALFRED form method: {form['method']}")

            response_summary = summarize_alfred_download_response(download_response)
            batch_record["response"] = response_summary
            if not response_summary.get("is_zip") and download_response.body:
                try:
                    returned_form = parse_alfred_download_form(
                        download_response.body, download_response.final_url or form["action"]
                    )
                    response_summary["returned_form_diagnostic"] = {
                        "method":returned_form["method"],
                        "action_path":urlsplit(returned_form["action"]).path,
                        "parameter_names":sorted(returned_form["params"]),
                        "selected_controls":returned_form["selected_controls"],
                        "available_vintage_date_count":len(returned_form["available_vintage_dates"]),
                        "form_structure":returned_form["form_structure"],
                    }
                except Exception as diagnostic_error:
                    response_summary["returned_form_diagnostic_error"] = (
                        f"{type(diagnostic_error).__name__}: {diagnostic_error}"
                    )
            if download_response.status != 200 or not download_response.body:
                raise RuntimeError(
                    f"ALFRED DHHNGSP batch {batch_index}/{len(batches)} HTTP "
                    f"{download_response.status}; bytes={len(download_response.body)}"
                )
            if len(download_response.body) > ALFRED_MAX_DOWNLOAD_BYTES:
                raise ValueError(
                    f"ALFRED DHHNGSP batch {batch_index}/{len(batches)} ZIP exceeds "
                    f"{ALFRED_MAX_DOWNLOAD_BYTES} byte bound"
                )
            if not response_summary.get("is_zip"):
                excerpt = response_summary.get("html_diagnostic",{}).get("visible_text_excerpt","")
                raise ValueError(
                    f"ALFRED DHHNGSP batch {batch_index}/{len(batches)} response is not a ZIP archive; "
                    f"response excerpt: {excerpt[:500]}"
                )

            if len(batches) == 1:
                batch_path = output_base
            else:
                suffix = output_base.suffix or ".zip"
                batch_path = output_base.with_name(
                    f"{output_base.stem}-batch-{batch_index:03d}{suffix}"
                )
            batch_path.parent.mkdir(parents=True,exist_ok=True)
            batch_path.write_bytes(download_response.body)
            total_zip_bytes += len(download_response.body)

            stage = f"download_batch_{batch_index}_archive_parse"
            data_payload, readme_payload, members = parse_alfred_download(download_response.body)
            rows, headers = parse_dhhngsp_initial_release_rows(data_payload,allow_empty=True)
            if batch_headers is None:
                batch_headers = headers
            elif headers != batch_headers:
                raise ValueError(
                    f"ALFRED DHHNGSP CSV headers differ across batches: batch 1 {batch_headers}; "
                    f"batch {batch_index} {headers}"
                )
            row_dates = [row["observation_date"] for row in rows]
            realtime_dates = [row["realtime_start_date"] for row in rows]
            batch_record["archive"] = {
                "artifact_path":str(batch_path),"bytes":len(download_response.body),
                "sha256":hashlib.sha256(download_response.body).hexdigest(),
                "archive_members":members,
                "data_file_sha256":hashlib.sha256(data_payload).hexdigest(),
                "readme_sha256":hashlib.sha256(readme_payload).hexdigest() if readme_payload else None,
            }
            batch_record["csv"] = {
                "headers":headers,"row_count":len(rows),
                "observation_date_range":{
                    "first":min(row_dates) if row_dates else None,
                    "last":max(row_dates) if row_dates else None,
                },
                "realtime_start_date_range":{
                    "first":min(realtime_dates) if realtime_dates else None,
                    "last":max(realtime_dates) if realtime_dates else None,
                },
                "rows_with_initial_release_date_in_selected_batch":sum(
                    row["realtime_start_date"] in set(batch_vintages) for row in rows
                ),
                "rows_with_initial_release_date_outside_selected_batch":sum(
                    row["realtime_start_date"] not in set(batch_vintages) for row in rows
                ),
            }
            batch_rows.append((batch_index,rows))
            archive_summaries.append(batch_record["archive"])

        rows, cross_batch_duplicates = merge_dhhngsp_initial_release_batches(batch_rows)
        if not rows:
            raise ValueError("ALFRED DHHNGSP initial-release batches produced no observations")
        stage = "new_revised_first_vintage_missing_value_crosscheck"
        new_revised_crosscheck = crosscheck_missing_initial_release_rows_with_new_revised(
            rows=rows,
            current_spot_observations=current_spot_observations,
            form_response=form_response,
            form=form,
            base_params=base_params,
            output_base=output_base,
            fetcher=fetcher,
        )
        reconciliation = reconcile_dhhngsp_initial_release(rows,current_spot_observations)
        availability = {row["observation_date"]:row["realtime_start_date"] for row in rows}
        target_prices = [
            {"date":row["observation_date"],"value":row["value"]}
            for row in rows if row["value"] is not None and row["value"] > 0
        ]
        target = build_spot_forecast_window_audit(
            first_release_records,target_prices,availability_by_date=availability,
            tracking_boundary=ALFRED_TRACKING_BOUNDARY,
            target_vintage="ALFRED_INITIAL_RELEASE_ONLY_DATE_LEVEL",allow_empty=True,
        )
        complete = (
            reconciliation["complete_current_snapshot_date_coverage"]
            and reconciliation["missing_value_count"] == 0
            and target["missing_target_vintage_windows_excluded"] == 0
        )
        provisional = all(metadata.values()) and complete and target["complete_forecast_window_count"] >= 200
        all_row_dates = [row["observation_date"] for row in rows]
        all_realtime_dates = [row["realtime_start_date"] for row in rows]
        result.update({
            "execution_status":"COMPLETED",
            "download":{
                "batch_count":len(archive_summaries),
                "max_vintages_per_request":ALFRED_MAX_VINTAGES_PER_REQUEST,
                "total_zip_bytes":total_zip_bytes,
                "archive_sha256s":[item["sha256"] for item in archive_summaries],
                "artifact_paths":[item["artifact_path"] for item in archive_summaries],
            },
            "csv":{
                "headers":batch_headers,"row_count":len(rows),
                "observation_date_range":{
                    "first":min(all_row_dates),"last":max(all_row_dates),
                },
                "realtime_start_date_range":{
                    "first":min(all_realtime_dates),"last":max(all_realtime_dates),
                },
                "batch_row_counts":[item["csv"]["row_count"] for item in result["download_batches"]],
                "cross_batch_duplicate_observation_row_count":cross_batch_duplicates,
            },
            "reconciliation":reconciliation,"target_window_audit":target,
            "new_revised_first_vintage_crosscheck":new_revised_crosscheck,
            "target_vintage_status":"PROVISIONAL_DATE_LEVEL" if provisional else "NOT_ACCEPTED",
            "acceptance_checks":{
                "series_and_release_metadata_verified":all(metadata.values()),
                "all_available_vintage_dates_requested":sum(len(batch) for batch in batches) == len(vintages),
                "no_batch_exceeded_450_vintage_dates":all(len(batch) <= ALFRED_MAX_VINTAGES_PER_REQUEST for batch in batches),
                "initial_release_panel_covers_current_snapshot_dates":reconciliation["complete_current_snapshot_date_coverage"],
                "no_missing_initial_release_values":(
                    reconciliation["missing_value_count"] == 0
                    and reconciliation["invalid_target_value_count"] == 0
                ),
                "no_invalid_nonpositive_target_values":reconciliation["invalid_target_value_count"] == 0,
                "at_least_200_strict_post_event_five_return_windows":target["complete_forecast_window_count"] >= 200,
                "no_missing_vintage_dates_in_accepted_target_windows":target["missing_target_vintage_windows_excluded"] == 0,
                "no_conflicting_cross_batch_duplicates":True,
                "new_revised_first_vintage_crosscheck_completed":new_revised_crosscheck["status"] in {"COMPLETED","SKIPPED_NO_MISSING_CURRENT_VALUES"},
                "all_missing_current_values_recovered_from_first_vintage":reconciliation["missing_value_count"] == 0,
            },
        })
    except Exception as exc:
        result["execution_status"] = "ERROR"
        result["failed_stage"] = stage
        result["errors"].append(f"{type(exc).__name__}: {exc}")
    return result

def run_preflight(fetcher=fetch_bytes, retrieved_at=None, provenance=None, *,
                  alfred_fetcher=fetch_alfred_request, alfred_download_output_path=None):
    now = retrieved_at or datetime.now(timezone.utc)
    result = {
        "source_screen_id": SOURCE_SCREEN_ID,
        "retrieved_at_utc": now.astimezone(timezone.utc).isoformat(timespec="seconds"),
        "provenance": provenance or {},
        "execution_status": "COMPLETED",
        "source_acceptance": "NOT_ACCEPTED",
        "backtest_status": "NOT_RUN",
        "urls": URLS,
        "http": {},
        "workbooks": {},
        "current_release": {},
        "spot_price_reference": {},
        "documentation_checks": {},
        "acceptance_checks": {},
        "limitations": [
            "The current weekly history workbook may contain revisions; first-release features are built only from the separate original-estimate revision workbook, never from current-history values.",
            "The original-estimate archive is continuous and unique through 2026-04-10 but does not expose every sub-threshold respondent resubmission; later current-history weeks without original-estimate vintages are excluded.",
            "The first regular five-region feature panel begins with week ending 2015-11-13; historical backfill and the 2015-11-06 special replacement week are excluded.",
            "The 2018 and 2024 eight-week sample transitions are explicitly labeled by their first-release sample; frozen transition-exclusion sensitivities are required.",
            "The primary Henry Hub spot target is a current-vintage, Refinitiv-sourced daily closing spot series used only as an outcome. EIA Natural Gas Monthly Appendix A documents the daily-close basis, but the exact Refinitiv assessment cutoff, date-label convention and historical target revision policy remain unverified; it is not an executable futures price.",
            "The NYMEX constant-maturity series is retained only as a shorter diagnostic cross-check; it is synthetic, non-executable and ends after 2024-04-05.",
            "Historical release exceptions are not fully reconstructed. The source screen now documents and excludes the 2023-11-09 WNGSR delay and 2023-11-16 two-week co-release, plus the known 2018-12-05 national day of mourning; other historical weather or preapproved schedule exceptions remain unresolved.",
            "Prior literature already studies aggregate storage levels, seasonal inventory deviations and storage-announcement volatility. Regional shock dispersion is a distinct candidate mechanism, not a proven novelty claim.",
            "This is a metadata/source-feasibility screen only. It does not admit a hypothesis, implement a model, inspect an empirical forecast result or establish a trading edge.",
        ],
    }
    bodies = {}
    for key, url in URLS.items():
        status, body, final_url, headers = fetcher(url)
        if status != 200:
            raise RuntimeError(f"{key} returned HTTP {status}: {final_url}")
        bodies[key] = body
        result["http"][key] = {
            "status": status,
            "bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest(),
            "final_url": final_url,
            "content_type": headers.get("content-type"),
            "last_modified": headers.get("last-modified"),
        }

    result["current_release"] = parse_wngsr_csv(bodies["current_release_csv"])
    for key in ("history_xls", "revision_history_xls", "sampling_variability_xls"):
        result["workbooks"][key] = summarize_xls(bodies[key], key)
    history_records = extract_weekly_records(bodies["history_xls"], "history_xls", sheet_index=0)
    revision_records = extract_weekly_records(bodies["revision_history_xls"], "revision_history_xls", sheet_index=0)
    result["vintage_reconstruction_audit"] = audit_weekly_vintages(history_records, revision_records)
    first_release = build_first_release_panel(revision_records)
    result["first_release_panel"] = first_release["summary"]
    spot_prices = parse_daily_price_html(bodies["spot_prices_html"], label="Henry Hub spot price")
    result["spot_price_reference"] = {key: value for key, value in spot_prices.items() if key != "observations"}
    result["spot_price_reference"]["source"] = "Refinitiv, per EIA definitions"
    result["spot_price_reference"]["price_basis"] = "Daily closing spot prices per EIA Natural Gas Monthly Appendix A, Explanatory Note 9"
    result["spot_price_reference"]["methodology_source_url"] = URLS["spot_price_methodology_pdf"]
    result["spot_price_reference"]["methodology_pdf_sha256"] = result["http"]["spot_price_methodology_pdf"]["sha256"]
    result["spot_price_reference"]["assessment_cutoff_verified"] = False
    result["spot_price_reference"]["historical_revision_policy_verified"] = False
    result["spot_price_reference"]["role"] = "outcome_only; current-vintage; non-executable"
    delay_notice = html_text(bodies["eia_2023_release_delay_html"]).lower().replace("–", "-").replace("—", "-")
    result["release_schedule_audit"] = {
        "standard_schedule": "Thursday 10:30 a.m. Eastern Time except federal holidays or preapproved exceptions",
        "known_special_release_events": EIA_SPECIAL_RELEASE_EVENTS,
        "known_special_schedule_dates": sorted(day.isoformat() for day in SPECIAL_EIA_SCHEDULE_DATES),
        "co_released_week_endings_excluded": sorted(day.isoformat() for day in CO_RELEASED_WEEK_ENDINGS),
        "2023_delay_notice_sha256": result["http"]["eia_2023_release_delay_html"]["sha256"],
        "historical_calendar_fully_reconstructed": False,
    }
    result["spot_target"] = build_spot_forecast_window_audit(first_release["records"], spot_prices["observations"])

    result["alfred_initial_release_target"] = run_dhhngsp_alfred_preflight(
        first_release_records=first_release["records"],
        current_spot_observations=spot_prices["observations"],
        download_output_path=alfred_download_output_path or "alfred-dhhngsp-initial-release.zip",
        as_of_date=now.astimezone(timezone.utc).date(),
        fetcher=alfred_fetcher,
    )
    if result["alfred_initial_release_target"]["execution_status"] != "COMPLETED":
        result["execution_status"] = "ERROR"
    contract_pages = {}
    contract_observations = {}
    for contract in (1, 2, 3):
        key = f"futures_contract_{contract}_html"
        parsed = parse_daily_price_html(bodies[key], label=f"NYMEX Contract {contract}")
        contract_observations[contract] = [
            item for item in parsed["observations"]
            if "2015-11-18" <= item["date"] <= FUTURES_HISTORY_LAST_DATE
        ]
        contract_pages[str(contract)] = {field: value for field, value in parsed.items() if field != "observations"}
    constant_maturity = build_constant_maturity_series(contract_observations)
    window_audit = build_forecast_window_audit(revision_records, constant_maturity["observations"])
    result["futures_target"] = {
        "contract_pages": contract_pages,
        "constant_maturity": {field: value for field, value in constant_maturity.items() if field != "observations"},
        "forecast_window_audit": window_audit,
        "price_close_time": "2:30 p.m. Eastern (EIA-published NYMEX official daily close)",
        "contract_roll_rule": "Contract 1 last trades on the third NYMEX business day before delivery-month start; Contract 2/3 are successive delivery months.",
        "target_not_directly_executable": True,
        "sample_price_range": {"start": "2015-11-18", "end": FUTURES_HISTORY_LAST_DATE},
    }

    schedule = html_text(bodies["schedule_html"]).lower()
    revision = html_text(bodies["revision_policy_html"]).lower()
    methodology = html_text(bodies["methodology_html"]).lower()
    sample_change = html_text(bodies["sample_reselection_2024_html"]).lower()
    sample_change_2018 = html_text(bodies["sample_reselection_2018_html"]).lower()
    region_transition_2015 = html_text(bodies["region_transition_2015_html"]).lower()
    spot_series = html_text(bodies["spot_series_html"]).lower()
    futures_definitions = html_text(bodies["futures_definitions_html"]).lower()
    result["documentation_checks"] = {
        "schedule_mentions_thursday_1030_et": "10:30 a.m. eastern" in schedule and "thursdays" in schedule,
        "revision_file_original_estimate_note": "original estimate prior to the revision" in revision,
        "revision_file_begins_november_2015": "beginning in november 2015" in revision,
        "published_revision_threshold_4_bcf": "at least 4 billion cubic feet" in revision,
        "unscheduled_revision_threshold_10_bcf": "at least 10 bcf" in revision,
        "five_regions_and_2015_transition": "five regions" in methodology and "november 19, 2015" in methodology,
        "2018_sample_features": "2018 sample" in methodology and "salt and nonsalt" in methodology,
        "2024_sample_reselection_documented": "2024 sample" in sample_change and "unpublished revisions" in sample_change,
        "2015_first_regular_five_region_release_mapped": "november 19, 2015" in region_transition_2015 and "week ending november 13, 2015" in region_transition_2015 and "november 16, 2015" in region_transition_2015,
        "2018_sample_transition_documented": "september 13, 2018" in sample_change_2018 and "july 13, 2018" in sample_change_2018 and "august 31, 2018" in sample_change_2018,
        "spot_price_series_present": "henry hub" in spot_series and "spot price" in spot_series,
        "spot_price_source_documented": "spot price: refinitiv" in futures_definitions,
        "spot_price_definition_documented": "one-time open market transaction for immediate delivery" in futures_definitions,
        "spot_price_methodology_pdf_retrieved": bodies["spot_price_methodology_pdf"].startswith(b"%PDF") and len(bodies["spot_price_methodology_pdf"]) > 10000,
        "2023_system_upgrade_delay_documented": "november 8-10, 2023" in delay_notice and "november 9" in delay_notice and "november 16" in delay_notice and "two weeks of official statistics" in delay_notice,
        "futures_close_time_documented": "2:30 p.m." in futures_definitions,
        "contract1_expiry_rule_documented": "contract 1" in futures_definitions and "three business days prior" in futures_definitions,
        "successive_contract_months_documented": "contract 2-4" in futures_definitions and "successive delivery months" in futures_definitions,
        "futures_history_end_date_disclosed": "after april 5, 2024" in spot_series,
        "three_daily_futures_contract_pages_parsed": len(contract_pages) == 3 and all(item["observation_count"] >= 100 for item in contract_pages.values()),
    }
    checks = {
        "all_http_requests_succeeded": len(result["http"]) == len(URLS),
        "current_release_timestamp_and_week_end_parsed": bool(result["current_release"].get("release_timestamp_local") and result["current_release"].get("week_ending")),
        "current_release_contains_regional_rows": result["current_release"].get("region_row_count", 0) >= 5,
        "history_workbook_parsed": result["workbooks"]["history_xls"].get("sheet_count", 0) > 0,
        "revision_workbook_parsed": result["workbooks"]["revision_history_xls"].get("sheet_count", 0) > 0,
        "sampling_variability_workbook_parsed": result["workbooks"]["sampling_variability_xls"].get("sheet_count", 0) > 0,
        "spot_price_reference_parsed": result["spot_price_reference"].get("observation_count", 0) >= 100,
        "first_release_panel_reconstructed": result["first_release_panel"].get("eligible_first_release_row_count", 0) >= 500 and result["first_release_panel"].get("eligible_duplicate_date_count") == 0 and result["first_release_panel"].get("eligible_dates_contiguous_weekly") is True,
        "five_session_spot_target_windows_available": result["spot_target"].get("complete_forecast_window_count", 0) >= 200,
        "spot_target_source_documented": result["documentation_checks"]["spot_price_source_documented"],
        "spot_target_definition_documented": result["documentation_checks"]["spot_price_definition_documented"],
        "spot_daily_close_methodology_source_retrieved": result["documentation_checks"]["spot_price_methodology_pdf_retrieved"],
        "2023_system_upgrade_release_exception_documented": result["documentation_checks"]["2023_system_upgrade_delay_documented"],
        "daily_futures_target_constructed": result["futures_target"]["constant_maturity"].get("observation_count", 0) >= 100,
        "five_session_forecast_windows_available": result["futures_target"]["forecast_window_audit"].get("complete_forecast_window_count", 0) >= 200,
        "release_schedule_documented": result["documentation_checks"]["schedule_mentions_thursday_1030_et"],
        "original_revision_history_documented": result["documentation_checks"]["revision_file_original_estimate_note"] and result["documentation_checks"]["revision_file_begins_november_2015"],
        "structural_breaks_documented": result["documentation_checks"]["five_regions_and_2015_transition"] and result["documentation_checks"]["2018_sample_features"] and result["documentation_checks"]["2024_sample_reselection_documented"] and result["documentation_checks"]["2018_sample_transition_documented"],
        "five_region_first_regular_release_date_documented": result["documentation_checks"]["2015_first_regular_five_region_release_mapped"],
        "futures_target_timing_documented": result["documentation_checks"]["futures_close_time_documented"] and result["documentation_checks"]["futures_history_end_date_disclosed"] and result["documentation_checks"]["contract1_expiry_rule_documented"] and result["documentation_checks"]["successive_contract_months_documented"],
        "futures_target_cutoff_matches_documentation": result["futures_target"]["constant_maturity"].get("last_date") == FUTURES_HISTORY_LAST_DATE,
        "vintage_reconstruction_audit_completed": result["vintage_reconstruction_audit"]["revision_archive"]["row_count"] > 0 and result["vintage_reconstruction_audit"]["history"]["row_count"] > 0,
        "alfred_dhhngsp_initial_release_preflight_completed": result["alfred_initial_release_target"]["execution_status"] == "COMPLETED",
        "alfred_dhhngsp_target_vintage_provisional": result["alfred_initial_release_target"].get("target_vintage_status") == "PROVISIONAL_DATE_LEVEL",
    }
    result["acceptance_checks"] = checks
    result["source_acceptance"] = "NOT_ACCEPTED"
    result["source_acceptance_reasons"] = [
        "The revision workbook is a continuous, unique weekly archive of original estimates before published revisions from 2015-06-19 through 2026-04-10. The first-release panel now uses those original values, not current-history values. The 32 later current-history weeks have no corresponding original-estimate archive and are excluded; unpublished sub-threshold respondent resubmissions are not exposed.",
        "The 2018 transition weeks ending 2018-07-13 through 2018-08-31 were first published on the old 2015 sample and later revised to blended estimates. The 2024 transition weeks ending 2024-09-20 through 2024-11-08 were first published on the old 2018 sample and later revised to blended estimates. Both are explicitly labeled; a frozen transition-exclusion sensitivity is required.",
        "The primary target candidate is the EIA daily Henry Hub spot series, sourced from Refinitiv. EIA Natural Gas Monthly Appendix A identifies it as an average of daily closing spot prices, but the exact Refinitiv assessment cutoff, date-label convention and historical target revision policy remain unpinned; the series remains a current-vintage, outcome-only, non-executable target.",
        "Historical WNGSR release dates are still approximated from the regular Thursday schedule. The October 19, 2023 EIA notice documents a delay from November 9 to November 16 and two weeks of statistics published together; the inferred week-ending November 3 and November 10 rows are excluded, along with adjacent windows. The federal-holiday and known-special-date filter remains conservative and does not reconstruct every historical weather or preapproved exception.",
        "The official NYMEX comparison target is a synthetic 45-calendar-day constant-maturity interpolation, is not directly executable, and ends 2024-04-05. It produces only a shorter historical cross-check and is not the primary target.",
        "The economic novelty screen remains preliminary and must establish incremental information beyond national storage surprise, seasonality and recent Henry Hub spot volatility.",
        "The DHHNGSP ALFRED target is a separate date-level gate. A provisional target-vintage result would not resolve the Refinitiv intraday cutoff, full WNGSR release calendar, transition sensitivity or incremental novelty; overall source acceptance remains NOT_ACCEPTED.",
    ]
    return result


def execution_exit_code(result):
    return 0 if result.get("execution_status") == "COMPLETED" else 1


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--source-comment-id", required=True)
    parser.add_argument("--source-control-pr", required=True)
    parser.add_argument("--source-actor", required=True)
    parser.add_argument("--alfred-download-output", required=True)
    args = parser.parse_args(argv)
    provenance = {
        "source_sha": args.source_sha,
        "source_comment_id": args.source_comment_id,
        "source_control_pr": args.source_control_pr,
        "source_actor": args.source_actor,
    }
    try:
        if not re.fullmatch(r"[0-9a-f]{40}", args.source_sha):
            raise ValueError("source SHA must be a full lowercase 40-character commit")
        if not args.source_comment_id.isdigit() or args.source_control_pr != "15" or args.source_actor != "takenthatusernameis-collab":
            raise ValueError("dispatch provenance does not match the authorized control PR contract")
        result = run_preflight(provenance=provenance, alfred_download_output_path=args.alfred_download_output)
    except Exception as exc:
        result = {
            "source_screen_id": SOURCE_SCREEN_ID,
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "provenance": provenance,
            "execution_status": "ERROR",
            "source_acceptance": "NOT_ACCEPTED",
            "backtest_status": "NOT_RUN",
            "error": f"{type(exc).__name__}: {exc}",
        }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "execution_status": result.get("execution_status"),
        "source_acceptance": result.get("source_acceptance"),
        "current_release": result.get("current_release"),
        "spot_price_reference": result.get("spot_price_reference"),
        "first_release_panel": result.get("first_release_panel"),
        "spot_target": result.get("spot_target"),
        "alfred_initial_release_target": result.get("alfred_initial_release_target"),
        "futures_target": {key: value for key, value in result.get("futures_target", {}).items() if key != "contract_pages"},
        "acceptance_checks": result.get("acceptance_checks"),
        "error": result.get("error"),
    }, indent=2, sort_keys=True))
    return execution_exit_code(result)


if __name__ == "__main__":
    raise SystemExit(main())
