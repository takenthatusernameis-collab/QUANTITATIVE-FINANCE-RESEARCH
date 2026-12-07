import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

import mexc_oos_harness as h


class OOSPlanTests(unittest.TestCase):
    def test_six_frozen_folds_cover_exactly_180_intervals(self):
        folds = h.expected_folds()
        self.assertEqual(len(folds), 6)
        self.assertEqual(folds[0]["start_utc"], "2027-01-28T00:00:00Z")
        self.assertEqual(folds[-1]["end_utc_exclusive"], "2027-07-27T00:00:00Z")
        self.assertEqual(sum(
            (h.parse_utc(x["end_utc_exclusive"]) - h.parse_utc(x["start_utc"])).days
            for x in folds
        ), 180)

    def test_execution_must_follow_signal_availability_and_be_available(self):
        h.validate_execution_pair(
            "2027-01-28T00:05:00Z",
            "2027-01-28T00:06:00Z",
            "2027-01-28T00:06:00Z",
        )

    def test_execution_at_same_time_as_signal_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "strictly later"):
            h.validate_execution_pair(
                "2027-01-28T00:05:00Z",
                "2027-01-28T00:05:00Z",
                "2027-01-28T00:06:00Z",
            )

    def test_execution_cannot_precede_source_availability(self):
        with self.assertRaisesRegex(ValueError, "cannot precede source availability"):
            h.validate_execution_pair(
                "2027-01-28T00:05:00Z",
                "2027-01-28T00:06:00Z",
                "2027-01-28T00:06:01Z",
            )

    def test_execution_delay_over_15_minutes_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "15-minute"):
            h.validate_execution_pair(
                "2027-01-28T00:05:00Z",
                "2027-01-28T00:20:01Z",
                "2027-01-28T00:20:01Z",
            )

    def test_naive_or_non_utc_timestamp_is_rejected(self):
        with self.assertRaises(ValueError):
            h.parse_utc("2027-01-28T00:05:00")
        with self.assertRaises(ValueError):
            h.parse_utc("2027-01-28T02:05:00+02:00")


