"""Repositories: the only place with SQL for reading and writing app data.

Each repository works with one table (or a small group of tables) and
converts database rows to the data classes from `dappp.core.models`.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import date, datetime
from typing import Any, Iterator

from dappp.core.models import (
    Category,
    DailyTask,
    Goal,
    GoalKind,
    LongTermGoal,
    Pause,
    ScoreAdjustment,
    Session,
    SessionMode,
    SessionSource,
    SessionStatus,
)
from dappp.core.timeutils import day_from_db, day_to_db, from_db, now_utc, to_db


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[None]:
    """Run several statements as one transaction (all or nothing)."""
    conn.execute("BEGIN")
    try:
        yield
    except Exception:
        conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT")


def new_uuid() -> str:
    """Globally unique id, useful later for syncing with a server."""
    return str(uuid.uuid4())


# ---------------------------------------------------------------- categories


class CategoryRepository:
    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn

    @staticmethod
    def _from_row(row: sqlite3.Row) -> Category:
        return Category(
            id=row["id"],
            name=row["name"],
            color=row["color"],
            is_productive=bool(row["is_productive"]),
            is_archived=bool(row["is_archived"]),
            sort_order=row["sort_order"],
        )

    def list(self, include_archived: bool = False) -> list[Category]:
        sql = "SELECT * FROM categories"
        if not include_archived:
            sql += " WHERE is_archived = 0"
        sql += " ORDER BY sort_order, id"
        return [self._from_row(r) for r in self._conn.execute(sql)]

    def get(self, category_id: int) -> Category | None:
        row = self._conn.execute(
            "SELECT * FROM categories WHERE id = ?", (category_id,)
        ).fetchone()
        return self._from_row(row) if row else None

    def add(self, name: str, color: str, is_productive: bool = True) -> int:
        next_order = self._conn.execute(
            "SELECT COALESCE(MAX(sort_order), -1) + 1 FROM categories"
        ).fetchone()[0]
        cur = self._conn.execute(
            "INSERT INTO categories (name, color, is_productive, sort_order) VALUES (?, ?, ?, ?)",
            (name.strip(), color, int(is_productive), next_order),
        )
        return cur.lastrowid

    def update(self, category: Category) -> None:
        self._conn.execute(
            """UPDATE categories
               SET name = ?, color = ?, is_productive = ?, is_archived = ?, sort_order = ?
               WHERE id = ?""",
            (
                category.name.strip(),
                category.color,
                int(category.is_productive),
                int(category.is_archived),
                category.sort_order,
                category.id,
            ),
        )

    def productive_ids(self) -> set[int]:
        """Ids of productive categories (archived ones included, for history)."""
        rows = self._conn.execute("SELECT id FROM categories WHERE is_productive = 1")
        return {r[0] for r in rows}


# ------------------------------------------------------------------ sessions


class SessionRepository:
    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn

    def _from_row(self, row: sqlite3.Row, pauses: list[Pause]) -> Session:
        return Session(
            id=row["id"],
            uuid=row["uuid"],
            category_id=row["category_id"],
            description=row["description"],
            mode=SessionMode(row["mode"]),
            status=SessionStatus(row["status"]),
            source=SessionSource(row["source"]),
            start_at=from_db(row["start_at"]),
            end_at=from_db(row["end_at"]),
            planned_duration_s=row["planned_duration_s"],
            last_heartbeat_at=from_db(row["last_heartbeat_at"]),
            pauses=pauses,
        )

    def _pauses_for(self, session_ids: list[int]) -> dict[int, list[Pause]]:
        result: dict[int, list[Pause]] = {sid: [] for sid in session_ids}
        if not session_ids:
            return result
        marks = ",".join("?" * len(session_ids))
        rows = self._conn.execute(
            f"SELECT * FROM pauses WHERE session_id IN ({marks}) ORDER BY start_at",
            session_ids,
        )
        for r in rows:
            result[r["session_id"]].append(
                Pause(r["id"], r["session_id"], from_db(r["start_at"]), from_db(r["end_at"]))
            )
        return result

    def _load(self, rows: list[sqlite3.Row]) -> list[Session]:
        pauses = self._pauses_for([r["id"] for r in rows])
        return [self._from_row(r, pauses[r["id"]]) for r in rows]

    def add(self, session: Session) -> int:
        """Insert a session together with its pauses. Returns the new id."""
        now = to_db(now_utc())
        with transaction(self._conn):
            cur = self._conn.execute(
                """INSERT INTO sessions
                   (uuid, category_id, description, mode, status, source, start_at, end_at,
                    planned_duration_s, last_heartbeat_at, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    session.uuid or new_uuid(),
                    session.category_id,
                    session.description,
                    str(session.mode),
                    str(session.status),
                    str(session.source),
                    to_db(session.start_at),
                    to_db(session.end_at),
                    session.planned_duration_s,
                    to_db(session.last_heartbeat_at),
                    now,
                    now,
                ),
            )
            session_id = cur.lastrowid
            for pause in session.pauses:
                self._conn.execute(
                    "INSERT INTO pauses (session_id, start_at, end_at) VALUES (?, ?, ?)",
                    (session_id, to_db(pause.start_at), to_db(pause.end_at)),
                )
        return session_id

    def update(self, session: Session) -> None:
        """Save changed fields of a session (pauses are handled separately)."""
        self._conn.execute(
            """UPDATE sessions
               SET category_id = ?, description = ?, mode = ?, status = ?, source = ?,
                   start_at = ?, end_at = ?, planned_duration_s = ?, updated_at = ?
               WHERE id = ?""",
            (
                session.category_id,
                session.description,
                str(session.mode),
                str(session.status),
                str(session.source),
                to_db(session.start_at),
                to_db(session.end_at),
                session.planned_duration_s,
                to_db(now_utc()),
                session.id,
            ),
        )

    def get(self, session_id: int) -> Session | None:
        row = self._conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
        return self._load([row])[0] if row else None

    def delete(self, session_id: int) -> None:
        self._conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))

    def list_running(self) -> list[Session]:
        rows = self._conn.execute(
            "SELECT * FROM sessions WHERE status = 'running' ORDER BY start_at"
        ).fetchall()
        return self._load(rows)

    def get_running(self) -> Session | None:
        running = self.list_running()
        return running[-1] if running else None

    def overlapping(
        self, start: datetime, end: datetime, exclude_id: int | None = None
    ) -> list[Session]:
        """Sessions that overlap the interval [start, end). Running ones count as open-ended."""
        rows = self._conn.execute(
            """SELECT * FROM sessions
               WHERE start_at < ? AND (end_at IS NULL OR end_at > ?) AND id IS NOT ?
               ORDER BY start_at""",
            (to_db(end), to_db(start), exclude_id),
        ).fetchall()
        return self._load(rows)

    def heartbeat(self, session_id: int, at: datetime) -> None:
        """Record that the app was still alive while this session was running."""
        self._conn.execute(
            "UPDATE sessions SET last_heartbeat_at = ? WHERE id = ?", (to_db(at), session_id)
        )

    def finish(self, session_id: int, end_at: datetime, status: SessionStatus) -> None:
        """End a session: close any open pause and set end time and status."""
        with transaction(self._conn):
            self._close_open_pause(session_id, end_at)
            self._conn.execute(
                "UPDATE sessions SET end_at = MAX(start_at, ?), status = ?, updated_at = ? WHERE id = ?",
                (to_db(end_at), str(status), to_db(now_utc()), session_id),
            )

    def start_pause(self, session_id: int, at: datetime) -> None:
        self._conn.execute(
            "INSERT INTO pauses (session_id, start_at) VALUES (?, ?)", (session_id, to_db(at))
        )

    def end_pause(self, session_id: int, at: datetime) -> None:
        self._close_open_pause(session_id, at)

    def _close_open_pause(self, session_id: int, at: datetime) -> None:
        self._conn.execute(
            "UPDATE pauses SET end_at = MAX(start_at, ?) WHERE session_id = ? AND end_at IS NULL",
            (to_db(at), session_id),
        )


