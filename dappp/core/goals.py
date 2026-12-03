"""Evaluation of standing goals for a given day."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Iterable, Mapping

from dappp.core.models import Goal, GoalKind


@dataclass(frozen=True)
class GoalProgress:
    """How a standing goal is doing on one day."""

    goal: Goal
    done: bool
    current_minutes: float | None = None  # time goals only
    target_minutes: int | None = None  # time goals only

    @property
    def is_automatic(self) -> bool:
        """Time goals are filled automatically, check goals by hand."""
        return self.goal.kind == GoalKind.TIME


def evaluate_goals(
    goals: Iterable[Goal],
    day: date,
    seconds_by_category: Mapping[int, float],
    checked_goal_ids: set[int],
) -> list[GoalProgress]:
    """Progress of every goal that is active on `day`.

    - time goal: done when tracked minutes in its category >= target minutes
    - check goal: done when the user ticked it off that day
    """
    result: list[GoalProgress] = []
    for goal in goals:
        if not goal.is_active_on(day):
            continue
        if goal.kind == GoalKind.TIME:
            minutes = seconds_by_category.get(goal.category_id, 0.0) / 60
            target = goal.target_minutes or 0
            result.append(GoalProgress(goal, minutes >= target, minutes, target))
        else:
            result.append(GoalProgress(goal, goal.id in checked_goal_ids))
    return result
