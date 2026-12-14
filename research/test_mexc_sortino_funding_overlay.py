import math

import pytest

from research.mexc_sortino_funding_overlay import (
    funding_contribution,
    funding_sum_for_interval,
    portfolio_turnover,
    select_tails,
    sortino_score,
)


def test_sortino_uses_exact_60_return_window_and_zero_downside_rule():
    assert sortino_score([0.01] * 60) == math.inf
    assert sortino_score([0.0] * 60) == 0.0
    negative = sortino_score([-0.01] * 60)
    assert math.isfinite(negative) and negative < 0
    with pytest.raises(ValueError):
        sortino_score([0.01] * 59)


def test_funding_interval_is_strictly_open_at_both_boundaries():
    events = [(1000, 0.01), (1001, 0.02), (1500, -0.005), (2000, 0.03)]
    assert funding_sum_for_interval(events, 1000, 2000) == (0.015, 2)


def test_funding_sign_is_correct_for_long_and_short_positions():
    # Positive funding: long pays, short receives. Negative funding reverses it.
    assert funding_contribution("long", 0.001) == -0.001
    assert funding_contribution("short", 0.001) == 0.001
    assert funding_contribution("long", -0.001) == 0.001
    assert funding_contribution("short", -0.001) == -0.001


def test_sortino_tail_selection_is_deterministic_and_disjoint():
    candidates = [
        {"symbol": "A", "long_score": 4.0, "short_score": 1.0},
        {"symbol": "B", "long_score": 3.0, "short_score": 2.0},
        {"symbol": "C", "long_score": 2.0, "short_score": 3.0},
        {"symbol": "D", "long_score": 1.0, "short_score": 4.0},
    ]
    longs, shorts = select_tails(candidates, fraction=0.25)
    assert [x["symbol"] for x in longs] == ["A"]
    assert [x["symbol"] for x in shorts] == ["D"]


def test_overlapping_long_short_candidate_fails_closed_without_substitution():
    candidates = [
        {"symbol": "A", "long_score": 4.0, "short_score": 4.0},
        {"symbol": "B", "long_score": 3.0, "short_score": 1.0},
        {"symbol": "C", "long_score": 1.0, "short_score": 3.0},
        {"symbol": "D", "long_score": 0.0, "short_score": 0.0},
    ]
    with pytest.raises(ValueError, match="overlap"):
        select_tails(candidates, fraction=0.25)


def test_turnover_counts_entry_rebalance_and_exit_notional():
    first = {"A": 0.5, "B": -0.5}
    second = {"A": 0.5, "C": -0.5}
    assert portfolio_turnover(first) == 1.0
    assert portfolio_turnover(second, first) == 1.0
    assert portfolio_turnover({}, second) == 1.0
