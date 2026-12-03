"""End-to-end tests: sessions + goals in the database -> daily score."""

from datetime import date, timedelta

import pytest

from dappp.core.models import Goal, GoalKind, Pause, Session, SessionStatus
from dappp.core.summary import SummaryService
from dappp.core.timeutils import day_start_utc, split_by_local_day

DAY = date(2026, 12, 1)


def at(hour, minute=0, day=DAY):
    return day_start_utc(day) + timedelta(hours=hour, minutes=minute)


def add_session(db, category_name, start, end, pauses=()):
    category = next(c for c in db.categories.list() if c.name == category_name)
    return db.sessions.add(
        Session(None, category.id, start, end, status=SessionStatus.COMPLETED, pauses=list(pauses))
    )


@pytest.fixture
def service(db):
    return SummaryService(db, clock=lambda: at(23, 59, DAY + timedelta(days=5)))


def test_split_by_local_day_over_midnight():
    parts = split_by_local_day(at(23, 30), at(0, 30, DAY + timedelta(days=1)))
    assert parts == {DAY: 1800, DAY + timedelta(days=1): 1800}


def test_empty_day(service):
    summary = service.summary(DAY)
    assert summary.score is None
    assert summary.total_seconds == 0


def test_score_from_sessions_and_goals(db, service):
    school = db.categories.list()[0]
    add_session(db, "School", at(9), at(10))  # 60 min productive
    add_session(db, "Distraction", at(10), at(10, 30))  # 30 min unproductive
    add_session(db, "Work", at(11), at(12), pauses=[Pause(None, None, at(11), at(11, 30))])  # 30 min

    db.goals.add(Goal(None, "Math 45 min", GoalKind.TIME, DAY, school.id, 45))  # done (60 >= 45)
    db.goals.add(Goal(None, "School 2 h", GoalKind.TIME, DAY, school.id, 120))  # not done
    check_id = db.goals.add(Goal(None, "Read", GoalKind.CHECK, DAY))
    db.goals.set_checked(check_id, DAY, True)  # done

    summary = service.summary(DAY)
    assert summary.total_seconds == 120 * 60
    assert summary.productive_seconds == 90 * 60
    assert summary.goals_done == 2
    # 0.7 * 75 % + 0.3 * 66.7 % = 72.5
    assert summary.score.total == pytest.approx(0.7 * 75 + 0.3 * (2 / 3 * 100))


def test_goal_created_later_does_not_change_old_days(db, service):
    add_session(db, "School", at(9), at(10))
    db.goals.add(Goal(None, "Read", GoalKind.CHECK, active_from=DAY + timedelta(days=1)))
    assert service.summary(DAY).score.total == pytest.approx(100)


def test_adjustments_are_added(db, service):
    add_session(db, "School", at(9), at(10))
    db.adjustments.add(DAY, 20, "Trestaci bonus")
    assert service.summary(DAY).score.total == pytest.approx(120)


def test_streak_uses_threshold_from_settings(db, service):
    for offset in range(3):
        day = DAY - timedelta(days=offset)
        add_session(db, "School", at(9, day=day), at(10, day=day))
    assert service.streak(today=DAY) == 3
    db.settings.set("streak_threshold", 101)
    assert service.streak(today=DAY) == 0
