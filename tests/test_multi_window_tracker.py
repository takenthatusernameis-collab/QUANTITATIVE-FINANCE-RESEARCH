#!/usr/bin/env python3
"""Deterministic edge-contract tests for the multi-window tracker."""
import sys
import unittest
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"research/experiments/20261216-multi-window-extreme-gainer-loser-tracker"))
import build_tracker as tracker
import finalize_tracker as finalizer
from supertrend_overlay.strategy import calculate_supertrend_direction, simulate_directional_event

class TrackerContractTests(unittest.TestCase):
    def test_all_formation_window_boundaries_and_daily_gaps(self):
        for lookback in tracker.FORMATION_WINDOWS:
            with self.subTest(lookback=lookback):
                present=np.ones((lookback+2,1),dtype=bool)
                prefix=np.vstack([np.zeros((1,1),dtype=np.int32),
                                  np.cumsum(~present,axis=0,dtype=np.int32)])
                self.assertTrue(bool(tracker.complete_window_mask(prefix,lookback,lookback)[0]))
                present[1,0]=False
                prefix=np.vstack([np.zeros((1,1),dtype=np.int32),
                                  np.cumsum(~present,axis=0,dtype=np.int32)])
                self.assertFalse(bool(tracker.complete_window_mask(prefix,lookback,lookback)[0]))

    def test_explicit_asset_class_labels_without_ticker_inference(self):
        self.assertEqual(tracker.classify_asset_class("equity", "stock"), "equity")
        self.assertEqual(tracker.classify_asset_class("unknown label"), "unclassified")

    def test_insufficient_breadth_boundary(self):
        self.assertFalse(tracker.has_minimum_breadth(19))
        self.assertTrue(tracker.has_minimum_breadth(20))

    def test_symbol_ascending_ties_for_both_extremes(self):
        symbols=np.asarray(["A","B","C","D"],dtype=object)
        indices=np.arange(4,dtype=np.int64)
        winner,loser,top_ties,bottom_ties=tracker.select_extremes(
            symbols,indices,np.asarray([0.2,0.2,-0.1,-0.1]))
        self.assertEqual((winner,loser,top_ties,bottom_ties),(0,2,2,2))
        self.assertEqual(symbols[winner],"A")
        self.assertEqual(symbols[loser],"C")

    def test_all_forward_horizon_endpoints_and_no_lookahead(self):
        for horizon in tracker.FORWARD_HORIZONS:
            with self.subTest(horizon=horizon):
                observed=np.arange(horizon+2,dtype=np.int64)
                opens=np.arange(horizon+2,dtype=float)+10.0
                outcome=tracker.next_open_outcome(opens,observed,0,horizon)
                self.assertIsNotNone(outcome)
                value,entry,exit_=outcome
                self.assertEqual(entry,1)
                self.assertEqual(exit_,horizon+1)
                self.assertAlmostEqual(value,opens[horizon+1]/opens[1]-1.0)
                self.assertGreater(entry,0)
                self.assertIsNone(tracker.next_open_outcome(opens,observed[:-2],0,horizon))

    def test_ragged_observations_and_invalid_prices_are_missing(self):
        observed=np.asarray([0,2,5,8],dtype=np.int64)
        opens=np.asarray([10.0,11.0,12.0,13.0,14.0,15.0,16.0,17.0,18.0])
        outcome=tracker.next_open_outcome(opens,observed,0,1)
        self.assertEqual(outcome[1:],(2,5))
        opens[2]=0.0
        self.assertIsNone(tracker.next_open_outcome(opens,observed,0,1))
        opens[2]=float("nan")
        self.assertIsNone(tracker.next_open_outcome(opens,observed,0,1))

    def test_gzip_output_is_deterministic_and_round_trips(self):
        payload=b"signal_date,symbol,return\\n2026-01-01,ABC,0.1\\n"
        first=finalizer.compress_deterministically(payload)
        second=finalizer.compress_deterministically(payload)
        self.assertEqual(first,second)
        self.assertEqual(__import__("gzip").decompress(first),payload)

    def test_extreme_selection_rejects_empty_or_misaligned_inputs(self):
        with self.assertRaises(ValueError):
            tracker.select_extremes(["A"],np.asarray([],dtype=int),np.asarray([],dtype=float))
        with self.assertRaises(ValueError):
            tracker.select_extremes(["A","B"],np.asarray([0,1]),np.asarray([0.1]))


