"""Database schema and migrations.

The schema version is stored in SQLite's built-in `PRAGMA user_version`.
Every migration has a number. On start-up the app runs all migrations with a
number higher than the stored version, each one inside a transaction, so
adding a new table later never deletes existing data.

To change the schema: append a new `Migration(2, ...)` to `MIGRATIONS`.
Never edit a migration that has already been released.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class Migration:
    version: int
    description: str
    sql: str


SCHEMA_V1 = """
-- Categories of time (School, Work, Distraction, ...)
CREATE TABLE categories (
    id            INTEGER PRIMARY KEY,
    name          TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    color         TEXT    NOT NULL,
    is_productive INTEGER NOT NULL DEFAULT 1,
    is_archived   INTEGER NOT NULL DEFAULT 0,
    sort_order    INTEGER NOT NULL DEFAULT 0
);

-- Tracked work sessions (timer, manual entries, later automatic tracking)
CREATE TABLE sessions (
    id                 INTEGER PRIMARY KEY,
    uuid               TEXT    NOT NULL UNIQUE,
    category_id        INTEGER NOT NULL REFERENCES categories(id),
    description        TEXT    NOT NULL DEFAULT '',
    mode               TEXT    NOT NULL DEFAULT 'normal'
                       CHECK (mode IN ('normal', 'trestaci')),
    status             TEXT    NOT NULL DEFAULT 'running'
                       CHECK (status IN ('running', 'completed', 'failed')),
    source             TEXT    NOT NULL DEFAULT 'timer'
                       CHECK (source IN ('timer', 'manual', 'auto')),
    start_at           TEXT    NOT NULL,
    end_at             TEXT,
    planned_duration_s INTEGER,
    last_heartbeat_at  TEXT,
    created_at         TEXT    NOT NULL,
    updated_at         TEXT    NOT NULL,
    CHECK (end_at IS NULL OR end_at >= start_at)
);
CREATE INDEX idx_sessions_start  ON sessions(start_at);
CREATE INDEX idx_sessions_status ON sessions(status);

-- Pauses inside a session (both modes)
CREATE TABLE pauses (
    id         INTEGER PRIMARY KEY,
    session_id INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    start_at   TEXT    NOT NULL,
    end_at     TEXT
);
CREATE INDEX idx_pauses_session ON pauses(session_id);

-- Standing goals: time goal (auto) or check goal (manual)
CREATE TABLE goals (
    id             INTEGER PRIMARY KEY,
    uuid           TEXT    NOT NULL UNIQUE,
    title          TEXT    NOT NULL,
    kind           TEXT    NOT NULL CHECK (kind IN ('time', 'check')),
    category_id    INTEGER REFERENCES categories(id),
    target_minutes INTEGER,
    active_from    TEXT    NOT NULL,
    archived_at    TEXT,
    sort_order     INTEGER NOT NULL DEFAULT 0,
    created_at     TEXT    NOT NULL,
    CHECK (kind = 'check' OR (category_id IS NOT NULL AND target_minutes > 0))
);

-- A check goal ticked off on a given day
CREATE TABLE goal_checks (
    goal_id    INTEGER NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
    day        TEXT    NOT NULL,
    checked_at TEXT    NOT NULL,
    PRIMARY KEY (goal_id, day)
);

-- One-off tasks for a single day (short-term goals)
CREATE TABLE daily_tasks (
    id         INTEGER PRIMARY KEY,
    day        TEXT    NOT NULL,
    title      TEXT    NOT NULL,
    is_done    INTEGER NOT NULL DEFAULT 0,
    done_at    TEXT,
    sort_order INTEGER NOT NULL DEFAULT 0,
    created_at TEXT    NOT NULL
);
CREATE INDEX idx_daily_tasks_day ON daily_tasks(day);

-- Long-term goals with deadline and manual progress
CREATE TABLE long_term_goals (
    id               INTEGER PRIMARY KEY,
    uuid             TEXT    NOT NULL UNIQUE,
    title            TEXT    NOT NULL,
    deadline         TEXT,
    progress_percent INTEGER NOT NULL DEFAULT 0
                     CHECK (progress_percent BETWEEN 0 AND 100),
    notes            TEXT    NOT NULL DEFAULT '',
    created_at       TEXT    NOT NULL,
    archived_at      TEXT
);

