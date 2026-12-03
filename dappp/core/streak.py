"""Streak = number of days in a row with a score at or above a threshold."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Mapping


def current_streak(scores: Mapping[date, float | None], today: date, threshold: float) -> int:
    """Count successful days in a row, going back from today.

    - A day is successful when its score is >= threshold.
    - A day without a score (no data) breaks the streak.
    - Today is still in progress: if today is not successful *yet*, the streak
      is counted from yesterday, so it does not drop to 0 in the morning.
    """

    def ok(day: date) -> bool:
        score = scores.get(day)
        return score is not None and score >= threshold

    day = today if ok(today) else today - timedelta(days=1)
    streak = 0
    while ok(day):
        streak += 1
        day -= timedelta(days=1)
    return streak
