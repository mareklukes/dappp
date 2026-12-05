"""Long-term goals with a deadline and a progress bar."""

from __future__ import annotations

from datetime import date

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import (
    QHBoxLayout,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)

from dappp.app.controller import AppController
from dappp.core.models import LongTermGoal
from dappp.ui import theme
from dappp.ui.components import Section, Sheet, Slider, repolish

M = theme.MARGIN


def deadline_text(deadline: date | None, today: date) -> str:
    """'Due 20 Jan 2027 · 48 days left' / 'Due today' / 'Overdue by 3 days'."""
    if deadline is None:
        return "No deadline"
    days = (deadline - today).days
    when = theme.short_date(deadline, year=True)
    if days > 1:
        return f"Due {when} · {days} days left"
    if days == 1:
        return f"Due tomorrow · {when}"
    if days == 0:
        return "Due today"
    return f"Overdue by {-days} {'day' if days == -1 else 'days'} · {when}"


class LongTermGoalRow(QWidget):
    """One goal: title and percentage, progress bar, deadline. Click to update progress."""

    clicked = Signal(int)
    double_clicked = clicked  # older name

    def __init__(self, goal: LongTermGoal, today: date, parent: QWidget | None = None):
        super().__init__(parent)
        self.goal_id = goal.id
        self.setProperty("row", True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        title = theme.text_label(goal.title, "body", wrap=True)
        percent = theme.text_label(f"{goal.progress_percent} %", "subhead", "secondary")
        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setValue(goal.progress_percent)
        bar.setTextVisible(False)
        overdue = goal.deadline is not None and goal.deadline < today and goal.progress_percent < 100
        deadline = theme.text_label(deadline_text(goal.deadline, today), "footnote",
                                    "red" if overdue else "secondary")

        header = QHBoxLayout()
        header.setSpacing(12)
        header.addWidget(title, 1)
        header.addWidget(percent, 0, Qt.AlignmentFlag.AlignTop)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(M, 12, M, 12)
        layout.setSpacing(8)
        layout.addLayout(header)
        layout.addWidget(bar)
        layout.addWidget(deadline)
        self.setToolTip("Click to update progress")

    def mousePressEvent(self, event: QMouseEvent) -> None:
        self.setProperty("pressed", True)
        repolish(self)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self.setProperty("pressed", False)
        repolish(self)
        if self.rect().contains(event.position().toPoint()):
            self.clicked.emit(self.goal_id)


class ProgressSheet(Sheet):
    """Small sheet with a slider to update a goal's progress."""

    def __init__(self, goal: LongTermGoal, parent: QWidget | None = None):
        super().__init__("Progress", "Done", parent)
        self.value_label = theme.text_label("", "title1")
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.slider = Slider()
        self.slider.valueChanged.connect(lambda v: self.value_label.setText(f"{v} %"))
        self.slider.setValue(goal.progress_percent)
        self.value_label.setText(f"{goal.progress_percent} %")

        section = Section(goal.title)
        box = QVBoxLayout()
        box.setSpacing(12)
        box.addWidget(self.value_label)
        box.addWidget(self.slider)
        section.card.add_padded(box, (M + 4, M, M + 4, 20))
        self.add(section)

    def value(self) -> int:
        return self.slider.value()


class LongTermGoalsWidget(Section):
    def __init__(self, controller: AppController, parent: QWidget | None = None):
        super().__init__("Long-term goals", parent=parent)
        self.controller = controller

    def refresh(self) -> None:
        self.card.clear()
        goals = self.controller.db.long_term_goals.list()
        if not goals:
            self.card.add_padded(theme.text_label("No long-term goals yet. Add them in Goals.", "subhead",
                                                  "secondary", wrap=True), (M, 12, M, 12))
        today = self.controller.today()
        for goal in goals:
            row = LongTermGoalRow(goal, today)
            row.clicked.connect(self._edit_progress)
            self.card.add(row)

    def _edit_progress(self, goal_id: int) -> None:
        goal = self.controller.db.long_term_goals.get(goal_id)
        if goal is None:
            return
        sheet = ProgressSheet(goal, self.window())
        if sheet.exec():
            self.controller.db.long_term_goals.set_progress(goal_id, sheet.value())
            self.controller.notify_changed()
