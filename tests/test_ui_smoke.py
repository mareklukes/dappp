"""Smoke test: build every window without a screen and click through the main flows.

It does not check how things look, only that nothing crashes.
"""

import os
from datetime import timedelta

import pytest

# "minimal" = no real windows on screen ("offscreen" crashes in some Windows builds of Qt).
os.environ.setdefault("QT_QPA_PLATFORM", "minimal")

QtWidgets = pytest.importorskip("PySide6.QtWidgets")

from dappp.app.controller import AppController  # noqa: E402
from dappp.app.main_window import MainWindow  # noqa: E402
from dappp.app.tray import TrayIcon, mac_menu_bar_icon, windows_icon  # noqa: E402
from dappp.core.models import Goal, GoalKind, LongTermGoal  # noqa: E402


@pytest.fixture(scope="module")
def qt_app():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    yield app


@pytest.fixture
def controller(qt_app, db):
    return AppController(db)


def test_main_window_and_all_windows(controller, qt_app):
    db = controller.db
    today = controller.today()
    school = db.categories.list()[0]
    db.goals.add(Goal(None, "Math", GoalKind.TIME, today, school.id, 10))
    db.goals.add(Goal(None, "Read", GoalKind.CHECK, today))
    db.long_term_goals.add(LongTermGoal(None, "Finish DAPPP", today + timedelta(days=30), 40))
    db.daily_tasks.add(today, "Buy notebook")
    now = controller.sessions.now()
    controller.sessions.add_entry(school.id, now - timedelta(hours=2), now - timedelta(hours=1), "Homework")

    window = MainWindow(controller)
    window.show()
    qt_app.processEvents()
    assert window.score_label.text() != "–"

    # Timer flow through the controller (same calls as the buttons).
    controller.start_session()
    controller.toggle_pause()
    controller.toggle_pause()
    controller.stop_session()

    window.open_history()
    window.open_entries(today)
    window.open_goals()
    window.open_settings()
    window.open_day_detail(today)
    qt_app.processEvents()

    for widget in window._windows.values():
        widget.close()
    window.allow_close = True
    window.close()


def test_app_start_and_quit_saves_running_session(qt_app, tmp_path, monkeypatch):
    from dappp.app.application import DapppApp
    from dappp.data.database import Database

    db_path = tmp_path / "app.db"
    monkeypatch.setenv("DAPPP_DB", str(db_path))
    app = DapppApp(qt_app)
    app.controller.start_session()
    app._allow_window_close()
    app._on_about_to_quit()  # what Qt calls on Cmd+Q
    app.window.close()

    db = Database(db_path)
    assert db.sessions.list_running() == []
    db.close()


def test_tray_icons_render(controller):
    assert not windows_icon("idle").isNull()
    assert not mac_menu_bar_icon("running", "25:13").isNull()
    tray = TrayIcon(controller, lambda: None, lambda: None)
    tray.refresh()
    assert "Not running" in tray.toolTip()