class OOSDataQualityTests(unittest.TestCase):
    def daily_rows(self, symbols=("A_USDT", "B_USDT")):
        rows = []
        for symbol in symbols:
            for day in h.date_range(h.CAPTURE_START, h.CAPTURE_END):
                start = int(dt.datetime.combine(day, dt.time(), dt.timezone.utc).timestamp())
                rows.append({
                    "symbol": symbol,
                    "time": str(start),
                    "open": "100",
                    "high": "102",
                    "low": "99",
                    "close": "101",
                    "available_at_utc": h.day_text(day + dt.timedelta(days=1)),
                })
        return rows

    def test_complete_daily_coverage_accepts_exact_cohort(self):
        symbols = ["A_USDT", "B_USDT"]
        grouped = h.validate_daily_rows(self.daily_rows(symbols), symbols)
        self.assertEqual(len(grouped), 2)
        self.assertEqual(len(grouped["A_USDT"]), len(h.date_range(h.CAPTURE_START, h.CAPTURE_END)))

    def test_missing_daily_bar_fails_closed(self):
        symbols = ["A_USDT", "B_USDT"]
        rows = self.daily_rows(symbols)
        rows.pop(0)
        with self.assertRaisesRegex(ValueError, "coverage incomplete"):
            h.validate_daily_rows(rows, symbols)

    def test_duplicate_daily_bar_fails_closed(self):
        symbols = ["A_USDT", "B_USDT"]
        rows = self.daily_rows(symbols)
        rows.append(rows[0].copy())
        with self.assertRaisesRegex(ValueError, "duplicate daily candle"):
            h.validate_daily_rows(rows, symbols)

    def test_daily_bar_cannot_be_available_before_close(self):
        symbols = ["A_USDT", "B_USDT"]
        rows = self.daily_rows(symbols)
        rows[0]["available_at_utc"] = "2026-12-08T23:59:59Z"
        with self.assertRaisesRegex(ValueError, "before bar completion"):
            h.validate_daily_rows(rows, symbols)

    def test_daily_ohlc_inconsistency_is_not_repaired(self):
        symbols = ["A_USDT", "B_USDT"]
        rows = self.daily_rows(symbols)
        rows[0]["high"] = "100"
        with self.assertRaisesRegex(ValueError, "OHLC invariant"):
            h.validate_daily_rows(rows, symbols)

    def test_execution_proxy_requires_exact_prior_bar_availability(self):
        symbols = ["A_USDT", "B_USDT"]
        daily = h.validate_daily_rows(self.daily_rows(symbols), symbols)
        days = h.date_range(h.SAMPLE_START, h.SAMPLE_END)
        rows = []
        for symbol in symbols:
            for day in days:
                signal = daily[symbol][day - dt.timedelta(days=1)]["available_at"]
                price_time = signal + dt.timedelta(minutes=1)
                rows.append({
                    "symbol": symbol,
                    "decision_day_utc": h.day_text(day),
                    "signal_available_at_utc": h.utc_text(signal),
                    "price_observation_time_utc": h.utc_text(price_time),
                    "price_time_utc": h.utc_text(price_time),
                    "price": "101",
                    "price_available_at_utc": h.utc_text(price_time),
                })
        grouped = h.validate_execution_rows(rows, symbols, daily)
        self.assertEqual(len(grouped["A_USDT"]), 181)

    def test_execution_proxy_missing_day_fails_closed(self):
        symbols = ["A_USDT", "B_USDT"]
        daily = h.validate_daily_rows(self.daily_rows(symbols), symbols)
        days = h.date_range(h.SAMPLE_START, h.SAMPLE_END)
        rows = []
        for symbol in symbols:
            for day in days:
                signal = daily[symbol][day - dt.timedelta(days=1)]["available_at"]
                price_time = signal + dt.timedelta(minutes=1)
                rows.append({
                    "symbol": symbol,
                    "decision_day_utc": h.day_text(day),
                    "signal_available_at_utc": h.utc_text(signal),
                    "price_observation_time_utc": h.utc_text(price_time),
                    "price_time_utc": h.utc_text(price_time),
                    "price": "101",
                    "price_available_at_utc": h.utc_text(price_time),
                })
        rows.pop(0)
        with self.assertRaisesRegex(ValueError, "execution proxy coverage incomplete"):
            h.validate_execution_rows(rows, symbols, daily)

    def test_execution_proxy_cannot_precede_source_receipt(self):
        symbols = ["A_USDT"]
        daily = h.validate_daily_rows(self.daily_rows(symbols), symbols)
        day = h.SAMPLE_START
        signal = daily["A_USDT"][day - dt.timedelta(days=1)]["available_at"]
        rows = [{
            "symbol": "A_USDT",
            "decision_day_utc": h.day_text(day),
            "signal_available_at_utc": h.utc_text(signal),
            "price_observation_time_utc": h.utc_text(signal + dt.timedelta(minutes=1)),
            "price_time_utc": h.utc_text(signal + dt.timedelta(minutes=1)),
            "price": "101",
            "price_available_at_utc": h.utc_text(signal + dt.timedelta(minutes=2)),
        }]
        with self.assertRaisesRegex(ValueError, "cannot precede source availability"):
            h.validate_execution_rows(rows, symbols, daily)


    def test_stale_price_observation_is_rejected(self):
        symbols = ["A_USDT"]
        daily = h.validate_daily_rows(self.daily_rows(symbols), symbols)
        rows = []
        for day in h.date_range(h.SAMPLE_START, h.SAMPLE_END):
            signal = daily["A_USDT"][day - dt.timedelta(days=1)]["available_at"]
            observation = signal + dt.timedelta(seconds=1)
            receipt = signal + dt.timedelta(seconds=62)
            rows.append({
                "symbol": "A_USDT",
                "decision_day_utc": h.day_text(day),
                "signal_available_at_utc": h.utc_text(signal),
                "price_observation_time_utc": h.utc_text(observation),
                "price_time_utc": h.utc_text(receipt),
                "price": "101",
                "price_available_at_utc": h.utc_text(receipt),
            })
        with self.assertRaisesRegex(ValueError, "stale or future-dated"):
            h.validate_execution_rows(rows, symbols, daily)

    def test_daily_rows_out_of_order_are_rejected(self):
        symbols = ["A_USDT", "B_USDT"]
        rows = self.daily_rows(symbols)
        rows[0], rows[1] = rows[1], rows[0]
        with self.assertRaisesRegex(ValueError, "not increasing"):
            h.validate_daily_rows(rows, symbols)

    def test_funding_events_must_be_unique_and_available_after_settlement(self):
        valid = [{
            "symbol": "A_USDT",
            "settle_time_utc": "2027-01-28T08:00:00Z",
            "funding_rate": "0.0001",
            "available_at_utc": "2027-01-28T08:00:03Z",
        }]
        grouped = h.validate_funding_rows(valid, ["A_USDT"])
        self.assertEqual(len(grouped["A_USDT"]), 1)
        with self.assertRaisesRegex(ValueError, "not proven available after settlement"):
            h.validate_funding_rows([{
                **valid[0], "available_at_utc": valid[0]["settle_time_utc"]
            }], ["A_USDT"])
        with self.assertRaisesRegex(ValueError, "duplicate funding settlement"):
            h.validate_funding_rows(valid * 2, ["A_USDT"])


