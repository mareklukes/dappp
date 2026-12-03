"""Turning sessions into time per day and category."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime
from typing import Iterable

from dappp.core.models import Session
from dappp.core.timeutils import split_by_local_day


def seconds_by_day_and_category(
    sessions: Iterable[Session], now: datetime
) -> dict[date, dict[int, float]]:
    """Tracked seconds per local day and category.

    Pauses are left out and sessions over midnight are split between both days.
    A running session counts up to `now`.
    """
    result: dict[date, dict[int, float]] = defaultdict(lambda: defaultdict(float))
    for session in sessions:
        for start, end in session.active_intervals(now):
            for day, seconds in split_by_local_day(start, end).items():
                result[day][session.category_id] += seconds
    return {day: dict(per_category) for day, per_category in result.items()}


def productive_and_total(
    seconds_by_category: dict[int, float], productive_ids: set[int]
) -> tuple[float, float]:
    """Return (productive seconds, all tracked seconds) for one day."""
    total = sum(seconds_by_category.values())
    productive = sum(s for cid, s in seconds_by_category.items() if cid in productive_ids)
    return productive, total
