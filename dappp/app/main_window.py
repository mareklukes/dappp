"""The compact main window of the app (the "Today" screen)."""

from __future__ import annotations

from datetime import date, timedelta

from PySide6.QtCore import Qt
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QHBoxLayout,
    QMainWindow,
    QVBoxLayout,
    QWidget,
)

from dappp import APP_NAME
from dappp.app.controller import AppController
from dappp.ui import theme
from dappp.ui.components import Card, Icon, Screen, Section, TabBarButton, button, hairline
from dappp.ui.day_detail_dialog import DayDetailDialog
from dappp.ui.entries_window import EntriesWindow
from dappp.ui.goals_window import GoalsWindow
from dappp.ui.heatmap_widget import HeatmapLegend, HeatmapWidget
from dappp.ui.history_window import HistoryWindow
from dappp.ui.long_term_goals_widget import LongTermGoalsWidget
from dappp.ui.settings_window import SettingsWindow
from dappp.ui.timer_widget import TimerWidget
from dappp.ui.today_goals_widget import TodayGoalsWidget

HEATMAP_DAYS = 30
M = theme.MARGIN


class StatsCard(Card):
    """Today's score and the streak, side by side."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.score_label = theme.text_label("–", "title1")
        self.score_caption = theme.text_label("of 100", "footnote", "secondary")
        self.streak_label = theme.text_label("0", "title1")
        self.streak_unit = theme.text_label("days", "footnote", "secondary")
        self.streak_hint = theme.text_label("", "footnote", "secondary")
        self.flame = Icon("flame", "orange", 20, 2.0)

        def column(title: str, value_row: QHBoxLayout, hint: QWidget) -> QVBoxLayout:
            box = QVBoxLayout()
            box.setSpacing(2)
            box.addWidget(theme.text_label(title, "subhead", "secondary"))
            box.addLayout(value_row)
            box.addWidget(hint)
            return box

        score_row = QHBoxLayout()
        score_row.setSpacing(6)
        score_row.addWidget(self.score_label, 0, Qt.AlignmentFlag.AlignBaseline)
        score_row.addWidget(self.score_caption, 0, Qt.AlignmentFlag.AlignBaseline)
        score_row.addStretch()
        streak_row = QHBoxLayout()
        streak_row.setSpacing(6)
        streak_row.addWidget(self.flame, 0, Qt.AlignmentFlag.AlignVCenter)
        streak_row.addWidget(self.streak_label, 0, Qt.AlignmentFlag.AlignBaseline)
        streak_row.addWidget(self.streak_unit, 0, Qt.AlignmentFlag.AlignBaseline)
        streak_row.addStretch()

        divider = hairline(vertical=True)

        row = QHBoxLayout()
        row.setSpacing(M)
        self.score_hint = theme.text_label("", "footnote", "secondary")
        row.addLayout(column("Score", score_row, self.score_hint), 1)
        row.addWidget(divider)
        row.addLayout(column("Streak", streak_row, self.streak_hint), 1)
        self.add_padded(row, (M, 14, M, 14))


class MainWindow(QMainWindow):
    def __init__(self, controller: AppController):
        super().__init__()
        self.controller = controller
        self.allow_close = False  # set to True when the app really quits
        self._windows: dict[str, QWidget] = {}

        self.setWindowTitle(APP_NAME)
        self.resize(theme.WINDOW_WIDTH, 844)
        self.setMinimumWidth(360)

        self.screen_body = Screen("Today", theme.long_date(controller.today()))

        # --- summary
        self.stats = StatsCard()
        self.score_label = self.stats.score_label
        self.streak_label = self.stats.streak_label
        self.streak_hint = self.stats.streak_hint

        # --- main parts
        self.timer_widget = TimerWidget(controller)
        self.heatmap = HeatmapWidget(cell_size=30, gap=6, layout="calendar")
        self.heatmap.day_clicked.connect(self.open_day_detail)
        self.today_goals = TodayGoalsWidget(controller)
        self.long_term_goals = LongTermGoalsWidget(controller)

        see_all = button("See All", "header")
        see_all.clicked.connect(self.open_history)
        heatmap_section = Section(f"Last {HEATMAP_DAYS} days", trailing=see_all)
        heatmap_box = QVBoxLayout()
        heatmap_box.setSpacing(12)
        heatmap_box.addWidget(self.heatmap)
        heatmap_box.addWidget(HeatmapLegend())
        heatmap_section.card.add_padded(heatmap_box, (M, 12, M, 14))

        timer_section = Section(card=self.timer_widget)

        body = self.screen_body
        body.add(self.stats)
        body.add(timer_section)
        body.add(heatmap_section)
        body.add(self.today_goals)
        body.add(self.long_term_goals)
        body.finish()

        # --- tab bar with the other windows
        body.show_bottom_bar()
        body.bottom_layout.setContentsMargins(4, 0, 4, 0)
        body.bottom_layout.setSpacing(0)
        for text, icon, handler in (
            ("History", "calendar", self.open_history),
            ("Entries", "list", self.open_entries),
            ("Goals", "target", self.open_goals),
            ("Settings", "gear", self.open_settings),
        ):
            body.bottom_layout.addWidget(TabBarButton(text, icon, handler))

        self.setCentralWidget(body)

        controller.data_changed.connect(self.refresh)
        self.refresh()

    # ------------------------------------------------------------ refresh

    def refresh(self) -> None:
        today = self.controller.today()
        self.screen_body.set_title("Today", theme.long_date(today))
        first = today - timedelta(days=HEATMAP_DAYS - 1)
        summaries = self.controller.summaries.summaries(first, today)
        scores = {d: (s.score.total if s.score else None) for d, s in summaries.items()}
        self.heatmap.set_data(first, today, scores)

        today_summary = summaries[today]
        self.score_label.setText(theme.format_score(scores[today]))
        self.stats.score_caption.setVisible(scores[today] is not None)
        self.score_label.setToolTip(
            "\n".join(today_summary.score.explanation) if today_summary.score else "No data today yet"
        )

        goals = today_summary.goals
        if scores[today] is None:
            hint = "start the timer to score"
        elif goals:
            hint = f"{today_summary.goals_done} of {len(goals)} goals done"
        else:
            hint = "no standing goals"
        self.stats.score_hint.setText(hint)

        streak = self.controller.summaries.streak(today)
        self.streak_label.setText(str(streak))
        self.stats.streak_unit.setText("day" if streak == 1 else "days")
        self.stats.flame.set_icon("flame", "orange" if streak else "tertiary")
        threshold = self.controller.db.settings.get("streak_threshold")
        self.streak_hint.setText(f"score {threshold}+ each day")

        self.today_goals.update_from(today_summary)
        self.long_term_goals.refresh()

    # ------------------------------------------------------------ windows

    def _show(self, key: str, factory) -> QWidget:
        """Open a secondary window (only one instance of each)."""
        window = self._windows.get(key)
        if window is None:
            window = factory()
            self._windows[key] = window
        window.show()
        window.raise_()
        window.activateWindow()
        return window

    def open_history(self) -> None:
        self._show("history", lambda: HistoryWindow(self.controller, self.open_day_detail))

    def open_entries(self, day: date | None = None) -> None:
        window = self._show("entries", lambda: EntriesWindow(self.controller))
        if isinstance(day, date):
            window.set_day(day)

    def open_goals(self) -> None:
        self._show("goals", lambda: GoalsWindow(self.controller))

    def open_settings(self) -> None:
        self._show("settings", lambda: SettingsWindow(self.controller))

    def open_day_detail(self, day: date) -> None:
        # The main window is the Qt parent, which keeps the dialog alive while it is open.
        dialog = DayDetailDialog(self.controller, day, open_entries=self.open_entries, parent=self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()

    def show_and_raise(self) -> None:
        self.show()
        self.setWindowState(self.windowState() & ~Qt.WindowState.WindowMinimized)
        self.raise_()
        self.activateWindow()

    # ------------------------------------------------------------- close

    def closeEvent(self, event: QCloseEvent) -> None:
        """Closing the window only hides it; the app keeps running in the tray."""
        if self.allow_close:
            event.accept()
        else:
            event.ignore()
            self.hide()
