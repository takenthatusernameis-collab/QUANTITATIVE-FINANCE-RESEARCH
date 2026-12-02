import io
import unittest
import zipfile
from datetime import date

from research.cboe_implied_correlation_source_preflight import (
    LIVE_START,
    execution_exit_code,
    parse_cboe_history,
    parse_french_daily,
    run_preflight,
)


def cboe_csv(rows):
    lines = ["DATE,OPEN,HIGH,LOW,CLOSE"]
    lines.extend(",".join(str(value) for value in row) for row in rows)
    return ("\n".join(lines) + "\n").encode()


def french_zip(days):
    names = [f"Industry {index:02d}" for index in range(1, 50)]
    lines = [
        "This is a synthetic parser fixture.",
        "Average Value Weighted Returns -- Daily",
        "," + ",".join(names),
    ]
    for day in days:
        lines.append(day.strftime("%Y%m%d") + "," + ",".join(["1.0"] * 49))
    payload = ("\n".join(lines) + "\n").encode("latin-1")
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("49_Industry_Portfolios_Daily.csv", payload)
    return stream.getvalue()


class CboeImpliedCorrelationSourcePreflightTests(unittest.TestCase):
    def test_cboe_parser_keeps_only_live_values_for_feature_construction(self):
        raw = cboe_csv([
            ("03/17/2022", 20, 21, 19, 20),
            ("03/18/2022", 21, 22, 20, 21),
            ("03/21/2022", 22, 23, 21, 22),
        ])
        summary, values = parse_cboe_history(raw, "COR1M")
        self.assertEqual(summary["valid_rows"], 3)
        self.assertEqual(summary["live_observations"], 2)
        self.assertEqual(summary["first_live_date"], LIVE_START.isoformat())
        self.assertEqual(values[date(2022, 3, 18)], 21.0)
        self.assertNotIn(date(2022, 3, 17), values)

    def test_cboe_duplicate_dates_are_counted_not_silently_overwritten(self):
        raw = cboe_csv([
            ("03/18/2022", 21, 22, 20, 21),
            ("03/18/2022", 21, 22, 20, 21),
        ])
        summary, values = parse_cboe_history(raw, "COR1M")
        self.assertEqual(summary["duplicate_dates"], 1)
        self.assertEqual(len(values), 1)

    def test_cboe_invalid_or_out_of_range_values_are_counted(self):
        raw = cboe_csv([
            ("03/18/2022", 21, 22, 20, 21),
            ("03/21/2022", 101, 102, 100, 101),
        ])
        summary, values = parse_cboe_history(raw, "COR1M")
        self.assertEqual(summary["invalid_rows"], 1)
        self.assertEqual(len(values), 1)

    def test_cboe_schema_failure_is_explicit(self):
        with self.assertRaisesRegex(ValueError, "missing required columns"):
            parse_cboe_history(b"DATE,CLOSE\n03/18/2022,20\n", "COR1M")

    def test_french_parser_extracts_exactly_49_daily_industry_columns(self):
        raw = french_zip([date(2022, 3, 18), date(2022, 3, 21)])
        rows, names = parse_french_daily(raw)
        self.assertEqual(len(names), 49)
        self.assertEqual(len(rows), 2)
        self.assertEqual(len(rows[date(2022, 3, 18)]), 49)
        self.assertTrue(all(value == 1.0 for value in rows[date(2022, 3, 21)]))

    def test_french_parser_preserves_missing_value_sentinels_as_missing(self):
        names = [f"Industry {index:02d}" for index in range(1, 50)]
        lines = ["Average Value Weighted Returns -- Daily", "," + ",".join(names)]
        lines.append("20220318," + ",".join(["-99.99"] + ["1.0"] * 48))
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("49_Industry_Portfolios_Daily.csv", ("\n".join(lines) + "\n").encode("latin-1"))
        rows, _ = parse_french_daily(stream.getvalue())
        self.assertIsNone(rows[date(2022, 3, 18)][0])
        self.assertEqual(sum(value is not None for value in rows[date(2022, 3, 18)]), 48)

    def test_source_preflight_completes_but_does_not_accept_unverified_vintages(self):
        latest = date(2026, 12, 1)
        feature_body = cboe_csv([
            ("03/18/2022", 20, 21, 19, 20),
            ("12/01/2026", 22, 23, 21, 22),
        ])
        target_body = french_zip([date(2022, 3, 18), latest])

        def fake_fetch(url):
            body = target_body if "49_Industry_Portfolios" in url else feature_body
            return {
                "status": 200,
                "body": body,
                "url": url,
                "headers": {"Content-Type": "text/csv"},
            }

        result = run_preflight(
            "a" * 40,
            "123456",
            "15",
            "takenthatusernameis-collab",
            "999",
            fetcher=fake_fetch,
            today=date(2026, 12, 2),
        )
        self.assertEqual(result["execution_status"], "COMPLETED")
        self.assertEqual(result["source_acceptance"], "NOT_ACCEPTED")
        self.assertEqual(result["backtest_status"], "NOT_RUN")
        self.assertEqual(result["hypothesis_status"], "NOT_ADMITTED")
        self.assertEqual(result["coverage"]["french_industry_columns"], 49)
        self.assertIn("historical_revision_policy", result["acceptance_gates"])

    def test_source_preflight_marks_http_errors_as_execution_errors(self):
        def fake_fetch(url):
            return {"status": 503, "body": b"", "url": url, "headers": {}}

        result = run_preflight(
            "a" * 40,
            "123456",
            "15",
            "takenthatusernameis-collab",
            "999",
            fetcher=fake_fetch,
            today=date(2026, 12, 2),
        )
        self.assertEqual(result["execution_status"], "ERROR")
        self.assertEqual(execution_exit_code(result), 1)
        self.assertEqual(result["source_acceptance"], "NOT_ACCEPTED")

    def test_completed_source_nonacceptance_is_not_an_execution_error(self):
        self.assertEqual(execution_exit_code({
            "execution_status": "COMPLETED",
            "source_acceptance": "NOT_ACCEPTED",
        }), 0)

    def test_invalid_dispatch_provenance_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "fixed control surface"):
            run_preflight("a" * 40, "123456", "14", "someone-else", "999")



    def test_prelaunch_invalid_rows_are_separated_from_live_data(self):
        raw = cboe_csv([
            ("01/03/2006", "", "", "", ""),
            ("03/18/2022", 21, 22, 20, 21),
        ])
        summary, values = parse_cboe_history(raw, "COR1M")
        self.assertEqual(summary["invalid_pre_live_rows"], 1)
        self.assertEqual(summary["invalid_live_rows"], 0)
        self.assertEqual(summary["invalid_unclassified_rows"], 0)
        self.assertIn(date(2022, 3, 18), values)

    def test_invalid_live_rows_are_not_hidden_by_prelaunch_history(self):
        raw = cboe_csv([
            ("01/03/2006", 20, 21, 19, 20),
            ("03/18/2022", "", "", "", ""),
        ])
        summary, values = parse_cboe_history(raw, "COR1M")
        self.assertEqual(summary["invalid_live_rows"], 1)
        self.assertEqual(summary["invalid_pre_live_rows"], 0)
        self.assertFalse(values)

    def test_unparseable_date_is_separately_classified(self):
        raw = cboe_csv([
            ("not-a-date", "", "", "", ""),
            ("03/18/2022", 21, 22, 20, 21),
        ])
        summary, _ = parse_cboe_history(raw, "COR1M")
        self.assertEqual(summary["invalid_unclassified_rows"], 1)

    def test_live_duplicate_dates_have_a_separate_gate(self):
        raw = cboe_csv([
            ("03/18/2022", 21, 22, 20, 21),
            ("03/18/2022", 21, 22, 20, 21),
        ])
        summary, _ = parse_cboe_history(raw, "COR1M")
        self.assertEqual(summary["duplicate_live_dates"], 1)

if __name__ == "__main__":
    unittest.main()
