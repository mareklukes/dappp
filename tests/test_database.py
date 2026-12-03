"""Tests for the database layer: migrations and repositories."""

import sqlite3
from datetime import date, timedelta

import pytest

from dappp.core.models import (
    Goal,
    GoalKind,
    LongTermGoal,
    Pause,
    Session,
    SessionMode,
    SessionSource,
    SessionStatus,
)
from dappp.core.timeutils import day_start_utc
from dappp.data import migrations
from dappp.data.database import Database


DAY = date(2026, 12, 1)


def at(hour: int, minute: int = 0, day: date = DAY):
    """Local time on DAY as aware UTC datetime."""
    return day_start_utc(day) + timedelta(hours=hour, minutes=minute)


# ---------------------------------------------------------------- migrations


def test_new_database_has_latest_version(db):
    assert db.schema_version == migrations.LATEST_VERSION
    assert migrations.current_version(db.conn) == migrations.LATEST_VERSION


def test_all_tables_exist(db):
    tables = {r[0] for r in db.conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    expected = {
        "categories", "sessions", "pauses", "goals", "goal_checks", "daily_tasks",
        "long_term_goals", "score_adjustments", "settings", "app_category_rules",
        "activity_samples", "camera_checks", "violations",
    }
    assert expected <= tables


def test_reopening_keeps_data(tmp_path):
    path = tmp_path / "test.db"
    first = Database(path)
    first.categories.add("Reading", "#123456")
    first.close()

    second = Database(path)  # migrations must not run again or delete data
    names = [c.name for c in second.categories.list()]
    second.close()
    assert "Reading" in names


def test_new_migration_is_applied_without_data_loss(tmp_path, monkeypatch):
    path = tmp_path / "test.db"
    Database(path).close()

    extra = migrations.Migration(2, "Add test table", "CREATE TABLE demo (id INTEGER PRIMARY KEY);")
    monkeypatch.setattr(migrations, "MIGRATIONS", migrations.MIGRATIONS + [extra])
    monkeypatch.setattr(migrations, "LATEST_VERSION", 2)

    db = Database(path)
    assert db.schema_version == 2
    assert len(db.categories.list()) == 4  # seeded data still there
    db.close()


def test_failed_migration_is_rolled_back(tmp_path, monkeypatch):
    path = tmp_path / "test.db"
    Database(path).close()

    broken = migrations.Migration(2, "Broken", "CREATE TABLE ok_table (id INTEGER); THIS IS NOT SQL;")
    monkeypatch.setattr(migrations, "MIGRATIONS", migrations.MIGRATIONS + [broken])
    monkeypatch.setattr(migrations, "LATEST_VERSION", 2)

    with pytest.raises(sqlite3.Error):
        Database(path)

    conn = sqlite3.connect(path)
    assert migrations.current_version(conn) == 1
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "ok_table" not in tables
    conn.close()


# ---------------------------------------------------------------- categories


def test_default_categories(db):
    categories = db.categories.list()
    assert [c.name for c in categories] == ["School", "Projects", "Work", "Distraction"]
    distraction = categories[-1]
    assert distraction.is_productive is False


def test_category_names_are_unique(db):
    with pytest.raises(sqlite3.IntegrityError):
        db.categories.add("school", "#000000")  # case-insensitive


def test_archived_category_is_hidden_but_kept(db):
    work = db.categories.list()[2]
    work.is_archived = True
    db.categories.update(work)
    assert "Work" not in [c.name for c in db.categories.list()]
    assert "Work" in [c.name for c in db.categories.list(include_archived=True)]


# ------------------------------------------------------------------ sessions


def make_session(db, start, end, **kwargs):
    school = db.categories.list()[0]
    session = Session(
        id=None,
        category_id=school.id,
        start_at=start,
        end_at=end,
        status=SessionStatus.COMPLETED if end else SessionStatus.RUNNING,
        **kwargs,
    )
    return db.sessions.add(session)


def test_session_round_trip(db):
    sid = make_session(
        db, at(9), at(10), description="Homework", source=SessionSource.MANUAL,
        pauses=[Pause(None, None, at(9, 20), at(9, 30))],
    )
    loaded = db.sessions.get(sid)
    assert loaded.description == "Homework"
    assert loaded.mode == SessionMode.NORMAL
    assert loaded.source == SessionSource.MANUAL
    assert loaded.start_at == at(9)
    assert len(loaded.pauses) == 1
    assert loaded.uuid  # generated automatically
    assert loaded.active_seconds(at(12)) == 50 * 60


def test_mode_must_be_valid(db):
    with pytest.raises(sqlite3.IntegrityError):
        db.conn.execute(
            "INSERT INTO sessions (uuid, category_id, mode, start_at, created_at, updated_at) "
            "VALUES ('x', 1, 'party', '2026-01-01', '2026-01-01', '2026-01-01')"
        )


def test_overlapping(db):
    make_session(db, at(9), at(10))
    make_session(db, at(11), at(12))
    found = db.sessions.overlapping(at(9, 30), at(11, 15))
    assert len(found) == 2
    assert db.sessions.overlapping(at(10), at(11)) == []


def test_pause_and_finish(db):
    sid = make_session(db, at(9), None)
    db.sessions.start_pause(sid, at(9, 10))
    assert db.sessions.get(sid).is_paused
    db.sessions.finish(sid, at(9, 40), SessionStatus.COMPLETED)
    session = db.sessions.get(sid)
    assert not session.is_paused  # open pause was closed
    assert session.status == SessionStatus.COMPLETED
    assert session.active_seconds(at(23)) == 10 * 60


def test_delete_session_deletes_pauses(db):
    sid = make_session(db, at(9), at(10), pauses=[Pause(None, None, at(9, 5), at(9, 6))])
    db.sessions.delete(sid)
    assert db.conn.execute("SELECT COUNT(*) FROM pauses").fetchone()[0] == 0


# --------------------------------------------------------------------- goals


def test_goal_checks(db):
    gid = db.goals.add(Goal(None, "Read 10 pages", GoalKind.CHECK, active_from=DAY))
    db.goals.set_checked(gid, DAY, True)
    db.goals.set_checked(gid, DAY, True)  # twice is fine
    assert db.goals.checks_between(DAY, DAY) == {(gid, DAY)}
    db.goals.set_checked(gid, DAY, False)
    assert db.goals.checks_between(DAY, DAY) == set()


def test_time_goal_needs_category_and_target(db):
    with pytest.raises(sqlite3.IntegrityError):
        db.goals.add(Goal(None, "Math", GoalKind.TIME, active_from=DAY))


def test_daily_tasks(db):
    tid = db.daily_tasks.add(DAY, "Buy a notebook")
    db.daily_tasks.add(DAY + timedelta(days=1), "Other day")
    db.daily_tasks.set_done(tid, True)
    tasks = db.daily_tasks.for_day(DAY)
    assert [(t.title, t.is_done) for t in tasks] == [("Buy a notebook", True)]


def test_long_term_goal_progress_is_clamped(db):
    gid = db.long_term_goals.add(LongTermGoal(None, "Finish DAPPP", deadline=date(2027, 5, 1)))
    db.long_term_goals.set_progress(gid, 150)
    assert db.long_term_goals.get(gid).progress_percent == 100


def test_settings_defaults_and_override(db):
    assert db.settings.get("streak_threshold") == 60
    db.settings.set("streak_threshold", 75)
    assert db.settings.get("streak_threshold") == 75
    assert db.settings.get("save_violation_snapshots") is False


def test_adjustments(db):
    db.adjustments.add(DAY, 10, "Trestaci mode completed")
    db.adjustments.add(DAY, -5, "Camera violation")
    assert sum(a.points for a in db.adjustments.between(DAY, DAY)) == 5
