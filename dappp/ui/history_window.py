"""History window: heatmap for a longer period (30 / 90 / 365 days)."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Callable

from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from dappp.app.controller import AppController
from dappp.core.timeutils import format_duration
from dappp.ui import theme
from dappp.ui.heatmap_widget import HeatmapLegend, HeatmapWidget

PERIODS = [("Last 30 days", 30), ("Last 90 days", 90), ("Last year", 365)]


class HistoryWindow(QWidget):
    def __init__(self, controller: AppController, open_day: Callable[[date], None]):
        super().__init__()
        self.controller = controller
        self.setWindowTitle("History – DAPPP")

        self.period_combo = QComboBox()
        for label, days in PERIODS:
            self.period_combo.addItem(label, days)
        self.period_combo.setCurrentIndex(1)
        self.period_combo.currentIndexChanged.connect(self.refresh)

        self.heatmap = HeatmapWidget(cell_size=15, gap=3)
        self.heatmap.day_clicked.connect(open_day)
        scroll = QScrollArea()
        scroll.setWidget(self.heatmap)
        scroll.setWidgetResizable(False)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self._scroll = scroll

        self.stats_label = QLabel()
        self.stats_label.setWordWrap(True)

        top = QHBoxLayout()
        top.addWidget(QLabel("Period:"))
        top.addWidget(self.period_combo)
        top.addStretch()

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(scroll)
        layout.addWidget(HeatmapLegend())
        layout.addWidget(self.stats_label)
        layout.addWidget(theme.muted_label("Hover over a day to see its score, click it to open the detail."))
        layout.addStretch(1)

        controller.data_changed.connect(self.refresh)
        self.refresh()

    def refresh(self) -> None:
        days = self.period_combo.currentData()
        today = self.controller.today()
        first = today - timedelta(days=days - 1)
        summaries = self.controller.summaries.summaries(first, today)
        scores = {d: (s.score.total if s.score else None) for d, s in summaries.items()}
        self.heatmap.set_data(first, today, scores)
        self.heatmap.adjustSize()

        # Fit the window to the heatmap (scrolls if the screen is too narrow).
        hint = self.heatmap.sizeHint()
        self._scroll.setMinimumHeight(hint.height() + 20)
        self.resize(max(self.width(), min(hint.width() + 50, 1100)), self.sizeHint().height())

        tracked = [s for s in summaries.values() if s.score]
        if tracked:
            average = sum(s.score.total for s in tracked) / len(tracked)
            best = max(tracked, key=lambda s: s.score.total)
            total_time = sum(s.total_seconds for s in tracked)
            productive = sum(s.productive_seconds for s in tracked)
            self.stats_label.setText(
                f"Days with data: {len(tracked)} of {days}  ·  Average score: {average:.0f}  ·  "
                f"Best day: {best.day.strftime('%d %b')} ({best.score.total:.0f})\n"
                f"Tracked: {format_duration(total_time)}  ·  Productive: {format_duration(productive)}  ·  "
                f"Current streak: {self.controller.summaries.streak(today)}"
            )
        else:
            self.stats_label.setText("No data in this period yet.")
