"""Application start-up: creates the database, controller, main window and tray icon."""

from __future__ import annotations

import sys

from PySide6.QtCore import QEvent, QObject, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox, QSystemTrayIcon

from dappp import APP_NAME, __version__
from dappp.app.controller import AppController
from dappp.app.main_window import MainWindow
from dappp.app.tray import TrayIcon, windows_icon
from dappp.core.models import SessionStatus
from dappp.core.timeutils import format_duration
from dappp.data.database import Database, default_db_path
from dappp.ui.island import Island


class QuitEventFilter(QObject):
    """Notices the application-wide Quit event (Cmd+Q, Quit from the Dock, log out)."""

    def __init__(self, on_quit):
        super().__init__()
        self._on_quit = on_quit

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.Quit:
            self._on_quit()
        return False  # let Qt continue with the normal handling


class DapppApp:
    """Owns all long-living objects of the running app."""

    def __init__(self, qt_app: QApplication):
        self.qt_app = qt_app
        self._quit_filter = QuitEventFilter(self._allow_window_close)
        self.db = Database(default_db_path())
        self.controller = AppController(self.db)
        recovered = self.controller.sessions.recover_after_crash()

        self.window = MainWindow(self.controller)
        self.tray: TrayIcon | None = None
        self.island: Island | None = None
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = TrayIcon(self.controller, self.window.show_and_raise, self.quit)
            w = self.window
            self.island = Island(self.controller, w.show_and_raise, w.open_history, w.open_entries,
                                 w.open_goals, w.open_settings, self.quit)
            self.tray.set_island(self.island)
            self.tray.show()
        else:
            # Without a tray there would be no way back to a hidden window.
            self.window.allow_close = True
            qt_app.setQuitOnLastWindowClosed(True)

        qt_app.aboutToQuit.connect(self._on_about_to_quit)
        # Cmd+Q / "Quit" in the Dock sends a Quit event and closes all windows first.
        # Let the main window really close in that case (normally it only hides).
        qt_app.installEventFilter(self._quit_filter)
        if self.island is not None:
            # The island is the main way in: drop it out of the menu bar once the icon has a position.
            QTimer.singleShot(600, self.tray.show_island)
        else:
            self.window.show()
        if recovered:
            self._report_recovered(recovered)

    def _report_recovered(self, recovered) -> None:
        lines = []
        for item in recovered:
            seconds = item.session.active_seconds(item.session.end_at)
            if item.new_status == SessionStatus.FAILED:
                lines.append(f"A Trestací mode session was interrupted and marked as failed.")
            else:
                lines.append(
                    f"A session was still running when the app closed. "
                    f"It was saved up to the last known moment ({format_duration(seconds)})."
                )
        QMessageBox.information(self.window, APP_NAME, "\n".join(lines))

    def _allow_window_close(self) -> None:
        self.window.allow_close = True

    def quit(self) -> None:
        """Quit from the tray menu. A running normal session is stopped first."""
        session = self.controller.sessions.current()
        if session is not None:
            if not self.controller.sessions.can_stop(session):
                QMessageBox.warning(None, APP_NAME, "Trestací mode is running. The app cannot be closed now.")
                return
            answer = QMessageBox.question(
                None, APP_NAME, "A session is running. Stop it and quit?"
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
            self.controller.stop_session()
        self.window.allow_close = True
        self.qt_app.quit()

    def _on_about_to_quit(self) -> None:
        # A normal session still running (e.g. after Cmd+Q) is finished and saved.
        session = self.controller.sessions.current()
        if session is not None and self.controller.sessions.can_stop(session):
            self.controller.sessions.stop()
        self.controller.shutdown()
        if self.tray:
            self.tray.hide()
        self.db.close()


def choose_style(qt_app: QApplication) -> None:
    """Fusion style + the app's own iOS-like theme (same look on macOS and Windows)."""
    from dappp.ui.style import apply_theme

    apply_theme(qt_app)


def run() -> int:
    qt_app = QApplication(sys.argv)
    choose_style(qt_app)
    qt_app.setApplicationName(APP_NAME)
    qt_app.setApplicationDisplayName(APP_NAME)
    qt_app.setApplicationVersion(__version__)
    qt_app.setWindowIcon(windows_icon("running"))
    # Closing the window must not end the app - it keeps running in the tray.
    qt_app.setQuitOnLastWindowClosed(False)

    app = DapppApp(qt_app)  # noqa: F841 (keeps everything alive)
    return qt_app.exec()
