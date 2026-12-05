"""Render every screen of DAPPP to PNG files (light and dark mode).

Used for the UI redesign: the windows are drawn straight into images with
QWidget.grab(), so nothing has to appear on screen and no screen-recording
permission is needed. A throw-away database with demo data is used, the real
data in ~/Library/Application Support/DAPPP is never touched.

    .venv/bin/python tools/screenshots.py design/round-1
    .venv/bin/python tools/screenshots.py design/empty --empty
    .venv/bin/python tools/screenshots.py design/small --small
"""

from __future__ import annotations

import argparse
import os
import random
import sys
import tempfile
from datetime import datetime, time, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QEvent, QSize, Qt  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402
from PySide6.QtWidgets import QApplication, QWidget  # noqa: E402

PHONE = QSize(390, 844)
SMALL = QSize(375, 667)


def seed(controller, rich: bool = True) -> None:
    """Fill the database with ~4 months of believable demo data."""
    from dappp.core.models import Goal, GoalKind, LongTermGoal

    db = controller.db
    today = controller.today()
    school, projects, work, distraction = db.categories.list()
    if not rich:
        return

    db.goals.add(Goal(None, "Math practice", GoalKind.TIME, today - timedelta(days=120), school.id, 30))
    db.goals.add(Goal(None, "Side project", GoalKind.TIME, today - timedelta(days=120), projects.id, 45))
    db.goals.add(Goal(None, "Read 20 pages", GoalKind.CHECK, today - timedelta(days=120)))
    db.goals.add(Goal(None, "No phone before 9:00", GoalKind.CHECK, today - timedelta(days=60)))

    db.long_term_goals.add(LongTermGoal(None, "Finish the DAPPP project", today + timedelta(days=48), 65))
    db.long_term_goals.add(LongTermGoal(None, "Pass the driving test", today + timedelta(days=12), 30))
    db.long_term_goals.add(LongTermGoal(None, "Read 12 books this year", None, 80))

    first_task = db.daily_tasks.add(today, "Send the report to Mr. Šic")
    db.daily_tasks.add(today, "Buy a new notebook")
    db.daily_tasks.set_done(first_task, True)

    rng = random.Random(7)
    descriptions = {
        school.id: ["Homework", "Math practice", "Physics notes", "English essay"],
        projects.id: ["DAPPP UI", "Heatmap", "Database layer", "Tests"],
        work.id: ["Café shift", "Tutoring"],
        distraction.id: ["YouTube", "Instagram", ""],
    }
    for back in range(120, -1, -1):
        day = today - timedelta(days=back)
        if back > 0 and rng.random() < 0.18:
            continue  # some days without data
        hour = 8
        blocks = rng.randint(2, 5) if back else 3
        for _ in range(blocks):
            category = rng.choices([school, projects, work, distraction], [5, 4, 1, 2])[0]
            minutes = rng.choice([25, 30, 45, 50, 60, 90])
            start = datetime.combine(day, time(hour, rng.choice([0, 10, 20, 30]))).astimezone()
            end = start + timedelta(minutes=minutes)
            if end > controller.sessions.now():
                break
            controller.sessions.add_entry(category.id, start, end, rng.choice(descriptions[category.id]))
            hour = end.hour + 1
        goals = db.goals.list()
        for goal in goals:
            if goal.kind == GoalKind.CHECK and rng.random() < 0.6:
                db.goals.set_checked(goal.id, day, True)


def seed_long(controller) -> None:
    from dappp.core.models import LongTermGoal

    today = controller.today()
    db = controller.db
    db.daily_tasks.add(today, "Prepare the final presentation slides for the STP project and send them to the consultant")
    db.long_term_goals.add(LongTermGoal(None, "Learn enough Japanese to order food and ask for directions in Tokyo",
                                        today - timedelta(days=3), 45))
    school = db.categories.list()[0]
    now = controller.sessions.now()
    controller.sessions.add_entry(school.id, now - timedelta(days=1, hours=3), now - timedelta(days=1, hours=2),
                                  "Rewriting the database layer so that migrations can run on older SQLite versions")


def save_on_wallpaper(widget: QWidget, path: Path) -> None:
    """Translucent panels: composite onto a desktop-like gradient with a menu bar strip."""
    from PySide6.QtCore import QPointF
    from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPixmap
    from dappp.ui import theme

    for _ in range(2):
        QApplication.processEvents()
        widget._fit()
    ratio = 2.0
    margin = 56
    size = widget.size()
    canvas = QPixmap(int((size.width() + 2 * margin) * ratio), int((size.height() + 2 * margin + 24) * ratio))
    canvas.setDevicePixelRatio(ratio)
    painter = QPainter(canvas)
    gradient = QLinearGradient(QPointF(0, 0), QPointF(canvas.width() / ratio, canvas.height() / ratio))
    dark = theme.is_dark_mode()
    gradient.setColorAt(0, QColor("#1B2A4A" if dark else "#9DB8E8"))
    gradient.setColorAt(1, QColor("#3B1F3F" if dark else "#E8C7D9"))
    painter.fillRect(canvas.rect(), gradient)
    painter.fillRect(0, 0, canvas.width(), 24, QColor(0, 0, 0, 90) if dark else QColor(255, 255, 255, 150))
    pixmap = widget.grab()
    painter.drawPixmap(margin, margin + 24, pixmap)
    painter.end()
    canvas.save(str(path))


