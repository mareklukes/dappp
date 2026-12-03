"""The small compact main window of the app."""

from __future__ import annotations

from datetime import date, timedelta

from PySide6.QtCore import Qt
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from dappp import APP_NAME
from dappp.app.controller import AppController
from dappp.ui import theme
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


def separator() -> QFrame:
    line = QFrame()
    line.setFrameShape(QFrame.Shape.HLine)
    line.setFrameShadow(QFrame.Shadow.Sunken)
    return line


class MainWindow(QMainWindow):
    def __init__(self, controller: AppController):
        super().__init__()
        self.controller = controller
        self.allow_close = False  # set to True when the app really quits
        self._windows: dict[str, QWidget] = {}

        self.setWindowTitle(APP_NAME)
        self.resize(400, 760)

        # --- header: today's score and streak
        self.score_label = QLabel("–")
        self.score_label.setFont(theme.scaled_font(self.font(), 2.4, bold=True))
        self.streak_label = QLabel("")
        self.streak_label.setFont(theme.scaled_font(self.font(), 1.4, bold=True))
        self.streak_hint = theme.muted_label("")
        header = QGridLayout()
        header.addWidget(theme.muted_label("Today's score"), 0, 0)
        header.addWidget(self.score_label, 1, 0)
        header.addWidget(theme.muted_label("Streak"), 0, 1, Qt.AlignmentFlag.AlignRight)
        header.addWidget(self.streak_label, 1, 1, Qt.AlignmentFlag.AlignRight)
        header.addWidget(self.streak_hint, 2, 1, Qt.AlignmentFlag.AlignRight)

        # --- main parts
        self.timer_widget = TimerWidget(controller)
        self.heatmap = HeatmapWidget(cell_size=18, gap=4)
        self.heatmap.day_clicked.connect(self.open_day_detail)
        self.today_goals = TodayGoalsWidget(controller)
        self.long_term_goals = LongTermGoalsWidget(controller)

        heatmap_box = QVBoxLayout()
        heatmap_box.addWidget(theme.section_title(f"Last {HEATMAP_DAYS} days"))
        heatmap_row = QHBoxLayout()
        heatmap_row.addWidget(self.heatmap)
        heatmap_row.addStretch()
        heatmap_box.addLayout(heatmap_row)
        heatmap_box.addWidget(HeatmapLegend())

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(14, 12, 14, 12)
        content_layout.setSpacing(10)
        content_layout.addLayout(header)
        content_layout.addWidget(self.timer_widget)
        content_layout.addWidget(separator())
        content_layout.addLayout(heatmap_box)
        content_layout.addWidget(separator())
        content_layout.addWidget(self.today_goals)
        content_layout.addWidget(separator())
        content_layout.addWidget(self.long_term_goals)
        content_layout.addStretch()

        scroll = QScrollArea()
        scroll.setWidget(content)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        # --- bottom bar with the other windows
        buttons = QHBoxLayout()
        buttons.setContentsMargins(10, 6, 10, 10)
        for text, handler in (
            ("History", self.open_history),
            ("Entries", self.open_entries),
            ("Goals", self.open_goals),
            ("Settings", self.open_settings),
        ):
            button = QPushButton(text)
            button.clicked.connect(handler)
            buttons.addWidget(button)

        central = QWidget()
        central_layout = QVBoxLayout(central)
        central_layout.setContentsMargins(0, 0, 0, 0)
        central_layout.setSpacing(0)
        central_layout.addWidget(scroll, 1)
        central_layout.addWidget(separator())
        central_layout.addLayout(buttons)
        self.setCentralWidget(central)

        controller.data_changed.connect(self.refresh)
        self.refresh()

    # ------------------------------------------------------------ refresh

    def refresh(self) -> None:
        today = self.controller.today()
        first = today - timedelta(days=HEATMAP_DAYS - 1)
        summaries = self.controller.summaries.summaries(first, today)
        scores = {d: (s.score.total if s.score else None) for d, s in summaries.items()}
        self.heatmap.set_data(first, today, scores)

        today_summary = summaries[today]
        self.score_label.setText(theme.format_score(scores[today]))
        self.score_label.setToolTip("\n".join(today_summary.score.explanation) if today_summary.score else "No data today yet")

        streak = self.controller.summaries.streak(today)
        self.streak_label.setText(f"🔥 {streak} {'day' if streak == 1 else 'days'}")
        threshold = self.controller.db.settings.get("streak_threshold")
        self.streak_hint.setText(f"days with score ≥ {threshold}")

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
