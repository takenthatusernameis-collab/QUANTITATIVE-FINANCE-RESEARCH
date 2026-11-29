import io
import json
import unittest
import zipfile
from datetime import date, datetime, timedelta, timezone

from research.bgcr_repo_dispersion_equity_vol import (
    block_bootstrap_ci,
    build_samples,
    fit_ols,
    parse_bgcr,
    parse_french_daily,
    predict,
    run_analysis,
    split_samples,
)


class BGCRRepoDispersionTests(unittest.TestCase):
    def test_parse_bgcr_percentiles_and_exclude_revision_flagged_rows(self):
        payload = {
            "refRates": [
                {
                    "type": "BGCR", "effectiveDate": "2026-01-02",
                    "percentRate": "3.05", "percentPercentile1": "3.00",
                    "percentPercentile99": "3.10", "volumeInBillions": "500",
                    "revisionIndicator": "",
                },
                {
                    "type": "BGCR", "effectiveDate": "2026-01-05",
                    "percentRate": "3.06", "percentPercentile1": "3.01",
                    "percentPercentile99": "3.11", "volumeInBillions": "510",
                    "revisionIndicator": "r",
                },
            ]
        }
        parsed, stats = parse_bgcr(json.dumps(payload).encode())
        self.assertEqual(list(parsed), [date(2026, 1, 2)])
        self.assertAlmostEqual(parsed[date(2026, 1, 2)]["p99"], 3.10)
        self.assertEqual(stats["revision_flags_excluded"], 1)
        self.assertEqual(stats["valid_rows"], 1)

    def test_parse_bgcr_rejects_duplicate_dates(self):
        row = {
            "type": "BGCR", "effectiveDate": "2026-01-02",
            "percentRate": "3.05", "percentPercentile1": "3.00",
            "percentPercentile99": "3.10", "revisionIndicator": "",
        }
        with self.assertRaisesRegex(ValueError, "duplicate BGCR"):
            parse_bgcr(json.dumps({"refRates": [row, row]}).encode())

    def test_parse_french_daily_market_total_return(self):
        content = "\n".join([
            "Fama/French Factors",
            ",Mkt-RF,SMB,HML,RF",
            "20200102,1.00,0.10,0.20,0.02",
            "20200103,-0.50,0.10,0.20,0.01",
            "",
            "Annual Factors",
            ",Mkt-RF,SMB,HML,RF",
            "2020,10,1,2,1",
        ])
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("F-F_Research_Data_Factors_daily.csv", content)
        parsed, stats = parse_french_daily(archive.getvalue())
        self.assertAlmostEqual(parsed[date(2020, 1, 2)], 0.0102)
        self.assertAlmostEqual(parsed[date(2020, 1, 3)], -0.0049)
        self.assertEqual(stats["rows"], 2)

    def test_build_samples_uses_only_previously_published_bgcr(self):
        start = date(2020, 1, 1)
        market = {start + timedelta(days=i): ((i % 9) - 4) / 1000 for i in range(120)}
        bgcr = {
            start + timedelta(days=i): {
                "rate": 3.0 + i / 10000,
                "p1": 2.9,
                "p99": 3.1 + i / 10000,
                "volume": 500.0,
            }
            for i in range(120)
        }
        samples_a, _ = build_samples(bgcr, market)
        sample = next(row for row in samples_a if row["index"] == 80)
        changed_bgcr = dict(bgcr)
        changed_bgcr[start + timedelta(days=80)] = {
            "rate": 99.0, "p1": 1.0, "p99": 99.0, "volume": 9999.0,
        }
        samples_b, _ = build_samples(changed_bgcr, market)
        sample_b = next(row for row in samples_b if row["index"] == 80)
        self.assertEqual(sample["x_base"], sample_b["x_base"])
        self.assertEqual(sample["x_augmented"], sample_b["x_augmented"])
        self.assertEqual(sample["y"], sample_b["y"])

    def test_split_purges_forward_targets_at_boundaries(self):
        market_dates = []
        day = date(2018, 1, 1)
        while day <= date(2026, 10, 31):
            if day.weekday() < 5:
                market_dates.append(day)
            day += timedelta(days=1)
        samples = []
        for i in range(62, len(market_dates) - 5):
            samples.append({
                "date": market_dates[i].isoformat(),
                "index": i,
                "target_end_index": i + 5,
            })
        splits = split_samples(samples, market_dates)
        val_idx = next(i for i, day in enumerate(market_dates) if day >= date(2023, 1, 3))
        test_idx = next(i for i, day in enumerate(market_dates) if day >= date(2025, 1, 2))
        self.assertLess(max(row["target_end_index"] for row in splits["train"]), val_idx)
        self.assertLess(max(row["target_end_index"] for row in splits["validation"]), test_idx)
        self.assertTrue(all(row["index"] >= test_idx for row in splits["test"]))

    def test_ols_recovers_known_linear_relationship(self):
        rows = []
        for i in range(200):
            x = [float(i), float(i % 11), float((i * 7) % 17), float((i * 3) % 19)]
            y = 2.0 + 1.5 * x[0] - 0.7 * x[1] + 0.25 * x[2] + 2.0 * x[3]
            rows.append({"x_base": x, "y": y})
        model = fit_ols(rows, "x_base")
        self.assertAlmostEqual(predict(model, rows[100]), rows[100]["y"], places=8)

    def test_block_bootstrap_is_deterministic(self):
        values = [float((i % 7) - 3) for i in range(100)]
        first = block_bootstrap_ci(values, reps=200, block=10, seed=7)
        second = block_bootstrap_ci(values, reps=200, block=10, seed=7)
        self.assertEqual(first, second)
        self.assertLessEqual(first[1], first[0])
        self.assertGreaterEqual(first[2], first[0])

    def test_stale_short_sources_are_not_accepted_or_backtested(self):
        now = datetime(2026, 11, 29, tzinfo=timezone.utc)
        start = date(2026, 1, 1)
        market = {start + timedelta(days=i): 0.001 * ((i % 7) - 3) for i in range(100)}
        bgcr = {
            start + timedelta(days=i): {
                "rate": 3.0, "p1": 2.9, "p99": 3.1, "volume": 500.0,
            }
            for i in range(100)
        }
        bgcr_stats = {
            "returned_bgcr_rows": 100, "valid_rows": 100,
            "revision_flags_excluded": 0, "missing_or_invalid_percentile_rows": 0,
            "valid_fraction": 1.0, "first_date": start.isoformat(),
            "last_date": (start + timedelta(days=99)).isoformat(),
            "volume_observations": 100,
        }
        market_stats = {
            "rows": 100, "first_date": start.isoformat(),
            "last_date": (start + timedelta(days=99)).isoformat(),
        }
        result = run_analysis(
            bgcr, bgcr_stats, market, market_stats, "a" * 64, "b" * 64,
            retrieved_at=now,
        )
        self.assertEqual(result["execution_status"], "COMPLETED")
        self.assertEqual(result["source_acceptance"], "NOT_ACCEPTED")
        self.assertEqual(result["backtest_status"], "NOT_RUN")

    def test_closed_hypothesis_has_no_dispatch_path(self):
        from pathlib import Path
        bridge = Path(".github/workflows/chatgpt-control-pr-dispatch.yml").read_text(encoding="utf-8")
        self.assertNotIn("/qfr-run-bgcr-repo-dispersion", bridge)
        self.assertNotIn("bgcr-repo-dispersion-equity-vol.yml", bridge)
        self.assertFalse(Path(".github/workflows/bgcr-repo-dispersion-equity-vol.yml").exists())
        self.assertIn("source_sha", bridge)


if __name__ == "__main__":
    unittest.main()