def grab(widget: QWidget, size: QSize | None, path: Path) -> None:
    if size is not None:
        widget.resize(size)
    elif widget.testAttribute(Qt.WidgetAttribute.WA_Resized):
        pass  # the window chose its own size
    else:
        widget.adjustSize()
        hint = widget.sizeHint().expandedTo(widget.minimumSizeHint())
        widget.resize(widget.size().expandedTo(hint))
    widget.ensurePolished()
    if widget.layout():
        widget.layout().activate()
    QApplication.processEvents()
    if widget.property("island"):
        save_on_wallpaper(widget, path)
        return
    widget.grab().save(str(path))
    body = getattr(widget, "screen_body", None) or (widget.centralWidget() if hasattr(widget, "centralWidget") else None)
    content = getattr(body, "content", None)
    if content is not None and content.height() > body.scroll.viewport().height() + 4:
        # Whole scrollable page, so nothing below the fold is missed.
        from PySide6.QtGui import QPixmap
        from dappp.ui import theme

        ratio = widget.devicePixelRatioF()
        full = QPixmap(content.size() * ratio)
        full.setDevicePixelRatio(ratio)
        full.fill(theme.color("background"))
        content.render(full)
        full.save(str(path).replace(".png", "-full.png"))


def screens(controller, main_size: QSize):
    """(name, factory, size) for every screen. Factories build a fresh widget."""
    from dappp.app.main_window import MainWindow
    from dappp.ui.day_detail_dialog import DayDetailDialog
    from dappp.ui.entries_window import EntriesWindow
    from dappp.ui.entry_dialog import EntryDialog
    from dappp.ui.goals_window import GoalDialog, GoalsWindow, LongTermGoalDialog
    from dappp.ui.history_window import HistoryWindow
    from dappp.ui.settings_window import SettingsWindow

    today = controller.today()
    yesterday = today - timedelta(days=1)

    def goals_tab(index):
        def make():
            window = GoalsWindow(controller)
            if hasattr(window, "show_page"):
                window.show_page(index)
            else:
                from PySide6.QtWidgets import QTabWidget

                window.findChild(QTabWidget).setCurrentIndex(index)
            return window
        return make

    def running_main():
        controller.start_session()
        return MainWindow(controller)

    def category_sheet():
        from dappp.ui.settings_window import CategorySheet

        categories = controller.categories(include_archived=True)
        return CategorySheet(controller, categories[0], categories)

    def progress_sheet():
        from dappp.ui.long_term_goals_widget import ProgressSheet

        from dappp.core.models import LongTermGoal

        goals = controller.db.long_term_goals.list()
        return ProgressSheet(goals[0] if goals else LongTermGoal(None, "Example goal"))

    def island(page: int, running: bool = False):
        from dappp.ui.island import Island

        if running:
            controller.pending_description = "Physics homework"
            controller.start_session()
        nothing = lambda: None  # noqa: E731
        panel = Island(controller, nothing, nothing, nothing, nothing, nothing, nothing)
        panel.show_page(page)
        return panel

    def first_goal():
        goals = controller.db.goals.list()
        return GoalDialog(controller, goals[0] if goals else None)

    return [
        ("01-main", lambda: MainWindow(controller), main_size),
        ("02-main-running", running_main, main_size),
        ("03-history", lambda: HistoryWindow(controller, lambda d: None), None),
        ("04-day-detail", lambda: DayDetailDialog(controller, yesterday, open_entries=lambda d: None), None),
        ("05-entries", lambda: _entries(EntriesWindow(controller), yesterday), None),
        ("06-entry-dialog", lambda: EntryDialog(controller, yesterday), None),
        ("07-goals-standing", goals_tab(0), None),
        ("08-goals-longterm", goals_tab(1), None),
        ("09-goal-dialog", first_goal, None),
        ("10-longterm-dialog", lambda: LongTermGoalDialog(controller), None),
        ("11-settings", lambda: SettingsWindow(controller), None),
        ("12-category-sheet", category_sheet, None),
        ("13-progress-sheet", progress_sheet, None),
        ("20-island", lambda: island(0), None),
        ("21-island-running", lambda: island(0, running=True), None),
    ]


def _entries(window, day):
    window.set_day(day)
    return window


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--empty", action="store_true", help="fresh database without demo data")
    parser.add_argument("--small", action="store_true", help="main window at 375x667")
    parser.add_argument("--long", action="store_true", help="add very long titles to test wrapping")
    parser.add_argument("--only", default="", help="comma separated screen names (prefix match)")
    args = parser.parse_args()

    tmp = tempfile.mkdtemp(prefix="dappp-shots-")
    os.environ["DAPPP_DB"] = str(Path(tmp) / "demo.db")

    qt_app = QApplication.instance() or QApplication(sys.argv)
    from dappp.app import application

    application.choose_style(qt_app)
    if hasattr(application, "apply_theme"):
        application.apply_theme(qt_app)

    from dappp.app.controller import AppController
    from dappp.data.database import Database, default_db_path

    out: Path = args.out if args.out.is_absolute() else ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    only = [s for s in args.only.split(",") if s]

    for scheme_name, scheme in (("light", Qt.ColorScheme.Light), ("dark", Qt.ColorScheme.Dark)):
        QGuiApplication.styleHints().setColorScheme(scheme)
        QApplication.processEvents()
        db_file = Path(tmp) / f"{scheme_name}.db"
        db = Database(db_file)
        controller = AppController(db)
        seed(controller, rich=not args.empty)
        if args.long:
            seed_long(controller)
        size = SMALL if args.small else PHONE
        for name, factory, wanted in screens(controller, size):
            if only and not any(name.startswith(o) for o in only):
                continue
            widget = factory()
            grab(widget, wanted, out / f"{name}-{scheme_name}.png")
            if hasattr(widget, "allow_close"):
                widget.allow_close = True
            widget.close()
            widget.deleteLater()
            if controller.is_running():
                controller.stop_session()
            QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            QApplication.processEvents()
        controller.shutdown()
        db.close()
    print(f"saved to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