class SupertrendOverlayTests(unittest.TestCase):
    def test_atr_warmup_and_gap_reset(self):
        high=np.full(24,101.0); low=np.full(24,99.0); close=np.full(24,100.0)
        high[10]=np.nan; low[10]=np.nan; close[10]=np.nan
        direction=calculate_supertrend_direction(high,low,close)
        self.assertTrue(np.all(direction[:9]==0))
        self.assertEqual(int(direction[9]),-1)
        self.assertEqual(int(direction[10]),0)
        self.assertTrue(np.all(direction[11:20]==0))
        self.assertEqual(int(direction[20]),-1)

    def test_initialization_is_not_a_fresh_bullish_flip(self):
        high=np.full(12,101.0); low=np.full(12,99.0); close=np.full(12,100.0)
        direction=calculate_supertrend_direction(high,low,close)
        self.assertEqual(int(direction[9]),-1)
        self.assertNotEqual(int(direction[8]),-1)

    def test_fresh_long_flip_enters_next_open_and_exits_on_opposite_flip(self):
        dates=np.arange(9,dtype=np.int64)*86400
        opens=np.asarray([100,101,102,103,104,105,106,107,108],dtype=float)
        observed=np.arange(9,dtype=np.int64)
        direction=np.asarray([0,-1,-1,1,1,1,-1,-1,-1],dtype=np.int8)
        trade=simulate_directional_event(opens,observed,direction,dates,2,5,1)
        self.assertEqual(trade["status"],"TRADE")
        self.assertEqual(trade["entry_flip_ts"],dates[3])
        self.assertEqual(trade["entry_ts"],dates[4])
        self.assertEqual(trade["exit_flip_ts"],dates[6])
        self.assertEqual(trade["exit_ts"],dates[7])
        self.assertAlmostEqual(trade["return"],107/104-1)
        self.assertEqual(trade["exit_reason"],"OPPOSITE_SUPERTREND_FLIP")

    def test_fresh_short_flip_uses_short_return_convention(self):
        dates=np.arange(9,dtype=np.int64)*86400
        opens=np.asarray([100,101,102,103,104,105,106,107,108],dtype=float)
        observed=np.arange(9,dtype=np.int64)
        direction=np.asarray([0,1,1,-1,-1,-1,1,1,1],dtype=np.int8)
        trade=simulate_directional_event(opens,observed,direction,dates,2,5,-1)
        self.assertEqual(trade["status"],"TRADE")
        self.assertAlmostEqual(trade["return"],1-107/104)

    def test_already_aligned_trend_does_not_trigger_entry(self):
        dates=np.arange(8,dtype=np.int64)*86400
        opens=np.arange(8,dtype=float)+100
        observed=np.arange(8,dtype=np.int64)
        direction=np.asarray([0,-1,1,1,1,1,1,1],dtype=np.int8)
        trade=simulate_directional_event(opens,observed,direction,dates,2,3,1)
        self.assertEqual(trade["status"],"NO_POST_EVENT_FLIP")

    def test_flip_without_room_for_next_open_is_not_entered(self):
        dates=np.arange(7,dtype=np.int64)*86400
        opens=np.arange(7,dtype=float)+100
        observed=np.arange(7,dtype=np.int64)
        direction=np.asarray([0,-1,-1,-1,1,1,1],dtype=np.int8)
        trade=simulate_directional_event(opens,observed,direction,dates,2,2,1)
        self.assertEqual(trade["status"],"FLIP_TOO_LATE_FOR_HORIZON")

    def test_horizon_endpoint_missing_is_unavailable_not_zero(self):
        dates=np.arange(4,dtype=np.int64)*86400
        opens=np.arange(4,dtype=float)+100
        observed=np.arange(4,dtype=np.int64)
        direction=np.asarray([0,-1,-1,-1],dtype=np.int8)
        trade=simulate_directional_event(opens,observed,direction,dates,1,3,1)
        self.assertEqual(trade["status"],"HORIZON_ENDPOINT_UNAVAILABLE")
        self.assertIsNone(trade["return"])


if __name__=="__main__":
    unittest.main()
