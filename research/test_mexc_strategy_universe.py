import csv
import gzip
import json
import tempfile
import unittest
from pathlib import Path

import mexc_strategy_universe as s

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/mexc/strategy_inputs/20261207-data-eligible-crypto-usdt-perps'
RESULTS = ROOT / 'research/experiments/20261207-data-eligible-crypto-usdt-perps'


def bars_from(opens, closes=None):
    closes = closes or opens
    return [
        {'time': i * 86400, 'open': float(o), 'high': float(max(o, c) * 1.01),
         'low': float(min(o, c) * .99), 'close': float(c)}
        for i, (o, c) in enumerate(zip(opens, closes))
    ]


class MEXCStrategyUniverseTests(unittest.TestCase):
    def test_hash_pinned_256_symbol_panel_loads(self):
        candles, funding, manifest = s.load_panels(DATA)
        self.assertEqual(len(candles), 256)
        self.assertEqual(set(candles), set(funding))
        self.assertEqual(manifest['selection_summary']['eligible'], 256)

    def test_panel_hash_tampering_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            for name in ('source_manifest.json', 'candles_panel.csv.gz', 'funding_panel.csv.gz'):
                (tmp / name).write_bytes((DATA / name).read_bytes())
            with (tmp / 'candles_panel.csv.gz').open('ab') as f:
                f.write(b'corrupt')
            with self.assertRaisesRegex(ValueError, 'panel file hash mismatch'):
                s.load_panels(tmp)

    def test_selection_is_data_quality_not_performance_rank(self):
        manifest = json.loads((DATA / 'source_manifest.json').read_text())
        self.assertTrue(manifest['selection_policy']['no_top_n_or_performance_based_filtering'])
        self.assertEqual(manifest['selection_summary']['eligible'], 256)
        self.assertEqual(manifest['selection_summary']['candle_history_contiguous_and_current'], 256)

    def test_every_selected_candle_is_two_years_or_more(self):
        _, _, manifest = s.load_panels(DATA)
        self.assertTrue(all(x['candle_rows'] >= 730 for x in manifest['symbols']))

    def test_every_selected_funding_series_is_at_least_one_year_and_reconciled(self):
        _, _, manifest = s.load_panels(DATA)
        for x in manifest['symbols']:
            self.assertEqual(x['funding_count_reconciliation'], 'PASS')
            self.assertEqual(x['funding_duplicate_rows'], 0)
            self.assertGreaterEqual(x['funding_rows'], 1)
            self.assertGreaterEqual(
                s.parse_utc(x['funding_last_utc']) - s.parse_utc(x['funding_first_utc']),
                365 * 86400,
            )

    def test_all_selected_daily_calendars_have_same_common_end(self):
        candles, _, _ = s.load_panels(DATA)
        ends = {rows[-1]['time'] for rows in candles.values()}
        self.assertEqual(len(ends), 1)
        self.assertEqual(s.utc_text(next(iter(ends))), '2026-12-07T00:00:00Z')

    def test_common_funding_window_is_fully_shared(self):
        candles, funding, _ = s.load_panels(DATA)
        latest_first = max(events[0][0] for events in funding.values())
        self.assertEqual(s.utc_text(latest_first), '2025-06-16T16:00:00Z')
        self.assertTrue(all(events[-1][0] > latest_first + 365 * 86400 for events in funding.values()))
        self.assertEqual(candles['BTC_USDT'][-1]['time'], candles['ETH_USDT'][-1]['time'])

    def test_funding_events_assigned_to_open_interval(self):
        b = bars_from([100, 101, 102])
        grouped = s.funding_by_interval(b, [(0, .1), (12*3600, .01), (86400, .02), (86400+1, .03), (172800, .04)])
        self.assertAlmostEqual(grouped[0], .03)
        self.assertAlmostEqual(grouped[1], .07)
        self.assertNotIn(-1, grouped)

    def test_funding_cashflow_sign_is_correct_for_long_and_short(self):
        closes_long = [100.0] * 53
        closes_long[50] = 110.0
        long_bars = bars_from([100.0] * 53, closes_long)
        long_event = [(long_bars[51]['time'] + 12*3600, .01)]
        _, long_diag = s.simulate_symbol(long_bars, long_event, 51, 52, 'trend_ls', 0.0, True)

        closes_short = [100.0] * 53
        closes_short[50] = 90.0
        short_bars = bars_from([100.0] * 53, closes_short)
        short_event = [(short_bars[51]['time'] + 12*3600, .01)]
        _, short_diag = s.simulate_symbol(short_bars, short_event, 51, 52, 'trend_ls', 0.0, True)

        self.assertLess(long_diag['funding_cashflow_fraction_initial_capital'], 0.0)
        self.assertGreater(short_diag['funding_cashflow_fraction_initial_capital'], 0.0)

    def test_hodl_holds_fixed_quantity_and_charges_entry_and_terminal_cost(self):
        b = bars_from([100, 110, 121], [100, 110, 121])
        pnl, d = s.simulate_symbol(b, [], 0, 2, 'hodl', 0.0005, False)
        cost = .0013
        expected = .21 - cost - (1.21 * cost)
        self.assertAlmostEqual(sum(pnl), expected, places=10)
        self.assertAlmostEqual(d['gross_turnover_including_final_flatten'], 2.21, places=10)
        self.assertEqual(d['position_switches'], 1)

    def test_trend_signal_uses_prior_completed_close_not_current_bar(self):
        values = [100.0 + i for i in range(55)]
        a = bars_from(values, values)
        b = bars_from(values, values)
        b[51]['close'] = 1e9
        target_a = s.trend_target(a, 51, 'trend_ls')
        target_b = s.trend_target(b, 51, 'trend_ls')
        self.assertEqual(target_a, target_b)
        with self.assertRaises(ValueError):
            s.trend_target(a, 50, 'trend_ls')

    def test_fixed_capital_accounting_is_additive(self):
        m = s.metrics([.10, .10])
        self.assertAlmostEqual(m['total_return'], .20)
        self.assertFalse(m['equity_depleted'])

    def test_sleeve_stops_at_one_hundred_percent_loss(self):
        capped = s.cap_single_sleeve([.1, -.5, -.9, .2])
        self.assertEqual(capped[:2], [.1, -.5])
        self.assertAlmostEqual(capped[2], -.6)
        self.assertEqual(capped[3], 0.0)
        self.assertAlmostEqual(sum(capped), -1.0)
        self.assertTrue(s.metrics(capped)['equity_depleted'])

    def test_depleted_sleeve_stops_future_cost_and_funding(self):
        # One interval, an intentionally extreme funding debit that exhausts the sleeve.
        b = bars_from([100, 100, 100], [100, 100, 100])
        pnl, d = s.simulate_symbol(b, [(12*3600, 1.1), (86400+12*3600, 1.1)], 0, 2, 'hodl', 0.0, True)
        self.assertAlmostEqual(pnl[0], -1.0)
        self.assertEqual(pnl[1], 0.0)
        self.assertTrue(d['equity_depleted'])
        self.assertEqual(d['equity_depleted_at_interval'], 1)
        self.assertAlmostEqual(d['funding_cashflow_fraction_initial_capital'], -1.1)

    def test_prior_reported_experiment_is_present_for_full_reproducibility(self):
        result = json.loads((RESULTS / 'RESULTS.json').read_text())
        self.assertEqual(result['data_selection']['eligible'], 256)
        self.assertEqual(len(result['per_symbol_results']), 256)
        self.assertEqual(result['common_windows']['common_price_only']['intervals'], 679)
        self.assertEqual(result['common_windows']['common_funding_inclusive']['intervals'], 538)

    def test_all_asset_csv_has_one_row_per_contract(self):
        with (RESULTS / 'PER_SYMBOL_RESULTS.csv').open(newline='') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 256)
        self.assertEqual(len({r['symbol'] for r in rows}), 256)

    def test_portfolio_return_equals_mean_of_equal_capital_sleeves(self):
        result = json.loads((RESULTS / 'RESULTS.json').read_text())
        rows = result['per_symbol_results']
        for window, portfolio_key in [('common_price_only', 'common_price_only'), ('common_funding_inclusive', 'common_funding_inclusive')]:
            mean = sum(r[f'{window}_trend_ls_return'] for r in rows) / len(rows)
            portfolio = result['portfolio_results'][portfolio_key]['50d_trend_long_short']['metrics']['total_return']
            self.assertAlmostEqual(mean, portfolio, places=10)


if __name__ == '__main__':
    unittest.main(verbosity=2)
