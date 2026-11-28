
import io
import unittest
import zipfile
from datetime import date, timedelta

from research.term_spread_industry_dispersion import (
    block_bootstrap_ci,
    build_samples,
    fit_ols,
    parse_french_daily,
    parse_treasury_xml,
    predict,
    run_analysis,
    split_samples,
)

class TermSpreadIndustryDispersionTests(unittest.TestCase):
    def test_parse_french_daily_value_weighted_table_and_missing_codes(self):
        names = [f"Industry{i:02d}" for i in range(1, 50)]
        header = "," + ",".join(names)
        values = ["0.1"] * 49
        values[3] = "-99.99"
        rows = [
            "Average Value Weighted Returns -- Daily",
            header,
            "19900102," + ",".join(values),
            "19900103," + ",".join(["0.2"] * 49),
            "",
            "Average Equal Weighted Returns -- Daily",
            header,
            "19900102," + ",".join(["9.9"] * 49),
        ]
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("49_Industry_Portfolios_daily.csv", "\n".join(rows))
        parsed, columns = parse_french_daily(archive.getvalue())
        self.assertEqual(len(columns), 49)
        self.assertEqual(len(parsed), 2)
        self.assertIsNone(parsed[date(1990, 1, 2)][3])
        self.assertEqual(parsed[date(1990, 1, 3)][0], 0.2)

    def test_parse_treasury_xml_extracts_2y_10y_spread(self):
        raw = b"""<?xml version="1.0"?>
        <feed xmlns="http://www.w3.org/2005/Atom"
              xmlns:m="http://schemas.microsoft.com/ado/2007/08/dataservices/metadata"
              xmlns:d="http://schemas.microsoft.com/ado/2007/08/dataservices">
          <entry><content><m:properties>
            <d:NEW_DATE>2026-01-02T00:00:00</d:NEW_DATE>
            <d:BC_2YEAR>3.25</d:BC_2YEAR>
            <d:BC_10YEAR>4.00</d:BC_10YEAR>
          </m:properties></content></entry>
        </feed>"""
        parsed = parse_treasury_xml(raw)
        self.assertEqual(parsed, {date(2026, 1, 2): 0.75})

    def test_build_samples_uses_only_prior_information(self):
        start = date(2020, 1, 1)
        rows = {}
        spread = {}
        for i in range(100):
            day = start + timedelta(days=i)
            spread[day] = 1.0 + i * 0.001 + (i % 7) * 0.01
            rows[day] = [((i + j) % 13 - 6) * 0.1 for j in range(49)]
        samples_a = build_samples(rows, spread, start)
        target = next(s for s in samples_a if s["index"] == 30)
        changed = dict(rows)
        changed[start + timedelta(days=30)] = [1000.0] * 49
        samples_b = build_samples(changed, spread, start)
        target_b = next(s for s in samples_b if s["index"] == 30)
        self.assertEqual(target["x"], target_b["x"])
        self.assertEqual(target["y"], target_b["y"])

    def test_split_purges_overlapping_forward_targets(self):
        samples = [{"index": i} for i in range(10, 95)]
        splits = split_samples(samples, 100)
        first = int(100 * 0.60)
        second = int(100 * 0.80)
        self.assertLess(max(s["index"] for s in splits["train"]) + 5, first)
        self.assertLess(max(s["index"] for s in splits["validation"]) + 5, second)
        self.assertGreaterEqual(min(s["index"] for s in splits["test"]), second)

    def test_ols_recovers_linear_relationship(self):
        train = []
        for i in range(200):
            x = [float(i), float(i % 11), float((i * 7) % 17), float((i * 3) % 19)]
            y = 2.0 + 1.5 * x[0] - 0.7 * x[1] + 0.25 * x[2] + 2.0 * x[3]
            train.append({"x": x, "y": y})
        model = fit_ols(train, 4)
        prediction = predict(model, train[100], 4)
        self.assertAlmostEqual(prediction, train[100]["y"], places=8)
        self.assertGreater(model["beta"][4], 0)

    def test_stale_or_short_source_is_not_accepted_and_never_backtested(self):
        start = date(2026, 1, 1)
        rows = {}
        spread = {}
        for i in range(100):
            day = start + timedelta(days=i)
            rows[day] = [float((i + j) % 9) for j in range(49)]
            spread[day] = 1.0 + i * 0.001
        result = run_analysis(
            rows,
            spread,
            "a" * 64,
            {"2026": "b" * 64},
            retrieved_at=__import__("datetime").datetime(2026, 11, 28, tzinfo=__import__("datetime").timezone.utc),
        )
        self.assertEqual(result["execution_status"], "COMPLETED")
        self.assertEqual(result["source_acceptance"], "NOT_ACCEPTED")
        self.assertEqual(result["backtest_status"], "NOT_RUN")

    def test_block_bootstrap_is_deterministic(self):
        values = [float(i % 5) for i in range(100)]
        first = block_bootstrap_ci(values, reps=200, block=10, seed=7)
        second = block_bootstrap_ci(values, reps=200, block=10, seed=7)
        self.assertEqual(first, second)
        self.assertLessEqual(first[1], first[0])
        self.assertGreaterEqual(first[2], first[0])

if __name__ == "__main__":
    unittest.main()
