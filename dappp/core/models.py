"""Plain data classes shared by all layers (no Qt, no SQL here)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum


class SessionMode(StrEnum):
    """How strict a work session is."""

    NORMAL = "normal"
    TRESTACI = "trestaci"  # "Trestací mode" - fixed length, cannot be stopped (output 3)


class SessionStatus(StrEnum):
    """Life cycle of a session."""

    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"  # e.g. Trestací mode session killed by a forced quit


class SessionSource(StrEnum):
    """Where a session came from. Manual entries win over automatic ones (output 2)."""

    TIMER = "timer"
    MANUAL = "manual"
    AUTO = "auto"


class GoalKind(StrEnum):
    """Type of a standing (daily) goal."""

    TIME = "time"  # filled automatically from tracked time in a category
    CHECK = "check"  # ticked off by hand


@dataclass
class Category:
    """A category of time, e.g. School or Distraction."""

    id: int | None
    name: str
    color: str  # "#RRGGBB"
    is_productive: bool = True
    is_archived: bool = False
    sort_order: int = 0


@dataclass
class Pause:
    """A pause inside a session. `end_at is None` means the pause is still going on."""

    id: int | None
    session_id: int | None
    start_at: datetime
    end_at: datetime | None = None


@dataclass
class Session:
    """One block of tracked time (from the timer or added by hand)."""

    id: int | None
    category_id: int
    start_at: datetime
    end_at: datetime | None = None  # None while the session is running
    description: str = ""
    mode: SessionMode = SessionMode.NORMAL
    status: SessionStatus = SessionStatus.RUNNING
    source: SessionSource = SessionSource.TIMER
    planned_duration_s: int | None = None  # used by Trestací mode
    last_heartbeat_at: datetime | None = None
    uuid: str = ""
    pauses: list[Pause] = field(default_factory=list)

    @property
    def is_running(self) -> bool:
        return self.status == SessionStatus.RUNNING

    @property
    def is_paused(self) -> bool:
        return any(p.end_at is None for p in self.pauses)

    def active_intervals(self, now: datetime) -> list[tuple[datetime, datetime]]:
        """Time intervals when the session was really running (pauses cut out)."""
        end = self.end_at or now
        intervals: list[tuple[datetime, datetime]] = []
        cursor = self.start_at
        for pause in sorted(self.pauses, key=lambda p: p.start_at):
            pause_end = pause.end_at or end
            if pause.start_at > cursor:
                intervals.append((cursor, min(pause.start_at, end)))
            cursor = max(cursor, pause_end)
        if cursor < end:
            intervals.append((cursor, end))
        return [(a, b) for a, b in intervals if b > a]

    def active_seconds(self, now: datetime) -> float:
        """Tracked seconds without pauses."""
        return sum((b - a).total_seconds() for a, b in self.active_intervals(now))


@dataclass
class Goal:
    """A standing goal that repeats every day, e.g. '10 min Math daily'."""

    id: int | None
    title: str
    kind: GoalKind
    active_from: date
    category_id: int | None = None  # only for time goals
    target_minutes: int | None = None  # only for time goals
    archived_at: date | None = None  # goal counts for days before this date
    sort_order: int = 0
    uuid: str = ""

    def is_active_on(self, day: date) -> bool:
        """Does this goal count for the given day?"""
        if day < self.active_from:
            return False
        return self.archived_at is None or day < self.archived_at


@dataclass
class DailyTask:
    """A one-off task for a single day (short-term goal)."""

    id: int | None
    day: date
    title: str
    is_done: bool = False
    sort_order: int = 0


@dataclass
class LongTermGoal:
    """A long-term goal with a deadline and manually entered progress."""

    id: int | None
    title: str
    deadline: date | None = None
    progress_percent: int = 0
    notes: str = ""
    archived_at: date | None = None
    uuid: str = ""


@dataclass
class ScoreAdjustment:
    """Bonus (+) or penalty (-) points for a day, e.g. from Trestací mode."""

    id: int | None
    day: date
    points: float
    reason: str
    session_id: int | None = None
