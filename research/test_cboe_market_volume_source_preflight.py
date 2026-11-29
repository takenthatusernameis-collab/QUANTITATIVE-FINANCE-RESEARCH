import unittest

from research.cboe_market_volume_source_preflight import (
    compare_taxonomies,
    execution_exit_code,
    parse_year_csv,
    is_trf_participant,
    run_preflight,
    summarize_feature_preview,
)


HEADER = (
    "Day,Market Participant,Tape A Shares,Tape B Shares,Tape C Shares,Total Shares,"
    "Tape A Notional,Tape B Notional,Tape C Notional,Total Notional,"
    "Tape A Trade Count,Tape B Trade Count,Tape C Trade Count,Total Trade Count"
)


def row(day, participant, scale=1, total_notional=None):
    shares = [10 * scale, 20 * scale, 30 * scale]
    notional = [100 * scale, 200 * scale, 300 * scale]
    trades = [1 * scale, 2 * scale, 3 * scale]
    total = sum(notional) if total_notional is None else total_notional
    values = [day, participant, *shares, sum(shares), *notional, total, *trades, sum(trades)]
    return ",".join(str(value) for value in values)


class CboeMarketVolumeSourcePreflightTests(unittest.TestCase):
    def fixture(self):
        return ("\n".join([
            HEADER,
            row("2020-01-02", "Exchange A", 2),
            row("2020-01-02", "FINRA / Example TRF", 1),
            row("2020-01-03", "Exchange A", 3),
            row("2020-01-03", "FINRA / Example TRF", 1),
        ]) + "\n").encode()

    def test_tape_totals_and_descriptive_features_parse(self):
        stats, features = parse_year_csv(self.fixture(), 2020)
        self.assertTrue(stats["schema_valid"])
        self.assertEqual(stats["valid_rows"], 4)
        self.assertEqual(stats["distinct_dates"], 2)
        self.assertEqual(stats["participant_count"], 2)
        self.assertEqual(stats["trf_participants"], ["FINRA / Example TRF"])
        self.assertEqual(stats["tape_reconciliation_failures"], 0)
        self.assertAlmostEqual(features[0]["trf_notional_share"], 1 / 3)
        self.assertAlmostEqual(features[0]["all_center_notional_hhi"], 5 / 9)
        self.assertAlmostEqual(features[0]["exchange_only_notional_hhi"], 1.0)

    def test_duplicate_day_participant_key_is_counted_and_not_double_counted(self):
        body = self.fixture() + row("2020-01-02", "Exchange A", 2).encode() + b"\n"
        stats, features = parse_year_csv(body, 2020)
        self.assertEqual(stats["duplicate_day_participant_keys"], 1)
        self.assertEqual(stats["valid_rows"], 4)
        self.assertEqual(len(features), 2)

    def test_tape_total_mismatch_is_reported(self):
        body = ("\n".join([HEADER, row("2020-01-02", "Exchange A", 1, total_notional=999)]) + "\n").encode()
        stats, _ = parse_year_csv(body, 2020)
        self.assertEqual(stats["tape_reconciliation_failures"], 1)

    def test_invalid_negative_numeric_row_is_not_accepted(self):
        bad = row("2020-01-02", "Exchange A", 1).replace(",100,", ",-100,", 1)
        stats, _ = parse_year_csv(("\n".join([HEADER, bad]) + "\n").encode(), 2020)
        self.assertEqual(stats["invalid_rows"], 1)
        self.assertEqual(stats["valid_rows"], 0)

    def test_missing_required_column_is_reported_without_parser_crash(self):
        body = ("\n".join([HEADER.replace(",Tape C Trade Count", ""), row("2020-01-02", "Exchange A")]) + "\n").encode()
        stats, features = parse_year_csv(body, 2020)
        self.assertFalse(stats["schema_valid"])
        self.assertIn("Tape C Trade Count", stats["missing_required_columns"])
        self.assertEqual(features, [])

    def test_legacy_and_current_trf_codes_are_classified(self):
        for name in (
            "ADF (D)",
            "NASDAQ (DQ)",
            "NYSE (DN)",
            "FINRA / Nasdaq TRF Chicago (DB)",
        ):
            self.assertTrue(is_trf_participant(name), name)
        self.assertFalse(is_trf_participant("NASDAQ (Q)"))

    def test_legacy_trf_codes_contribute_to_descriptive_trf_share(self):
        body = ("\\n".join([
            HEADER,
            row("2020-01-02", "NASDAQ (Q)", 2),
            row("2020-01-02", "NASDAQ (DQ)", 1),
        ]) + "\\n").encode()
        stats, features = parse_year_csv(body, 2020)
        self.assertEqual(stats["trf_participants"], ["NASDAQ (DQ)"])
        self.assertAlmostEqual(features[0]["trf_notional_share"], 1 / 3)

    def test_taxonomy_changes_are_reported_without_claiming_identity(self):
        transitions = compare_taxonomies([
            {"year": 2020, "participants": ["Exchange A", "Old TRF"]},
            {"year": 2021, "participants": ["Exchange A", "New TRF"]},
        ])
        self.assertEqual(transitions[0]["added_labels"], ["New TRF"])
        self.assertEqual(transitions[0]["removed_labels"], ["Old TRF"])
        self.assertIn("NOT_ESTABLISHED", transitions[0]["identity_mapping"])

    def test_feature_preview_is_descriptive_only(self):
        result = summarize_feature_preview([
            {"trf_notional_share": 0.2, "all_center_notional_hhi": 0.4, "exchange_only_notional_hhi": 0.5},
            {"trf_notional_share": 0.4, "all_center_notional_hhi": 0.6, "exchange_only_notional_hhi": 0.7},
        ])
        self.assertEqual(result["daily_observations"], 2)
        self.assertAlmostEqual(result["trf_notional_share"]["mean"], 0.3)
        self.assertIn("no target", result["interpretation"])

    def test_completed_nonacceptance_is_not_an_execution_error(self):
        self.assertEqual(execution_exit_code({"execution_status": "COMPLETED", "source_acceptance": "NOT_ACCEPTED"}), 0)
        self.assertEqual(execution_exit_code({"execution_status": "ERROR", "source_acceptance": "NOT_ACCEPTED"}), 1)

    def test_bounded_run_keeps_source_unaccepted_without_target_or_vintage(self):
        body = self.fixture().replace(b"2020-", b"2020-")
        def fake_fetch(url):
            return {"status": 200, "body": body, "url": url, "headers": {"Content-Type": "text/csv"}}
        result = run_preflight(
            "a" * 40, "123", "456", "15", "takenthatusernameis-collab",
            years=(2020, 2021), fetcher=fake_fetch,
        )
        self.assertEqual(result["execution_status"], "COMPLETED")
        self.assertEqual(result["source_acceptance"], "NOT_ACCEPTED")
        self.assertEqual(result["backtest_status"], "NOT_RUN")
        self.assertEqual(result["requested_years"], [2020, 2021])

    def test_dispatch_bridge_and_workflow_are_fixed_and_read_only(self):
        from pathlib import Path
        bridge = Path(".github/workflows/chatgpt-control-pr-dispatch.yml").read_text(encoding="utf-8")
        workflow = Path(".github/workflows/cboe-market-volume-source-preflight.yml").read_text(encoding="utf-8")
        self.assertIn("/qfr-preflight-cboe-market-volume-source", bridge)
        self.assertIn('workflow_id="cboe-market-volume-source-preflight.yml"', bridge)
        self.assertIn('test "$SOURCE_SHA" = "$GITHUB_SHA"', workflow)
        self.assertIn("permissions:", workflow)
        self.assertIn("contents: read", workflow)
        self.assertIn("source_acceptance", workflow)


if __name__ == "__main__":
    unittest.main()
