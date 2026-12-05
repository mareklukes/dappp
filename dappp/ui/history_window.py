"""History window: heatmap for a longer period (30 / 90 / 365 days) and its statistics."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Callable

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QFrame, QHBoxLayout, QScrollArea, QVBoxLayout, QWidget

from dappp.app.controller import AppController
from dappp.core.timeutils import format_duration
from dappp.ui import theme
from dappp.ui.components import Row, Screen, Section, SegmentedControl
from dappp.ui.heatmap_widget import HeatmapLegend, HeatmapWidget

PERIODS = [("30 Days", 30), ("90 Days", 90), ("Year", 365)]
M = theme.MARGIN


class HistoryWindow(QWidget):
    def __init__(self, controller: AppController, open_day: Callable[[date], None]):
        super().__init__()
        self.controller = controller
        self.setWindowTitle("History – DAPPP")
        self.resize(theme.WINDOW_WIDTH, 780)

        self.screen_body = Screen("History")
        self.period_control = SegmentedControl([label for label, _ in PERIODS], current=1)
        self.period_control.current_changed.connect(lambda _i: self.refresh())

        self.heatmap = HeatmapWidget(cell_size=17, gap=4, layout="github")
        self.heatmap.day_clicked.connect(open_day)
        holder = QWidget()
        holder_layout = QHBoxLayout(holder)
        holder_layout.setContentsMargins(0, 0, 0, 0)
        holder_layout.addStretch()
        holder_layout.addWidget(self.heatmap)
        holder_layout.addStretch()
        self._scroll = QScrollArea()
        self._scroll.setWidget(holder)
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        heatmap_section = Section(footer="Tap a day to see its score, time and entries.")
        box = QVBoxLayout()
        box.setSpacing(12)
        box.addWidget(self._scroll)
        box.addWidget(HeatmapLegend())
        heatmap_section.card.add_padded(box, (M, 14, M, 14))

        self.stats_section = Section("Summary")

        self.screen_body.add(self.period_control)
        self.screen_body.add(heatmap_section)
        self.screen_body.add(self.stats_section)
        self.screen_body.finish()
        self.screen_body.content_layout.setSpacing(theme.SECTION_GAP - 8)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.screen_body)
        self.setProperty("screen", True)

        controller.data_changed.connect(self.refresh)
        self.refresh()

    def _days(self) -> int:
        return PERIODS[self.period_control.current()][1]

    def refresh(self) -> None:
        days = self._days()
        today = self.controller.today()
        first = today - timedelta(days=days - 1)
        summaries = self.controller.summaries.summaries(first, today)
        scores = {d: (s.score.total if s.score else None) for d, s in summaries.items()}
        self.heatmap.set_data(first, today, scores)
        self.heatmap.setFixedSize(self.heatmap.sizeHint())
        self._scroll.setFixedHeight(self.heatmap.sizeHint().height() + 10)
        # Today is on the right: show the newest weeks first.
        QTimer.singleShot(0, lambda: self._scroll.horizontalScrollBar().setValue(
            self._scroll.horizontalScrollBar().maximum()))

        card = self.stats_section.card
        card.clear()
        tracked = [s for s in summaries.values() if s.score]
        if not tracked:
            card.add_padded(theme.text_label("No data in this period yet.", "subhead", "secondary"),
                            (M, 12, M, 12))
            return
        average = sum(s.score.total for s in tracked) / len(tracked)
        best = max(tracked, key=lambda s: s.score.total)
        total_time = sum(s.total_seconds for s in tracked)
        productive = sum(s.productive_seconds for s in tracked)
        streak = self.controller.summaries.streak(today)
        for title, value in (
            ("Days tracked", f"{len(tracked)} of {days}"),
            ("Average score", f"{average:.0f}"),
            ("Best day", f"{theme.short_date(best.day)} · {best.score.total:.0f}"),
            ("Tracked time", format_duration(total_time)),
            ("Productive time", format_duration(productive)),
            ("Current streak", f"{streak} {'day' if streak == 1 else 'days'}"),
        ):
            card.add(Row(title, trailing=value))
