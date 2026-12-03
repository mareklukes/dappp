"""Daily score calculation.

The rest of the app only talks to the `ScoringStrategy` interface, so the
formula can be replaced later without touching the UI or the database:
write a new class with a `score_day()` method and return it from
`default_strategy()`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Protocol


@dataclass(frozen=True)
class DayInput:
    """Everything a scoring strategy may use for one day."""

    day: date
    productive_seconds: float
    total_seconds: float
    goals_total: int
    goals_done: int
    adjustments: tuple[float, ...] = ()  # bonus (+) / penalty (-) points, e.g. Trestaci mode


@dataclass(frozen=True)
class DayScore:
    """Result of scoring one day. `total` can be above 100 thanks to bonuses."""

    day: date
    base: float  # score from the formula, 0-100
    bonus: float = 0.0  # sum of positive adjustments
    penalty: float = 0.0  # sum of negative adjustments as a positive number
    explanation: tuple[str, ...] = field(default=())  # human readable lines for the UI

    @property
    def total(self) -> float:
        """Final score (never below 0)."""
        return max(0.0, self.base + self.bonus - self.penalty)


class ScoringStrategy(Protocol):
    """Interface for any scoring formula."""

    name: str

    def score_day(self, data: DayInput) -> DayScore | None:
        """Return the score, or None when the day has no data."""
        ...


class PlaceholderScoring:
    """Simple first version of the formula.

    score = 0.7 * (productive time / total tracked time * 100)
          + 0.3 * (percentage of standing goals completed)
          + bonuses - penalties

    - A day without tracked time has no score (None), not 0.
    - If there are no standing goals that day, the time part gets 100 % weight.
    """

    name = "placeholder-v1"
    TIME_WEIGHT = 0.7
    GOALS_WEIGHT = 0.3

    def score_day(self, data: DayInput) -> DayScore | None:
        if data.total_seconds <= 0:
            return None

        time_percent = data.productive_seconds / data.total_seconds * 100
        lines = [f"Productive time: {time_percent:.0f} % of tracked time"]

        if data.goals_total > 0:
            goals_percent = data.goals_done / data.goals_total * 100
            base = self.TIME_WEIGHT * time_percent + self.GOALS_WEIGHT * goals_percent
            lines.append(
                f"Standing goals: {data.goals_done}/{data.goals_total} done ({goals_percent:.0f} %)"
            )
            lines.append(
                f"Base = {self.TIME_WEIGHT} × {time_percent:.0f} + "
                f"{self.GOALS_WEIGHT} × {goals_percent:.0f} = {base:.1f}"
            )
        else:
            base = time_percent
            lines.append("No standing goals: time counts 100 %")
            lines.append(f"Base = {base:.1f}")

        bonus = sum(p for p in data.adjustments if p > 0)
        penalty = -sum(p for p in data.adjustments if p < 0)
        if bonus:
            lines.append(f"Bonus: +{bonus:g}")
        if penalty:
            lines.append(f"Penalty: −{penalty:g}")

        return DayScore(
            day=data.day,
            base=base,
            bonus=bonus,
            penalty=penalty,
            explanation=tuple(lines),
        )


def default_strategy() -> ScoringStrategy:
    """The formula the app uses. Change this line to switch formulas."""
    return PlaceholderScoring()
