import csv, json, pathlib, tempfile, unittest
from qfr_recovery_strategy_import import build

ARCHIVE = "artifacts/mexc-recovery-47902763003.zip"

class RecoveryImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.result = build(ARCHIVE, cls.tmp.name)
        cls.panel = pathlib.Path(cls.result["panel_dir"])
        cls.summary = cls.result["summary"]
    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_01_exact_contract_count(self):
        self.assertEqual(self.summary["contracts"], 256)
    def test_02_fixed_window_start(self):
        self.assertEqual(self.summary["window_start_utc"], "2026-10-18T00:00:00Z")
    def test_03_fixed_window_end(self):
        self.assertEqual(self.summary["window_end_utc"], "2026-12-07T00:00:00Z")
    def test_04_exact_50_intervals(self):
        self.assertEqual(self.summary["intervals"], 50)
    def test_05_equal_weight_mean(self):
        self.assertAlmostEqual(self.summary["equal_weight_mean_price_return"], -0.3940084436783435, places=14)
    def test_06_median(self):
        self.assertAlmostEqual(self.summary["median_price_return"], -0.4104377183316532, places=14)
    def test_07_positive_fraction(self):
        self.assertAlmostEqual(self.summary["positive_contract_fraction"], 0.0390625, places=14)
    def test_08_best_symbol(self):
        self.assertEqual(self.summary["best_symbol"], "DODO_USDT")
    def test_09_worst_symbol(self):
        self.assertEqual(self.summary["worst_symbol"], "APE_USDT")
    def test_10_all_symbols_are_usdt(self):
        with (self.panel/"panel.csv").open(newline="") as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),256)
        self.assertTrue(all(r["symbol"].endswith("_USDT") and r["quote_coin"]=="USDT" and r["settle_coin"]=="USDT" for r in rows))
    def test_11_price_only_not_strategy(self):
        self.assertFalse(self.summary["funding_included"])
        self.assertTrue(self.summary["fees_slippage_leverage_excluded"])
    def test_12_acceptance_remains_unestablished(self):
        obj=json.loads((self.panel/"panel.json").read_text())
        self.assertEqual(obj["source_acceptance"],"NOT_ESTABLISHED")
        self.assertEqual(obj["historical_universe_acceptance"],"NOT_ESTABLISHED")

if __name__=="__main__": unittest.main(verbosity=2)
