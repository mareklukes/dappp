"""Tests for the timer logic, crash recovery and manual entries."""

from datetime import date, timedelta

import pytest

from dappp.core.models import SessionMode, SessionSource, SessionStatus
from dappp.core.session_service import SessionError, SessionService
from dappp.core.timeutils import day_start_utc

DAY = date(2026, 12, 1)


class FakeClock:
    """A clock we can move forward by hand."""

    def __init__(self):
        self.now = day_start_utc(DAY) + timedelta(hours=9)

    def __call__(self):
        return self.now

    def advance(self, minutes):
        self.now += timedelta(minutes=minutes)


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def service(db, clock):
    return SessionService(db, clock=clock)


@pytest.fixture
def school_id(db):
    return db.categories.list()[0].id


def test_start_pause_resume_stop(service, clock, school_id):
    service.start(school_id, "Math homework")
    clock.advance(20)
    service.pause()
    assert service.current().is_paused
    clock.advance(10)  # paused time does not count
    assert service.elapsed_seconds() == 20 * 60
    service.resume()
    clock.advance(5)
    session = service.stop()

    assert session.status == SessionStatus.COMPLETED
    assert session.source == SessionSource.TIMER
    assert session.active_seconds(clock()) == 25 * 60
    assert service.current() is None


def test_only_one_session_at_a_time(service, school_id):
    service.start(school_id)
    with pytest.raises(SessionError):
        service.start(school_id)


def test_stop_without_session(service):
    with pytest.raises(SessionError):
        service.stop()


def test_trestaci_cannot_stop_early(service, clock, school_id):
    service.start(school_id, mode=SessionMode.TRESTACI, planned_duration_s=3600)
    clock.advance(30)
    with pytest.raises(SessionError):
        service.stop()
    clock.advance(30)
    assert service.stop().status == SessionStatus.COMPLETED


def test_trestaci_needs_duration(service, school_id):
    with pytest.raises(SessionError):
        service.start(school_id, mode=SessionMode.TRESTACI)


def test_recovery_closes_normal_session_at_last_heartbeat(service, clock, school_id):
    service.start(school_id)
    clock.advance(10)
    service.heartbeat()
    heartbeat_time = clock()
    clock.advance(120)  # app was dead for 2 hours

    recovered = service.recover_after_crash()
    assert len(recovered) == 1
    assert recovered[0].new_status == SessionStatus.COMPLETED
    assert recovered[0].session.end_at == heartbeat_time
    assert service.current() is None


def test_recovery_fails_trestaci_session(service, clock, school_id):
    service.start(school_id, mode=SessionMode.TRESTACI, planned_duration_s=3600)
    clock.advance(5)
    service.heartbeat()
    recovered = service.recover_after_crash()
    assert recovered[0].new_status == SessionStatus.FAILED


def test_recovery_closes_open_pause(service, clock, school_id):
    service.start(school_id)
    clock.advance(10)
    service.heartbeat()
    clock.advance(1)
    service.pause()  # pause starts after the last heartbeat
    recovered = service.recover_after_crash()[0].session
    assert not recovered.is_paused
    assert recovered.active_seconds(clock()) == 10 * 60


def test_add_and_edit_manual_entry(service, clock, school_id, db):
    start = clock() - timedelta(hours=3)
    entry_id = service.add_entry(school_id, start, start + timedelta(hours=1), "Reading")
    entry = db.sessions.get(entry_id)
    assert entry.source == SessionSource.MANUAL
    assert entry.status == SessionStatus.COMPLETED

    work_id = db.categories.list()[2].id
    service.update_entry(entry_id, work_id, start, start + timedelta(minutes=30), "Changed")
    entry = db.sessions.get(entry_id)
    assert entry.category_id == work_id
    assert entry.active_seconds(clock()) == 30 * 60


def test_invalid_entries(service, clock, school_id):
    now = clock()
    with pytest.raises(SessionError):
        service.add_entry(school_id, now - timedelta(hours=1), now - timedelta(hours=2))
    with pytest.raises(SessionError):
        service.add_entry(school_id, now, now + timedelta(hours=1))  # future
    with pytest.raises(SessionError):
        service.add_entry(school_id, now - timedelta(hours=30), now)  # too long


def test_overlap_detection(service, clock, school_id):
    now = clock()
    first = service.add_entry(school_id, now - timedelta(hours=2), now - timedelta(hours=1))
    overlaps = service.overlapping_entries(now - timedelta(minutes=90), now - timedelta(minutes=30))
    assert [s.id for s in overlaps] == [first]
    assert service.overlapping_entries(
        now - timedelta(minutes=90), now - timedelta(minutes=30), exclude_id=first
    ) == []


def test_cannot_delete_running_session(service, school_id):
    session = service.start(school_id)
    with pytest.raises(SessionError):
        service.delete_entry(session.id)
