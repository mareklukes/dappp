"""Daily summaries: time per category, goals and the score for each day.

`SummaryService` loads everything needed for a range of days from the
database in a few queries and combines it with the pure functions from
`day_stats`, `goals`, `scoring` and `streak`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Callable

from dappp.core.day_stats import productive_and_total, seconds_by_day_and_category
from dappp.core.goals import GoalProgress, evaluate_goals
from dappp.core.models import ScoreAdjustment
from dappp.core.scoring import DayInput, DayScore, ScoringStrategy, default_strategy
from dappp.core.streak import current_streak
from dappp.core.timeutils import day_range_utc, iter_days, local_today, now_utc
from dappp.data.database import Database

# How far back the streak is computed (a streak longer than this is shown as this number).
STREAK_LOOKBACK_DAYS = 400


@dataclass
class DaySummary:
    """Everything shown about one day."""

    day: date
    seconds_by_category: dict[int, float] = field(default_factory=dict)
    productive_seconds: float = 0.0
    total_seconds: float = 0.0
    goals: list[GoalProgress] = field(default_factory=list)
    adjustments: list[ScoreAdjustment] = field(default_factory=list)
    score: DayScore | None = None

    @property
    def goals_done(self) -> int:
        return sum(1 for g in self.goals if g.done)

    @property
    def has_data(self) -> bool:
        return self.score is not None


class SummaryService:
    def __init__(
        self,
        db: Database,
        strategy: ScoringStrategy | None = None,
        clock: Callable[[], datetime] = now_utc,
    ):
        self._db = db
        self.strategy = strategy or default_strategy()
        self._clock = clock

    def summaries(self, first: date, last: date) -> dict[date, DaySummary]:
        """Summaries for every day from first to last (inclusive)."""
        now = self._clock()
        start_utc, end_utc = day_range_utc(first, last)

        sessions = self._db.sessions.overlapping(start_utc, end_utc)
        time_per_day = seconds_by_day_and_category(sessions, now)
        productive_ids = self._db.categories.productive_ids()
        goals = self._db.goals.list(include_archived=True)
        checks = self._db.goals.checks_between(first, last)
        adjustments = self._db.adjustments.between(first, last)

        result: dict[date, DaySummary] = {}
        for day in iter_days(first, last):
            per_category = time_per_day.get(day, {})
            productive, total = productive_and_total(per_category, productive_ids)
            checked_ids = {goal_id for goal_id, d in checks if d == day}
            progress = evaluate_goals(goals, day, per_category, checked_ids)
            day_adjustments = [a for a in adjustments if a.day == day]

            score = self.strategy.score_day(
                DayInput(
                    day=day,
                    productive_seconds=productive,
                    total_seconds=total,
                    goals_total=len(progress),
                    goals_done=sum(1 for g in progress if g.done),
                    adjustments=tuple(a.points for a in day_adjustments),
                )
            )
            result[day] = DaySummary(
                day=day,
                seconds_by_category=per_category,
                productive_seconds=productive,
                total_seconds=total,
                goals=progress,
                adjustments=day_adjustments,
                score=score,
            )
        return result

    def summary(self, day: date) -> DaySummary:
        """Summary of a single day."""
        return self.summaries(day, day)[day]

    def scores(self, first: date, last: date) -> dict[date, float | None]:
        """Total score per day (None = no data)."""
        return {
            day: (s.score.total if s.score else None)
            for day, s in self.summaries(first, last).items()
        }

    def streak(self, today: date | None = None) -> int:
        """Current streak using the threshold from settings."""
        today = today or local_today()
        threshold = float(self._db.settings.get("streak_threshold"))
        scores = self.scores(today - timedelta(days=STREAK_LOOKBACK_DAYS), today)
        return current_streak(scores, today, threshold)
