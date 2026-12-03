"""Opening the SQLite database and wiring up the repositories."""

from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path

from dappp.data.migrations import apply_migrations
from dappp.data.repositories import (
    CategoryRepository,
    DailyTaskRepository,
    GoalRepository,
    LongTermGoalRepository,
    ScoreAdjustmentRepository,
    SessionRepository,
    SettingsRepository,
)

DB_FILE_NAME = "dappp.db"


def default_data_dir() -> Path:
    """Folder for app data. Everything stays on this computer.

    macOS:   ~/Library/Application Support/DAPPP
    Windows: %APPDATA%/DAPPP
    Linux:   ~/.local/share/dappp
    """
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "DAPPP"
    if sys.platform.startswith("win"):
        return Path(os.environ.get("APPDATA", Path.home())) / "DAPPP"
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "dappp"


def default_db_path() -> Path:
    """Database path. Can be overridden with the DAPPP_DB environment variable."""
    override = os.environ.get("DAPPP_DB")
    if override:
        return Path(override)
    return default_data_dir() / DB_FILE_NAME


def connect(path: str | Path) -> sqlite3.Connection:
    """Open a connection in autocommit mode with foreign keys enabled."""
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


class Database:
    """Open database with all repositories as attributes.

    Usage:
        db = Database("dappp.db")
        db.categories.list()
    """

    def __init__(self, path: str | Path = ":memory:"):
        self.path = path
        self.conn = connect(path)
        self.schema_version = apply_migrations(self.conn)

        self.categories = CategoryRepository(self.conn)
        self.sessions = SessionRepository(self.conn)
        self.goals = GoalRepository(self.conn)
        self.daily_tasks = DailyTaskRepository(self.conn)
        self.long_term_goals = LongTermGoalRepository(self.conn)
        self.adjustments = ScoreAdjustmentRepository(self.conn)
        self.settings = SettingsRepository(self.conn)

    def close(self) -> None:
        self.conn.close()
