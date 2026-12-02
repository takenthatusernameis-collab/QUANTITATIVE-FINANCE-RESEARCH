"""Deterministic tests for the OFR/ECB USD FX target source preflight."""
import csv
import io
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from research.ofr_ecb_fx_source_preflight import (
    align_forecast_windows,
    build_daily_fx_rv,
    build_ecb_url,
    build_usd_cross_rates,
    execution_exit_code,
    parse_ecb_csv,
    parse_ecb_history_xml,
    evaluate_recent_publication_timing,
    run_preflight,
)


def weekdays(start: date, count: int) -> list[date]:
    result = []
    day = start
    while len(result) < count:
        if day.weekday() < 5:
            result.append(day)
        day += timedelta(days=1)
    return result


def make_ecb_csv(dates: list[date], currencies: list[str]) -> bytes:
    output = io.StringIO()
    fields = ["CURRENCY", "CURRENCY_DENOM", "EXR_TYPE", "EXR_SUFFIX", "TIME_PERIOD", "OBS_VALUE", "OBS_STATUS"]
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for i, day in enumerate(dates):
        writer.writerow({
            "CURRENCY": "USD", "CURRENCY_DENOM": "EUR", "EXR_TYPE": "SP00",
            "EXR_SUFFIX": "A", "TIME_PERIOD": day.isoformat(),
            "OBS_VALUE": 1.10 + i * 0.0001, "OBS_STATUS": "",
        })
        for j, currency in enumerate(currencies):
            writer.writerow({
                "CURRENCY": currency, "CURRENCY_DENOM": "EUR", "EXR_TYPE": "SP00",
                "EXR_SUFFIX": "A", "TIME_PERIOD": day.isoformat(),
                "OBS_VALUE": 1.0 + j * 0.15 + i * (j + 1) * 0.00001,
                "OBS_STATUS": "",
            })
    return output.getvalue().encode("utf-8")


def make_history_xml(dates: list[date], currencies: list[str]) -> bytes:
    import xml.etree.ElementTree as ET
    root = ET.Element("GenericData")
    all_currencies = ["USD", *currencies]
    for day in dates:
        dataset = ET.SubElement(root, "DataSet", {
            "action": "Replace",
            "validFromDate": day.isoformat() + "T16:00:00+02:00",
        })
        for currency in all_currencies:
            series = ET.SubElement(dataset, "Series")
            key = ET.SubElement(series, "SeriesKey")
            for dim, value in (
                ("FREQ", "D"), ("CURRENCY", currency), ("CURRENCY_DENOM", "EUR"),
                ("EXR_TYPE", "SP00"), ("EXR_SUFFIX", "A"),
            ):
                ET.SubElement(key, "Value", {"id": dim, "value": value})
            obs = ET.SubElement(series, "Obs")
            ET.SubElement(obs, "ObsDimension", {"value": day.isoformat()})
            ET.SubElement(obs, "ObsValue", {"value": "1.10" if currency == "USD" else "1.5"})
    return ET.tostring(root, encoding="utf-8")



def make_backfilled_history_xml(dates: list[date], currencies: list[str]) -> bytes:
    import xml.etree.ElementTree as ET
    root = ET.Element("GenericData")
    all_currencies = ["USD", *currencies]
    for index, day in enumerate(dates):
        validity = (
            day.isoformat() + "T16:00:00+02:00"
            if index >= len(dates) - 5
            else "2026-12-01T16:00:00+01:00"
        )
        dataset = ET.SubElement(root, "DataSet", {"action": "Replace", "validFromDate": validity})
        for currency in all_currencies:
            series = ET.SubElement(dataset, "Series")
            key = ET.SubElement(series, "SeriesKey")
            for dim, value in (
                ("FREQ", "D"), ("CURRENCY", currency), ("CURRENCY_DENOM", "EUR"),
                ("EXR_TYPE", "SP00"), ("EXR_SUFFIX", "A"),
            ):
                ET.SubElement(key, "Value", {"id": dim, "value": value})
            obs = ET.SubElement(series, "Obs")
            ET.SubElement(obs, "ObsDimension", {"value": day.isoformat()})
            ET.SubElement(obs, "ObsValue", {"value": "1.10" if currency == "USD" else "1.5"})
    return ET.tostring(root, encoding="utf-8")


