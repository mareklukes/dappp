"""Timer logic and manual entries.

`SessionService` knows the rules for sessions:
- only one session can run at a time,
- a session can be paused and resumed (pauses are stored as records),
- while running, the app writes a "heartbeat" so a crash can be detected,
- a Trestaci mode session cannot be stopped before its planned end (rule prepared for output 3).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Callable

from dappp.core.models import (
    Session,
    SessionMode,
    SessionSource,
    SessionStatus,
)
from dappp.core.timeutils import now_utc
from dappp.data.database import Database

MAX_ENTRY_LENGTH = timedelta(hours=24)


class SessionError(Exception):
    """Raised when an action breaks a session rule. The message is shown to the user."""


@dataclass(frozen=True)
class RecoveredSession:
    """A session that was still 'running' when the app started (the app crashed or was killed)."""

    session: Session
    new_status: SessionStatus


class SessionService:
    def __init__(self, db: Database, clock: Callable[[], datetime] = now_utc):
        self._db = db
        self._clock = clock

    def now(self) -> datetime:
        """Current time according to the service's clock (a fake clock in tests)."""
        return self._clock()

    # ----------------------------------------------------------- timer

    def current(self) -> Session | None:
        """The running session, or None."""
        return self._db.sessions.get_running()

    def start(
        self,
        category_id: int,
        description: str = "",
        mode: SessionMode = SessionMode.NORMAL,
        planned_duration_s: int | None = None,
    ) -> Session:
        """Start a new timer session."""
        if self.current() is not None:
            raise SessionError("A session is already running.")
        if mode == SessionMode.TRESTACI and not planned_duration_s:
            raise SessionError("Trestací mode needs a planned duration.")
        now = self._clock()
        session_id = self._db.sessions.add(
            Session(
                id=None,
                category_id=category_id,
                start_at=now,
                description=description.strip(),
                mode=mode,
                status=SessionStatus.RUNNING,
                source=SessionSource.TIMER,
                planned_duration_s=planned_duration_s,
                last_heartbeat_at=now,
            )
        )
        return self._db.sessions.get(session_id)

    def pause(self) -> None:
        session = self._require_running()
        if not session.is_paused:
            self._db.sessions.start_pause(session.id, self._clock())

    def resume(self) -> None:
        session = self._require_running()
        if session.is_paused:
            self._db.sessions.end_pause(session.id, self._clock())

    def can_stop(self, session: Session) -> bool:
        """Normal sessions can stop any time, Trestaci only after the planned time."""
        if session.mode == SessionMode.NORMAL:
            return True
        elapsed = (self._clock() - session.start_at).total_seconds()
        return elapsed >= (session.planned_duration_s or 0)

    def stop(self) -> Session:
        """Finish the running session."""
        session = self._require_running()
        if not self.can_stop(session):
            raise SessionError("A Trestací mode session cannot be stopped before its planned end.")
        self._db.sessions.finish(session.id, self._clock(), SessionStatus.COMPLETED)
        return self._db.sessions.get(session.id)

    def update_current(self, category_id: int, description: str) -> None:
        """Change category or description of the running session."""
        session = self.current()
        if session is None:
            return
        session.category_id = category_id
        session.description = description.strip()
        self._db.sessions.update(session)

    def elapsed_seconds(self) -> float:
        """Active time of the running session (pauses excluded)."""
        session = self.current()
        return session.active_seconds(self._clock()) if session else 0.0

    def heartbeat(self) -> None:
        """Called regularly while the app runs, see `recover_after_crash`."""
        session = self.current()
        if session is not None:
            self._db.sessions.heartbeat(session.id, self._clock())

    def recover_after_crash(self) -> list[RecoveredSession]:
        """Close sessions left 'running' by a previous run of the app.

        The session ends at its last heartbeat (the last moment we know the app was alive).
        - normal mode    -> completed, the tracked time is kept
        - Trestaci mode  -> failed (output 3 will also subtract points here)
        """
        recovered = []
        for session in self._db.sessions.list_running():
            end = session.last_heartbeat_at or session.start_at
            if session.mode == SessionMode.TRESTACI:
                status = SessionStatus.FAILED
            else:
                status = SessionStatus.COMPLETED
            self._db.sessions.finish(session.id, end, status)
            recovered.append(RecoveredSession(self._db.sessions.get(session.id), status))
        return recovered

    # -------------------------------------------------- manual entries

    def validate_entry(self, start: datetime, end: datetime) -> None:
        """Check the time range of a manual entry."""
        if end <= start:
            raise SessionError("The end must be after the start.")
        if end > self._clock() + timedelta(minutes=1):
            raise SessionError("An entry cannot end in the future.")
        if end - start > MAX_ENTRY_LENGTH:
            raise SessionError("An entry can be at most 24 hours long.")

    def overlapping_entries(
        self, start: datetime, end: datetime, exclude_id: int | None = None
    ) -> list[Session]:
        """Other sessions that overlap the given range (used to warn the user)."""
        return self._db.sessions.overlapping(start, end, exclude_id)

    def add_entry(
        self, category_id: int, start: datetime, end: datetime, description: str = ""
    ) -> int:
        """Add a finished session after the fact."""
        self.validate_entry(start, end)
        return self._db.sessions.add(
            Session(
                id=None,
                category_id=category_id,
                start_at=start,
                end_at=end,
                description=description.strip(),
                status=SessionStatus.COMPLETED,
                source=SessionSource.MANUAL,
            )
        )

    def update_entry(
        self, session_id: int, category_id: int, start: datetime, end: datetime, description: str
    ) -> None:
        """Edit a finished session. Editing marks it as manual (manual data wins)."""
        session = self._db.sessions.get(session_id)
        if session is None:
            raise SessionError("This entry no longer exists.")
        if session.is_running:
            raise SessionError("Stop the running session before editing it.")
        self.validate_entry(start, end)
        session.category_id = category_id
        session.start_at = start
        session.end_at = end
        session.description = description.strip()
        session.source = SessionSource.MANUAL
        self._db.sessions.update(session)

    def delete_entry(self, session_id: int) -> None:
        session = self._db.sessions.get(session_id)
        if session is not None and session.is_running:
            raise SessionError("Stop the running session before deleting it.")
        self._db.sessions.delete(session_id)

    # ----------------------------------------------------------- helpers

    def _require_running(self) -> Session:
        session = self.current()
        if session is None:
            raise SessionError("No session is running.")
        return session