# --------------------------------------------------------------------- goals


class GoalRepository:
    """Standing goals and their daily check marks."""

    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn

    @staticmethod
    def _from_row(row: sqlite3.Row) -> Goal:
        return Goal(
            id=row["id"],
            uuid=row["uuid"],
            title=row["title"],
            kind=GoalKind(row["kind"]),
            category_id=row["category_id"],
            target_minutes=row["target_minutes"],
            active_from=day_from_db(row["active_from"]),
            archived_at=day_from_db(row["archived_at"]),
            sort_order=row["sort_order"],
        )

    def list(self, include_archived: bool = True) -> list[Goal]:
        sql = "SELECT * FROM goals"
        if not include_archived:
            sql += " WHERE archived_at IS NULL"
        sql += " ORDER BY sort_order, id"
        return [self._from_row(r) for r in self._conn.execute(sql)]

    def get(self, goal_id: int) -> Goal | None:
        row = self._conn.execute("SELECT * FROM goals WHERE id = ?", (goal_id,)).fetchone()
        return self._from_row(row) if row else None

    def add(self, goal: Goal) -> int:
        next_order = self._conn.execute(
            "SELECT COALESCE(MAX(sort_order), -1) + 1 FROM goals"
        ).fetchone()[0]
        cur = self._conn.execute(
            """INSERT INTO goals (uuid, title, kind, category_id, target_minutes,
                                  active_from, archived_at, sort_order, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                goal.uuid or new_uuid(),
                goal.title.strip(),
                str(goal.kind),
                goal.category_id,
                goal.target_minutes,
                day_to_db(goal.active_from),
                day_to_db(goal.archived_at),
                next_order,
                to_db(now_utc()),
            ),
        )
        return cur.lastrowid

    def update(self, goal: Goal) -> None:
        self._conn.execute(
            """UPDATE goals SET title = ?, kind = ?, category_id = ?, target_minutes = ?,
                                active_from = ?, archived_at = ?, sort_order = ?
               WHERE id = ?""",
            (
                goal.title.strip(),
                str(goal.kind),
                goal.category_id,
                goal.target_minutes,
                day_to_db(goal.active_from),
                day_to_db(goal.archived_at),
                goal.sort_order,
                goal.id,
            ),
        )

    def delete(self, goal_id: int) -> None:
        self._conn.execute("DELETE FROM goals WHERE id = ?", (goal_id,))

    def set_checked(self, goal_id: int, day: date, checked: bool) -> None:
        """Tick or untick a check goal for a day."""
        if checked:
            self._conn.execute(
                "INSERT OR IGNORE INTO goal_checks (goal_id, day, checked_at) VALUES (?, ?, ?)",
                (goal_id, day_to_db(day), to_db(now_utc())),
            )
        else:
            self._conn.execute(
                "DELETE FROM goal_checks WHERE goal_id = ? AND day = ?", (goal_id, day_to_db(day))
            )

    def checks_between(self, first: date, last: date) -> set[tuple[int, date]]:
        """All (goal_id, day) check marks between two days (inclusive)."""
        rows = self._conn.execute(
            "SELECT goal_id, day FROM goal_checks WHERE day BETWEEN ? AND ?",
            (day_to_db(first), day_to_db(last)),
        )
        return {(r["goal_id"], day_from_db(r["day"])) for r in rows}


# --------------------------------------------------------------- daily tasks


class DailyTaskRepository:
    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn

    @staticmethod
    def _from_row(row: sqlite3.Row) -> DailyTask:
        return DailyTask(
            id=row["id"],
            day=day_from_db(row["day"]),
            title=row["title"],
            is_done=bool(row["is_done"]),
            sort_order=row["sort_order"],
        )

    def for_day(self, day: date) -> list[DailyTask]:
        rows = self._conn.execute(
            "SELECT * FROM daily_tasks WHERE day = ? ORDER BY sort_order, id", (day_to_db(day),)
        )
        return [self._from_row(r) for r in rows]

    def add(self, day: date, title: str) -> int:
        next_order = self._conn.execute(
            "SELECT COALESCE(MAX(sort_order), -1) + 1 FROM daily_tasks WHERE day = ?",
            (day_to_db(day),),
        ).fetchone()[0]
        cur = self._conn.execute(
            "INSERT INTO daily_tasks (day, title, sort_order, created_at) VALUES (?, ?, ?, ?)",
            (day_to_db(day), title.strip(), next_order, to_db(now_utc())),
        )
        return cur.lastrowid

    def set_done(self, task_id: int, done: bool) -> None:
        self._conn.execute(
            "UPDATE daily_tasks SET is_done = ?, done_at = ? WHERE id = ?",
            (int(done), to_db(now_utc()) if done else None, task_id),
        )

    def delete(self, task_id: int) -> None:
        self._conn.execute("DELETE FROM daily_tasks WHERE id = ?", (task_id,))


# ----------------------------------------------------------- long-term goals


class LongTermGoalRepository:
    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn

    @staticmethod
    def _from_row(row: sqlite3.Row) -> LongTermGoal:
        return LongTermGoal(
            id=row["id"],
            uuid=row["uuid"],
            title=row["title"],
            deadline=day_from_db(row["deadline"]),
            progress_percent=row["progress_percent"],
            notes=row["notes"],
            archived_at=day_from_db(row["archived_at"]),
        )

    def list(self, include_archived: bool = False) -> list[LongTermGoal]:
        sql = "SELECT * FROM long_term_goals"
        if not include_archived:
            sql += " WHERE archived_at IS NULL"
        # Goals without a deadline go last.
        sql += " ORDER BY deadline IS NULL, deadline, id"
        return [self._from_row(r) for r in self._conn.execute(sql)]

    def get(self, goal_id: int) -> LongTermGoal | None:
        row = self._conn.execute(
            "SELECT * FROM long_term_goals WHERE id = ?", (goal_id,)
        ).fetchone()
        return self._from_row(row) if row else None

    def add(self, goal: LongTermGoal) -> int:
        cur = self._conn.execute(
            """INSERT INTO long_term_goals
               (uuid, title, deadline, progress_percent, notes, created_at, archived_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                goal.uuid or new_uuid(),
                goal.title.strip(),
                day_to_db(goal.deadline),
                goal.progress_percent,
                goal.notes,
                to_db(now_utc()),
                day_to_db(goal.archived_at),
            ),
        )
        return cur.lastrowid

    def update(self, goal: LongTermGoal) -> None:
        self._conn.execute(
            """UPDATE long_term_goals
               SET title = ?, deadline = ?, progress_percent = ?, notes = ?, archived_at = ?
               WHERE id = ?""",
            (
                goal.title.strip(),
                day_to_db(goal.deadline),
                goal.progress_percent,
                goal.notes,
                day_to_db(goal.archived_at),
                goal.id,
            ),
        )

    def set_progress(self, goal_id: int, percent: int) -> None:
        percent = max(0, min(100, int(percent)))
        self._conn.execute(
            "UPDATE long_term_goals SET progress_percent = ? WHERE id = ?", (percent, goal_id)
        )

    def delete(self, goal_id: int) -> None:
        self._conn.execute("DELETE FROM long_term_goals WHERE id = ?", (goal_id,))