class ECBFXSourcePreflightTests(unittest.TestCase):
    def test_ecb_parser_preserves_missing_values_and_checks_series_semantics(self):
        payload = (
            "CURRENCY,CURRENCY_DENOM,EXR_TYPE,EXR_SUFFIX,TIME_PERIOD,OBS_VALUE,OBS_STATUS\n"
            "USD,EUR,SP00,A,2026-11-27,1.10,\n"
            "JPY,EUR,SP00,A,2026-11-27,180.0,\n"
            "GBP,EUR,SP00,A,2026-11-27,.,M\n"
        )
        values, stats = parse_ecb_csv(payload)
        self.assertIsNone(values[date(2026, 11, 27)]["GBP"])
        self.assertEqual(stats["rows"], 3)
        self.assertEqual(stats["missing_value_rows"], 1)
        self.assertEqual(stats["observation_status_counts"], {"M": 1})

    def test_ecb_parser_rejects_duplicate_currency_date(self):
        payload = (
            "CURRENCY,TIME_PERIOD,OBS_VALUE\n"
            "USD,2026-11-27,1.10\n"
            "USD,2026-11-27,1.11\n"
        )
        with self.assertRaisesRegex(ValueError, "duplicate ECB currency/date"):
            parse_ecb_csv(payload)

    def test_ecb_parser_rejects_non_eur_denominator(self):
        payload = (
            "CURRENCY,CURRENCY_DENOM,TIME_PERIOD,OBS_VALUE\n"
            "USD,GBP,2026-11-27,1.10\n"
        )
        with self.assertRaisesRegex(ValueError, "unexpected ECB series semantics"):
            parse_ecb_csv(payload)

    def test_usd_crosses_use_usd_per_eur_ratio_and_exclude_usd_identity(self):
        rates = {
            date(2026, 11, 27): {"USD": 1.10, "JPY": 165.0, "GBP": 0.88},
        }
        crosses = build_usd_cross_rates(rates)[date(2026, 11, 27)]
        self.assertAlmostEqual(crosses["EUR"], 1.10)
        self.assertAlmostEqual(crosses["JPY"], 1.10 / 165.0)
        self.assertAlmostEqual(crosses["GBP"], 1.10 / 0.88)
        self.assertNotIn("USD", crosses)

    def test_daily_fx_rv_uses_only_common_pairs_without_forward_fill(self):
        d1, d2 = date(2026, 11, 26), date(2026, 11, 27)
        prior = {"EUR": 1.10, **{f"C{i:02d}": 1.0 + i for i in range(1, 21)}}
        current = dict(prior)
        current["EUR"] = 1.11
        current.pop("C20")
        rows = build_daily_fx_rv({d1: prior, d2: current}, min_currencies=20)
        self.assertEqual(rows[0]["currency_count"], 20)
        self.assertIsNotNone(rows[0]["fx_rv"])
        self.assertEqual(rows[0]["start_date"], d1)

    def test_daily_fx_rv_marks_low_currency_coverage_missing(self):
        d1, d2 = date(2026, 11, 26), date(2026, 11, 27)
        prior = {"EUR": 1.10, **{f"C{i:02d}": 1.0 + i for i in range(1, 19)}}
        current = dict(prior)
        current["EUR"] = 1.11
        rows = build_daily_fx_rv({d1: prior, d2: current}, min_currencies=20)
        self.assertEqual(rows[0]["currency_count"], 19)
        self.assertIsNone(rows[0]["fx_rv"])

    def test_alignment_skips_first_post_signal_fixing_interval_and_uses_future_only_target(self):
        calendar = weekdays(date(2026, 10, 1), 60)
        agency = {day: 4.1 + i * 0.001 for i, day in enumerate(calendar)}
        treasury = {day: 4.0 + i * 0.0005 for i, day in enumerate(calendar)}
        sofr = {day: {"tail_dispersion": 0.2} for day in calendar}
        fixing_dates = calendar
        crosses = {
            day: {"EUR": 1.10 + i * 0.0001, **{f"C{j:02d}": 1.0 + j + i * 0.0002 for j in range(1, 21)}}
            for i, day in enumerate(fixing_dates)
        }
        daily = build_daily_fx_rv(crosses, min_currencies=20)
        rows, _ = align_forecast_windows(agency, treasury, sofr, fixing_dates, daily)
        row = next(item for item in rows if item["repo_observation_date"] == calendar[30])
        self.assertEqual(row["feature_available_date"], calendar[32])
        self.assertLessEqual(row["baseline_latest_fixing_date"], row["feature_available_date"])
        self.assertGreater(row["target_first_start_fixing_date"], row["feature_available_date"])
        self.assertEqual(row["target_first_start_fixing_date"], calendar[33])
        self.assertEqual(row["target_first_end_fixing_date"], calendar[34])
        self.assertEqual(row["target_last_end_fixing_date"], calendar[38])
        self.assertGreater(row["wedge_rms_change_5_pp"], 0)

    def test_alignment_excludes_incomplete_target_currency_coverage_without_shifting(self):
        calendar = weekdays(date(2026, 10, 1), 60)
        agency = {day: 4.1 for day in calendar}
        treasury = {day: 4.0 for day in calendar}
        sofr = {day: {"tail_dispersion": 0.2} for day in calendar}
        fixing_dates = calendar
        crosses = {
            day: {"EUR": 1.10 + i * 0.0001, **{f"C{j:02d}": 1.0 + j + i * 0.0002 for j in range(1, 21)}}
            for i, day in enumerate(fixing_dates)
        }
        crosses[calendar[40]] = {"EUR": 1.10, **{f"C{j:02d}": 1.0 + j for j in range(1, 19)}}
        daily = build_daily_fx_rv(crosses, min_currencies=20)
        rows, exclusions = align_forecast_windows(agency, treasury, sofr, fixing_dates, daily)
        excluded = {item["repo_observation_date"]: item["reason"] for item in exclusions}
        self.assertIn("incomplete_future_currency_coverage", set(excluded.values()))
        self.assertTrue(rows)


    def test_include_history_parser_retains_versions_and_validity_intervals(self):
        payload = b"""<GenericData>
          <DataSet action="Replace" validFromDate="2026-11-27T16:00:00+01:00">
            <Series><SeriesKey><Value id="FREQ" value="D"/><Value id="CURRENCY" value="USD"/><Value id="CURRENCY_DENOM" value="EUR"/><Value id="EXR_TYPE" value="SP00"/><Value id="EXR_SUFFIX" value="A"/></SeriesKey>
              <Obs><ObsDimension value="2026-11-27"/><ObsValue value="1.10"/></Obs></Series>
          </DataSet>
          <DataSet action="Replace" validFromDate="2026-11-28T16:00:00+01:00">
            <Series><SeriesKey><Value id="FREQ" value="D"/><Value id="CURRENCY" value="USD"/><Value id="CURRENCY_DENOM" value="EUR"/><Value id="EXR_TYPE" value="SP00"/><Value id="EXR_SUFFIX" value="A"/></SeriesKey>
              <Obs><ObsDimension value="2026-11-27"/><ObsValue value="1.11"/></Obs></Series>
          </DataSet>
        </GenericData>"""
        rows, stats, first_versions = parse_ecb_history_xml(payload)
        self.assertEqual(len(rows), 2)
        self.assertEqual(stats["duplicate_version_groups"], 1)
        self.assertEqual(stats["changed_value_groups"], 1)
        self.assertEqual(stats["valid_from_fraction"], 1.0)
        self.assertEqual(len(first_versions), 1)
        self.assertEqual(first_versions[0]["value"], 1.10)

    def test_recent_first_valid_from_must_align_with_ecb_publication_window(self):
        dates = [date(2026, 11, 24) + timedelta(days=i) for i in range(5)]
        versions = [{
            "currency": "USD",
            "date": day,
            "valid_from": day.isoformat() + "T16:00:00+01:00",
        } for day in dates]
        result = evaluate_recent_publication_timing(versions, dates)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["matching_fraction"], 1.0)

    def test_url_uses_official_daily_all_currency_series_and_date_bounds(self):
        url = build_ecb_url("2018-04-02", "2026-12-02", "2026-11-25T00:00:00Z")
        parsed = urlparse(url)
        query = parse_qs(parsed.query)
        self.assertIn("/EXR/D..EUR.SP00.A", parsed.path)
        self.assertEqual(query["startPeriod"], ["2018-04-02"])
        self.assertEqual(query["endPeriod"], ["2026-12-02"])
        self.assertEqual(query["updatedAfter"], ["2026-11-25T00:00:00Z"])
        history = urlparse(build_ecb_url("2018-04-02", "2026-12-02", include_history=True, output_format="genericdata"))
        history_query = parse_qs(history.query)
        self.assertEqual(history_query["includeHistory"], ["true"])
        self.assertEqual(history_query["format"], ["genericdata"])

    def test_completed_but_unaccepted_is_not_an_execution_error(self):
        self.assertEqual(execution_exit_code({"execution_status": "COMPLETED", "source_acceptance": "NOT_ACCEPTED"}), 0)
        self.assertEqual(execution_exit_code({"execution_status": "ERROR", "source_acceptance": "NOT_ACCEPTED"}), 1)

    def test_full_source_preflight_accepts_provisional_sources_with_explicit_revision_caveat(self):
        dates = weekdays(date(2018, 4, 2), 60)
        currencies = ["AUD", "CAD", "CHF", "CNY", "CZK", "DKK", "GBP", "HKD", "HUF", "IDR", "ILS", "INR", "ISK", "JPY", "KRW", "MXN", "NOK", "NZD", "PLN"]
        body = make_ecb_csv(dates, currencies)
        history_body = make_history_xml(dates, currencies)
        feature = {
            "agency": {day: 4.1 + i * 0.001 for i, day in enumerate(dates)},
            "treasury": {day: 4.0 + i * 0.0005 for i, day in enumerate(dates)},
            "sofr": {day: {"tail_dispersion": 0.2} for day in dates},
            "artifacts": {
                "agency_gse": {"data": {"sha256": "a" * 64, "url": "https://example.test/agency"}},
                "treasury": {"data": {"sha256": "b" * 64, "url": "https://example.test/treasury"}},
                "sofr": {"data": {"sha256": "c" * 64, "url": "https://example.test/sofr"}},
            },
        }

        def fake_fetcher(url):
            query = parse_qs(urlparse(url).query)
            if query.get("format") == ["genericdata"]:
                return {"status": 200, "body": history_body, "url": url, "headers": {"Content-Type": "application/vnd.sdmx.genericdata+xml;version=2.1"}}
            return {"status": 200, "body": body, "url": url, "headers": {"Content-Type": "text/csv"}}

        with patch("research.ofr_ecb_fx_source_preflight.MIN_FIXING_DATES", 20), \
             patch("research.ofr_ecb_fx_source_preflight.MIN_ALIGNED_WINDOWS", 5), \
             patch("research.ofr_ecb_fx_source_preflight.MIN_COMPLETE_FX_RV_FRACTION", 0.90), \
             patch("research.ofr_ecb_fx_source_preflight.MAX_STALE_DAYS", 5):
            with tempfile.TemporaryDirectory() as directory:
                result = run_preflight(
                    "a" * 40, "12345", "67890", "15", "takenthatusernameis-collab",
                    fetcher=fake_fetcher,
                    feature_source_loader=lambda: feature,
                    now=datetime.combine(dates[-1], datetime.min.time(), tzinfo=timezone.utc),
                    artifact_dir=Path(directory),
                )
                self.assertEqual(result["execution_status"], "COMPLETED", result)
                self.assertEqual(result["source_acceptance"], "ACCEPTED")
                self.assertEqual(result["hypothesis_status"], "NOT_ADMITTED")
                self.assertEqual(result["backtest_status"], "NOT_RUN")
                self.assertEqual(result["evidence_tier"], "POINT_IN_TIME")
                self.assertEqual(result["sources"]["ecb"]["revision_history_status"], "AVAILABLE_WITH_VALIDITY_INTERVALS")
                self.assertEqual(result["sources"]["ecb"]["first_release_timing_probe"]["status"], "PASS")
                self.assertTrue((Path(directory) / "ecb_reference_rates.csv").exists())


    def test_backfilled_history_is_only_provisionally_accepted_when_recent_timing_passes(self):
        dates = weekdays(date(2018, 4, 2), 60)
        currencies = ["AUD", "CAD", "CHF", "CNY", "CZK", "DKK", "GBP", "HKD", "HUF", "IDR", "ILS", "INR", "ISK", "JPY", "KRW", "MXN", "NOK", "NZD", "PLN"]
        body = make_ecb_csv(dates, currencies)
        history_body = make_backfilled_history_xml(dates, currencies)
        feature = {
            "agency": {day: 4.1 + i * 0.001 for i, day in enumerate(dates)},
            "treasury": {day: 4.0 + i * 0.0005 for i, day in enumerate(dates)},
            "sofr": {day: {"tail_dispersion": 0.2} for day in dates},
            "artifacts": {},
        }

        def fake_fetcher(url):
            query = parse_qs(urlparse(url).query)
            if query.get("format") == ["genericdata"]:
                return {"status": 200, "body": history_body, "url": url, "headers": {}}
            return {"status": 200, "body": body, "url": url, "headers": {}}

        with patch("research.ofr_ecb_fx_source_preflight.MIN_FIXING_DATES", 20), \
             patch("research.ofr_ecb_fx_source_preflight.MIN_ALIGNED_WINDOWS", 5), \
             patch("research.ofr_ecb_fx_source_preflight.MIN_COMPLETE_FX_RV_FRACTION", 0.90), \
             patch("research.ofr_ecb_fx_source_preflight.MAX_STALE_DAYS", 5):
            result = run_preflight(
                "a" * 40, "12346", "67891", "15", "takenthatusernameis-collab",
                fetcher=fake_fetcher,
                feature_source_loader=lambda: feature,
                now=datetime.combine(dates[-1], datetime.min.time(), tzinfo=timezone.utc),
            )
        self.assertEqual(result["execution_status"], "COMPLETED", result)
        self.assertEqual(result["source_acceptance"], "PROVISIONAL_ACCEPTED")
        self.assertEqual(result["evidence_tier"], "PROVISIONAL")
        self.assertTrue(result["acceptance_checks"]["recent_first_valid_from_aligns_with_publication_window"])
        self.assertFalse(result["acceptance_checks"]["full_history_first_valid_from_aligns_with_publication_window"])

    def test_dispatch_bridge_and_workflow_are_fixed_and_least_privilege(self):
        bridge = Path(".github/workflows/chatgpt-control-pr-dispatch.yml").read_text(encoding="utf-8")
        workflow = Path(".github/workflows/ofr-ecb-usd-fx-source-preflight.yml").read_text(encoding="utf-8")
        command = "/qfr-preflight-ofr-ecb-usd-fx-source"
        self.assertIn(command, bridge)
        self.assertIn('workflow_id="ofr-ecb-usd-fx-source-preflight.yml"', bridge)
        self.assertIn('test "$CHECKED_OUT_SHA" = "$SOURCE_SHA"', workflow)
        self.assertIn("contents: read", workflow)
        self.assertIn("contents: write", workflow)
        self.assertIn("run-name: OFR collateral wedge / ECB USD FX source preflight / ${{ inputs.source_sha }}", workflow)
        self.assertIn("python -m pip install --disable-pip-version-check numpy==2.1.3", workflow)
        self.assertNotIn("push:", workflow)
        self.assertNotIn("schedule:", workflow)


if __name__ == "__main__":
    unittest.main()
