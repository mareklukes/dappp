"""Application start-up: creates the database, controller, main window and tray icon."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication, QMessageBox, QStyleFactory, QSystemTrayIcon

from dappp import APP_NAME, __version__
from dappp.app.controller import AppController
from dappp.app.main_window import MainWindow
from dappp.app.tray import TrayIcon, windows_icon
from dappp.core.models import SessionStatus
from dappp.core.timeutils import format_duration
from dappp.data.database import Database, default_db_path


class DapppApp:
    """Owns all long-living objects of the running app."""

    def __init__(self, qt_app: QApplication):
        self.qt_app = qt_app
        self.db = Database(default_db_path())
        self.controller = AppController(self.db)
        recovered = self.controller.sessions.recover_after_crash()

        self.window = MainWindow(self.controller)
        self.tray: TrayIcon | None = None
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = TrayIcon(self.controller, self.window.show_and_raise, self.quit)
            self.tray.show()
        else:
            # Without a tray there would be no way back to a hidden window.
            self.window.allow_close = True
            qt_app.setQuitOnLastWindowClosed(True)

        qt_app.aboutToQuit.connect(self._on_about_to_quit)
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
        self.controller.shutdown()
        if self.tray:
            self.tray.hide()
        self.db.close()


def choose_style(qt_app: QApplication) -> None:
    """Use the native style on macOS; on other systems pick a modern style with dark mode support."""
    if sys.platform == "darwin":
        return
    available = [name.lower() for name in QStyleFactory.keys()]
    for wanted in ("windows11", "fusion"):
        # setStyle returns None when the style cannot be created on this system.
        if wanted in available and qt_app.setStyle(wanted) is not None:
            return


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