class OOSCalculationTests(unittest.TestCase):
    def test_signal_uses_only_completed_daily_closes(self):
        bars = {}
        for day in h.date_range(h.CAPTURE_START, h.SAMPLE_START - dt.timedelta(days=1)):
            bars[day] = {"close": 100.0 + (day - h.CAPTURE_START).days, "time": 0}
        target = h.strategy_target(bars, h.SAMPLE_START, "trend_ls")
        self.assertEqual(target, 1.0)
        bars[h.SAMPLE_START - dt.timedelta(days=1)]["close"] = 1.0
        self.assertEqual(h.strategy_target(bars, h.SAMPLE_START, "trend_ls"), -1.0)

    def test_symbol_backtest_uses_fixed_180_intervals_and_terminal_flatten(self):
        bars = {}
        for day in h.date_range(h.CAPTURE_START, h.CAPTURE_END):
            bars[day] = {"close": 100.0 + (day - h.CAPTURE_START).days, "time": 0}
        proxies = {}
        for day in h.date_range(h.SAMPLE_START, h.SAMPLE_END):
            stamp = dt.datetime.combine(day, dt.time(), dt.timezone.utc) + dt.timedelta(minutes=10)
            proxies[day] = {"time": stamp, "price": 100.0 + (day - h.SAMPLE_START).days,
                            "available_at": stamp, "decision_day": day}
        pnl, diag = h.simulate_symbol_oos(bars, proxies, [], "hodl", 5.0)
        self.assertEqual(len(pnl), 180)
        self.assertEqual(diag["position_switches"], 1)
        self.assertGreater(diag["transaction_cost_fraction_initial_sleeve"], 0)

    def test_block_bootstrap_is_reproducible(self):
        values = [0.001 * ((i % 7) - 3) for i in range(180)]
        first = h.moving_block_bootstrap_ci(values)
        second = h.moving_block_bootstrap_ci(values)
        self.assertEqual(first, second)
        self.assertEqual(first["replications"], 2000)

    def test_one_time_evaluation_claim_cannot_be_reused(self):
        with tempfile.TemporaryDirectory() as folder:
            marker = Path(folder) / "attempt.json"
            h.claim_one_time_evaluation(marker, "a" * 64, "b" * 64)
            with self.assertRaises(FileExistsError):
                h.claim_one_time_evaluation(marker, "a" * 64, "b" * 64)


    def test_pre_registration_pins_exact_harness_source_and_tests(self):
        prereg = json.loads(h.PREREG.read_text(encoding="utf-8"))
        h.validate_preregistration(prereg)
        observed = h.verify_frozen_harness(prereg)
        self.assertEqual(observed["frozen_harness_source_git_blob_sha1"],
                         prereg["frozen_harness_source_git_blob_sha1"])
        self.assertEqual(observed["frozen_harness_test_git_blob_sha1"],
                         prereg["frozen_harness_test_git_blob_sha1"])

    def test_current_research_state_is_pending_not_paper(self):
        status = h.current_status()
        self.assertEqual(status["status"], "OOS_PENDING")
        self.assertEqual(status["paper_simulation"], "PROHIBITED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
