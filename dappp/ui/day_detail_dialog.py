"""Detail of one day: score breakdown, time per category, entries and goals."""

from __future__ import annotations

from datetime import date
from typing import Callable

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from dappp.app.controller import AppController
from dappp.core.timeutils import day_range_utc, format_duration
from dappp.ui import theme
from dappp.ui.today_goals_widget import clear_layout


def session_rows(controller: AppController, day: date):
    """Sessions that touch the given day, as (session, start text, end text, seconds that day)."""
    start_utc, end_utc = day_range_utc(day, day)
    now = controller.sessions.now()
    rows = []
    for session in controller.db.sessions.overlapping(start_utc, end_utc):
        start = session.start_at.astimezone()
        end = session.end_at.astimezone() if session.end_at else None
        start_text = start.strftime("%H:%M") if start.date() == day else start.strftime("%d %b %H:%M")
        if end is None:
            end_text = "running"
        else:
            end_text = end.strftime("%H:%M") if end.date() == day else end.strftime("%d %b %H:%M")
        rows.append((session, start_text, end_text, session.active_seconds(now)))
    return rows


class ColorBar(QWidget):
    """Thin horizontal bar in a category colour; `fraction` 0-1 of the width is filled."""

    def __init__(self, fraction: float, color: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.fraction = max(0.0, min(1.0, fraction))
        self.color = QColor(color)
        self.setFixedHeight(10)
        self.setMinimumWidth(60)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        track = QColor(self.palette().mid().color())
        track.setAlpha(80)
        painter.setBrush(track)
        painter.drawRoundedRect(QRectF(self.rect()), 5, 5)
        filled = QRectF(0, 0, self.width() * self.fraction, self.height())
        if filled.width() > 0:
            painter.setBrush(self.color)
            painter.drawRoundedRect(filled, 5, 5)
        painter.end()


class DayDetailDialog(QDialog):
    def __init__(
        self,
        controller: AppController,
        day: date,
        open_entries: Callable[[date], None] | None = None,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.controller = controller
        self.day = day
        self.setWindowTitle(day.strftime("%A %d %B %Y"))
        self.resize(520, 600)

        self.title_label = QLabel(day.strftime("%A %d %B %Y"))
        self.title_label.setFont(theme.scaled_font(self.font(), 1.3, bold=True))
        self.score_label = QLabel()
        self.score_label.setFont(theme.scaled_font(self.font(), 2.2, bold=True))
        self.explanation_label = theme.muted_label()
        self.explanation_label.setWordWrap(True)

        self.categories_layout = QGridLayout()
        self.goals_layout = QVBoxLayout()

        self.entries_table = QTableWidget(0, 4)
        self.entries_table.setHorizontalHeaderLabels(["From", "To", "Category", "Description"])
        self.entries_table.verticalHeader().setVisible(False)
        self.entries_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.entries_table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.entries_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)

        edit_button = QPushButton("Edit entries…")
        edit_button.setEnabled(open_entries is not None)
        if open_entries:
            edit_button.clicked.connect(lambda: open_entries(self.day))
        close_button = QPushButton("Close")
        close_button.clicked.connect(self.close)

        header = QHBoxLayout()
        header.addWidget(self.title_label, 1)
        header.addWidget(self.score_label)

        buttons = QHBoxLayout()
        buttons.addWidget(edit_button)
        buttons.addStretch()
        buttons.addWidget(close_button)

        layout = QVBoxLayout(self)
        layout.addLayout(header)
        layout.addWidget(self.explanation_label)
        layout.addWidget(theme.section_title("Time by category"))
        layout.addLayout(self.categories_layout)
        layout.addWidget(theme.section_title("Standing goals"))
        layout.addLayout(self.goals_layout)
        layout.addWidget(theme.section_title("Entries"))
        layout.addWidget(self.entries_table, 1)
        layout.addLayout(buttons)

        controller.data_changed.connect(self.refresh)
        self.refresh()

    def refresh(self) -> None:
        summary = self.controller.summaries.summary(self.day)
        categories = self.controller.category_map()

        if summary.score:
            self.score_label.setText(theme.format_score(summary.score.total))
            self.explanation_label.setText("\n".join(summary.score.explanation))
        else:
            self.score_label.setText("–")
            self.explanation_label.setText("No tracked time this day, so it has no score.")

        # Time per category, longest first
        clear_layout(self.categories_layout)
        total = summary.total_seconds or 1
        items = sorted(summary.seconds_by_category.items(), key=lambda kv: -kv[1])
        if not items:
            self.categories_layout.addWidget(theme.muted_label("Nothing tracked."), 0, 0)
        for row, (category_id, seconds) in enumerate(items):
            category = categories.get(category_id)
            name = QLabel(category.name if category else "?")
            if category:
                icon = QLabel()
                icon.setPixmap(theme.color_icon(category.color).pixmap(12, 12))
                self.categories_layout.addWidget(icon, row, 0)
            bar = ColorBar(seconds / total, category.color if category else "#888888")
            self.categories_layout.addWidget(name, row, 1)
            self.categories_layout.addWidget(bar, row, 2)
            self.categories_layout.addWidget(QLabel(format_duration(seconds)), row, 3)
        self.categories_layout.setColumnStretch(2, 1)

        # Goals
        clear_layout(self.goals_layout)
        if not summary.goals:
            self.goals_layout.addWidget(theme.muted_label("No standing goals for this day."))
        for progress in summary.goals:
            mark = "✔" if progress.done else "✗"
            text = f"{mark}  {progress.goal.title}"
            if progress.is_automatic:
                text += f"  ({progress.current_minutes:.0f}/{progress.target_minutes} min)"
            self.goals_layout.addWidget(QLabel(text))

        # Entries
        rows = session_rows(self.controller, self.day)
        self.entries_table.setRowCount(len(rows))
        for r, (session, start_text, end_text, _seconds) in enumerate(rows):
            category = categories.get(session.category_id)
            values = [start_text, end_text, category.name if category else "?", session.description]
            for c, value in enumerate(values):
                item = QTableWidgetItem(value)
                if c == 2 and category:
                    item.setIcon(theme.color_icon(category.color))
                self.entries_table.setItem(r, c, item)
        self.entries_table.resizeColumnsToContents()
        self.entries_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