# --------------------------------------------------------- score adjustments


class ScoreAdjustmentRepository:
    """Bonus and penalty points (Trestací mode will write here in output 3)."""

    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn

    def add(self, day: date, points: float, reason: str, session_id: int | None = None) -> int:
        cur = self._conn.execute(
            """INSERT INTO score_adjustments (day, session_id, points, reason, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (day_to_db(day), session_id, points, reason, to_db(now_utc())),
        )
        return cur.lastrowid

    def between(self, first: date, last: date) -> list[ScoreAdjustment]:
        rows = self._conn.execute(
            "SELECT * FROM score_adjustments WHERE day BETWEEN ? AND ? ORDER BY id",
            (day_to_db(first), day_to_db(last)),
        )
        return [
            ScoreAdjustment(
                id=r["id"],
                day=day_from_db(r["day"]),
                points=r["points"],
                reason=r["reason"],
                session_id=r["session_id"],
            )
            for r in rows
        ]


# ------------------------------------------------------------------ settings


class SettingsRepository:
    """Simple key/value settings. Missing keys fall back to DEFAULTS."""

    DEFAULTS: dict[str, Any] = {
        "streak_threshold": 60,  # minimal daily score that keeps the streak
        "heartbeat_interval_s": 30,
        # Prepared for output 3 (Trestací mode + camera):
        "save_violation_snapshots": False,
        "camera_check_min_minutes": 5,
        "camera_check_max_minutes": 20,
    }

    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn

    def get(self, key: str) -> Any:
        row = self._conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        if row is None:
            return self.DEFAULTS.get(key)
        return json.loads(row["value"])

    def set(self, key: str, value: Any) -> None:
        self._conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, json.dumps(value)),
        )
