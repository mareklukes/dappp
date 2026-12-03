"""Long-term goals with a deadline and a progress bar."""

from __future__ import annotations

from datetime import date

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import (
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)

from dappp.app.controller import AppController
from dappp.core.models import LongTermGoal
from dappp.ui import theme
from dappp.ui.today_goals_widget import clear_layout


def deadline_text(deadline: date | None, today: date) -> str:
    """'due 20 Jan 2027 · 48 days left' / 'due today' / 'overdue by 3 days'."""
    if deadline is None:
        return "no deadline"
    days = (deadline - today).days
    when = deadline.strftime("%d %b %Y")
    if days > 1:
        return f"due {when} · {days} days left"
    if days == 1:
        return f"due {when} · tomorrow"
    if days == 0:
        return "due today"
    return f"due {when} · overdue by {-days} days"


class LongTermGoalRow(QWidget):
    """One goal: title, deadline and progress bar. Double-click to change progress."""

    double_clicked = Signal(int)

    def __init__(self, goal: LongTermGoal, today: date, parent: QWidget | None = None):
        super().__init__(parent)
        self.goal_id = goal.id
        title = QLabel(goal.title)
        title.setWordWrap(True)
        deadline = theme.muted_label(deadline_text(goal.deadline, today))
        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setValue(goal.progress_percent)
        bar.setFormat("%p %")
        bar.setMaximumHeight(16)

        header = QHBoxLayout()
        header.addWidget(title, 1)
        header.addWidget(deadline, 0, Qt.AlignmentFlag.AlignRight)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setSpacing(2)
        layout.addLayout(header)
        layout.addWidget(bar)
        self.setToolTip("Double-click to update progress")

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        self.double_clicked.emit(self.goal_id)


class LongTermGoalsWidget(QWidget):
    def __init__(self, controller: AppController, parent: QWidget | None = None):
        super().__init__(parent)
        self.controller = controller
        self.rows_layout = QVBoxLayout()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(theme.section_title("Long-term goals"))
        layout.addLayout(self.rows_layout)

    def refresh(self) -> None:
        clear_layout(self.rows_layout)
        goals = self.controller.db.long_term_goals.list()
        if not goals:
            self.rows_layout.addWidget(theme.muted_label("No long-term goals yet. Add them in Goals."))
        today = self.controller.today()
        for goal in goals:
            row = LongTermGoalRow(goal, today)
            row.double_clicked.connect(self._edit_progress)
            self.rows_layout.addWidget(row)

    def _edit_progress(self, goal_id: int) -> None:
        goal = self.controller.db.long_term_goals.get(goal_id)
        if goal is None:
            return
        value, ok = QInputDialog.getInt(
            self, "Update progress", f"{goal.title}\nProgress in %:", goal.progress_percent, 0, 100, 5
        )
        if ok:
            self.controller.db.long_term_goals.set_progress(goal_id, value)
            self.controller.notify_changed()
