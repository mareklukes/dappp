"""AppController connects the Qt user interface with the logic in `core`.

All windows share one controller. When data changes, the controller emits
`data_changed` and every open window refreshes itself.
"""

from __future__ import annotations

from datetime import date

from PySide6.QtCore import QObject, QTimer, Signal

from dappp.core.models import Category
from dappp.core.session_service import SessionService
from dappp.core.summary import SummaryService
from dappp.core.timeutils import local_today
from dappp.data.database import Database


class AppController(QObject):
    data_changed = Signal()  # something in the database changed -> refresh views
    session_changed = Signal()  # timer started / paused / resumed / stopped
    tick = Signal()  # every second (for the running clock)

    def __init__(self, db: Database, parent: QObject | None = None):
        super().__init__(parent)
        self.db = db
        self.sessions = SessionService(db)
        self.summaries = SummaryService(db)

        # Category and description chosen in the timer widget, so the tray
        # menu can start a session with the same values.
        self.selected_category_id: int | None = None
        self.pending_description: str = ""

        self._today = local_today()

        self._tick_timer = QTimer(self)
        self._tick_timer.timeout.connect(self.tick.emit)
        self._tick_timer.start(1000)

        self._heartbeat_timer = QTimer(self)
        self._heartbeat_timer.timeout.connect(self._on_heartbeat)
        self._heartbeat_timer.start(int(db.settings.get("heartbeat_interval_s")) * 1000)

    # ------------------------------------------------------------ queries

    def today(self) -> date:
        return local_today()

    def categories(self, include_archived: bool = False) -> list[Category]:
        return self.db.categories.list(include_archived=include_archived)

    def category_map(self) -> dict[int, Category]:
        return {c.id: c for c in self.categories(include_archived=True)}

    def is_running(self) -> bool:
        return self.sessions.current() is not None

    def is_paused(self) -> bool:
        session = self.sessions.current()
        return bool(session and session.is_paused)

    # ------------------------------------------------------------ actions

    def notify_changed(self) -> None:
        """Call after any change made directly through `db`."""
        self.data_changed.emit()

    def start_session(self) -> None:
        category_id = self.selected_category_id
        if category_id is None:
            categories = self.categories()
            if not categories:
                return
            category_id = categories[0].id
        self.sessions.start(category_id, self.pending_description)
        self._session_changed()

    def toggle_pause(self) -> None:
        if self.is_paused():
            self.sessions.resume()
        else:
            self.sessions.pause()
        self._session_changed()

    def stop_session(self) -> None:
        self.sessions.stop()
        self._session_changed()

    def update_running_session(self, category_id: int, description: str) -> None:
        if self.is_running():
            self.sessions.update_current(category_id, description)
            self.data_changed.emit()

    def shutdown(self) -> None:
        """Write a last heartbeat before the app quits."""
        self.sessions.heartbeat()

    # ------------------------------------------------------------ internal

    def _session_changed(self) -> None:
        self.session_changed.emit()
        self.data_changed.emit()

    def _on_heartbeat(self) -> None:
        running = self.is_running()
        if running:
            self.sessions.heartbeat()
        new_day = local_today() != self._today
        self._today = local_today()
        # Refresh live numbers (today's score, time goals) while the timer runs,
        # and once after midnight.
        if running or new_day:
            self.data_changed.emit()