-- Bonus (+) and penalty (-) points added to a day's score
CREATE TABLE score_adjustments (
    id         INTEGER PRIMARY KEY,
    day        TEXT    NOT NULL,
    session_id INTEGER REFERENCES sessions(id) ON DELETE SET NULL,
    points     REAL    NOT NULL,
    reason     TEXT    NOT NULL,
    created_at TEXT    NOT NULL
);
CREATE INDEX idx_score_adjustments_day ON score_adjustments(day);

-- Key/value settings, values stored as JSON
CREATE TABLE settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

-- ===== Prepared for later outputs (empty for now) =====

-- Output 2: which application belongs to which category
CREATE TABLE app_category_rules (
    id                INTEGER PRIMARY KEY,
    platform          TEXT    NOT NULL CHECK (platform IN ('macos', 'windows')),
    app_id            TEXT    NOT NULL,          -- bundle id / exe name
    app_name          TEXT    NOT NULL,
    category_id       INTEGER NOT NULL REFERENCES categories(id) ON DELETE CASCADE,
    block_in_trestaci INTEGER NOT NULL DEFAULT 0,
    UNIQUE (platform, app_id)
);

-- Output 2: raw log of the active application
CREATE TABLE activity_samples (
    id       INTEGER PRIMARY KEY,
    app_id   TEXT NOT NULL,
    app_name TEXT NOT NULL,
    start_at TEXT NOT NULL,
    end_at   TEXT
);
CREATE INDEX idx_activity_samples_start ON activity_samples(start_at);

-- Output 3: random camera checks during Trestací mode
CREATE TABLE camera_checks (
    id            INTEGER PRIMARY KEY,
    session_id    INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    checked_at    TEXT    NOT NULL,
    result        TEXT    NOT NULL
                  CHECK (result IN ('present', 'absent', 'not_looking', 'error')),
    confidence    REAL,
    snapshot_path TEXT    -- only when saving snapshots is enabled
);

-- Output 3: violations (1st = warning, 2nd+ = stronger reaction + penalty)
CREATE TABLE violations (
    id              INTEGER PRIMARY KEY,
    session_id      INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    camera_check_id INTEGER REFERENCES camera_checks(id) ON DELETE SET NULL,
    occurred_at     TEXT    NOT NULL,
    kind            TEXT    NOT NULL
                    CHECK (kind IN ('camera_absent', 'camera_not_looking',
                                    'blocked_app', 'forced_quit')),
    ordinal         INTEGER NOT NULL,
    reaction        TEXT    NOT NULL CHECK (reaction IN ('warning', 'flash')),
    penalty_points  REAL    NOT NULL DEFAULT 0
);

-- Default categories
INSERT INTO categories (name, color, is_productive, sort_order) VALUES
    ('School',      '#4C8BF5', 1, 0),
    ('Projects',    '#9B59B6', 1, 1),
    ('Work',        '#2EAD6B', 1, 2),
    ('Distraction', '#E5534B', 0, 3);
"""


MIGRATIONS: list[Migration] = [
    Migration(1, "Initial schema", SCHEMA_V1),
]

LATEST_VERSION = MIGRATIONS[-1].version


def current_version(conn: sqlite3.Connection) -> int:
    """Schema version stored in the database file (0 = empty database)."""
    return conn.execute("PRAGMA user_version").fetchone()[0]


def apply_migrations(conn: sqlite3.Connection) -> int:
    """Run all migrations that are newer than the database. Returns the new version."""
    version = current_version(conn)
    if version > LATEST_VERSION:
        raise RuntimeError(
            f"Database version {version} is newer than this app ({LATEST_VERSION})."
        )
    for migration in MIGRATIONS:
        if migration.version <= version:
            continue
        script = (
            "BEGIN;\n"
            + migration.sql
            + f"\nPRAGMA user_version = {migration.version};\nCOMMIT;"
        )
        try:
            conn.executescript(script)
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        version = migration.version
    return version
