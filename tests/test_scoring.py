"""Tests for the daily score formula and the streak."""

from datetime import date, timedelta

import pytest

from dappp.core.scoring import DayInput, PlaceholderScoring
from dappp.core.streak import current_streak

DAY = date(2026, 12, 3)
HOUR = 3600


def score(**kwargs):
    defaults = dict(day=DAY, productive_seconds=0, total_seconds=0, goals_total=0, goals_done=0)
    defaults.update(kwargs)
    return PlaceholderScoring().score_day(DayInput(**defaults))


# ------------------------------------------------------------------- scoring


def test_day_without_data_has_no_score():
    assert score() is None


def test_formula_with_goals():
    # 3 of 4 hours productive = 75 %, 1 of 2 goals = 50 %
    result = score(productive_seconds=3 * HOUR, total_seconds=4 * HOUR, goals_total=2, goals_done=1)
    assert result.total == pytest.approx(0.7 * 75 + 0.3 * 50)  # 67.5


def test_perfect_day_is_100():
    result = score(productive_seconds=HOUR, total_seconds=HOUR, goals_total=3, goals_done=3)
    assert result.total == pytest.approx(100)


def test_only_distraction_gives_zero_not_none():
    result = score(productive_seconds=0, total_seconds=HOUR, goals_total=1, goals_done=0)
    assert result is not None
    assert result.total == 0


def test_without_goals_time_counts_fully():
    result = score(productive_seconds=HOUR, total_seconds=2 * HOUR)
    assert result.total == pytest.approx(50)


def test_bonus_can_go_over_100():
    result = score(productive_seconds=HOUR, total_seconds=HOUR, adjustments=(15,))
    assert result.bonus == 15
    assert result.total == pytest.approx(115)


def test_penalty_is_subtracted_but_not_below_zero():
    result = score(productive_seconds=HOUR, total_seconds=2 * HOUR, adjustments=(10, -20))
    assert result.bonus == 10
    assert result.penalty == 20
    assert result.total == pytest.approx(40)
    assert score(productive_seconds=0, total_seconds=HOUR, adjustments=(-50,)).total == 0


def test_explanation_is_filled():
    result = score(productive_seconds=HOUR, total_seconds=HOUR, goals_total=1, goals_done=1)
    assert any("Base" in line for line in result.explanation)


# -------------------------------------------------------------------- streak


def days_back(*values):
    """Scores for DAY, DAY-1, DAY-2, ... in this order."""
    return {DAY - timedelta(days=i): v for i, v in enumerate(values)}


def test_streak_counts_days_in_a_row():
    assert current_streak(days_back(80, 70, 65, 10, 90), DAY, 60) == 3


def test_threshold_is_inclusive():
    assert current_streak(days_back(60, 60), DAY, 60) == 2


def test_day_without_data_breaks_streak():
    assert current_streak(days_back(80, None, 90), DAY, 60) == 1


def test_today_in_progress_does_not_break_streak():
    # Today has no data yet (or is still low): yesterday's streak continues.
    assert current_streak(days_back(None, 70, 70), DAY, 60) == 2
    assert current_streak(days_back(20, 70, 70), DAY, 60) == 2


def test_no_streak():
    assert current_streak({}, DAY, 60) == 0
