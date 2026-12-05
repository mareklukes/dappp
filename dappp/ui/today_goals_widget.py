"""Today's goals: standing goals (time + check) and one-off tasks for today."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from dappp.app.controller import AppController
from dappp.core.goals import GoalProgress
from dappp.core.summary import DaySummary
from dappp.ui import theme
from dappp.ui.components import Icon, IconButton, Section, clear_layout  # noqa: F401 (re-exported)

M = theme.MARGIN


class _TitleLabel(QLabel):
    """Wrapping title next to a check circle; clicking it toggles the box like the box's own text would."""

    def __init__(self, text: str, box: QCheckBox, tone: str | None):
        super().__init__(text)
        self.setProperty("role", "body")
        if tone:
            self.setProperty("tone", tone)
        self.setWordWrap(True)
        self._box = box
        if not box.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents):
            self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mouseReleaseEvent(self, event) -> None:
        if (event.button() == Qt.MouseButton.LeftButton
                and not self._box.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
                and self.rect().contains(event.position().toPoint())):
            self._box.toggle()


def check_row(box: QCheckBox, title: str, trailing: QWidget | None = None, tone: str | None = None) -> QWidget:
    """List row: round check, wrapping title, optional trailing widget.

    The title is a separate label because a QCheckBox's own text cannot wrap, and one
    long task would otherwise make the whole window wider than the screen.
    """
    row = QWidget()
    row.setMinimumHeight(theme.ROW_HEIGHT)
    layout = QHBoxLayout(row)
    layout.setContentsMargins(M, 0, 6 if trailing is not None else M, 0)
    layout.setSpacing(8)
    box.setCursor(Qt.CursorShape.PointingHandCursor)
    box.setProperty("bare", True)
    box.setFixedSize(24, 24)
    texts = QHBoxLayout()
    texts.setContentsMargins(0, 10, 0, 10)
    texts.setSpacing(10)
    texts.addWidget(box, 0, Qt.AlignmentFlag.AlignTop)
    texts.addWidget(_TitleLabel(title, box, tone), 1)
    layout.addLayout(texts, 1)
    if trailing is not None:
        layout.addWidget(trailing, 0, Qt.AlignmentFlag.AlignVCenter)
    return row


class TodayGoalsWidget(QWidget):
    def __init__(self, controller: AppController, parent: QWidget | None = None):
        super().__init__(parent)
        self.controller = controller

        self.goals_section = Section("Standing goals")
        self.tasks_section = Section("Tasks for today")

        self.new_task_edit = QLineEdit()
        self.new_task_edit.setProperty("inline", True)
        self.new_task_edit.setPlaceholderText("Add a task")
        self.new_task_edit.returnPressed.connect(self._add_task)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(theme.SECTION_GAP)
        layout.addWidget(self.goals_section)
        layout.addWidget(self.tasks_section)

    # ------------------------------------------------------------ refresh

    def update_from(self, summary: DaySummary) -> None:
        """Rebuild the lists from today's summary and today's tasks."""
        card = self.goals_section.card
        card.clear()
        if not summary.goals:
            card.add_padded(theme.text_label("No standing goals yet. Add them in Goals.", "subhead", "secondary",
                                             wrap=True), (M, 12, M, 12))
        for progress in summary.goals:
            card.add(self._goal_row(progress), M + 34)
        self.goals_section.set_footer("")

        tasks = self.controller.db.daily_tasks.for_day(summary.day)
        card = self.tasks_section.card
        # keep the add-field (and its focus) alive while the list is rebuilt
        self.new_task_edit.setParent(None)
        card.clear()
        for task in tasks:
            card.add(self._task_row(task.id, task.title, task.is_done), M + 34)
        card.add(self._add_row(), M + 34 if tasks else M)

    def _goal_row(self, progress: GoalProgress) -> QWidget:
        goal = progress.goal
        box = QCheckBox()
        box.setChecked(progress.done)
        trailing = None
        if progress.is_automatic:
            current = min(progress.current_minutes or 0, progress.target_minutes or 0)
            trailing = theme.text_label(f"{current:.0f} / {progress.target_minutes} min", "subhead", "secondary")
            trailing.setContentsMargins(0, 0, 10, 0)
            # Time goals are filled automatically: show the state but ignore clicks.
            box.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            box.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            box.setToolTip("Completed automatically from tracked time")
        else:
            box.toggled.connect(lambda checked, gid=goal.id: self._set_goal_checked(gid, checked))
        return check_row(box, goal.title, trailing)

    def _task_row(self, task_id: int, title: str, done: bool) -> QWidget:
        box = QCheckBox()
        box.setChecked(done)
        box.toggled.connect(lambda checked: self._set_task_done(task_id, checked))
        delete = IconButton("xmark", "tertiary", 16, "Delete task")
        delete.clicked.connect(lambda: self._delete_task(task_id))
        return check_row(box, title, delete, "secondary" if done else None)

    def _add_row(self) -> QWidget:
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(M - 1, 0, M, 0)
        layout.setSpacing(11)
        layout.addWidget(Icon("plus.circle", "accent", 24))
        layout.addWidget(self.new_task_edit, 1)
        return row

    # ------------------------------------------------------------ actions

    def _set_goal_checked(self, goal_id: int, checked: bool) -> None:
        self.controller.db.goals.set_checked(goal_id, self.controller.today(), checked)
        self.controller.notify_changed()

    def _add_task(self) -> None:
        title = self.new_task_edit.text().strip()
        if not title:
            return
        self.controller.db.daily_tasks.add(self.controller.today(), title)
        self.new_task_edit.clear()
        self.controller.notify_changed()
        self.new_task_edit.setFocus()

    def _set_task_done(self, task_id: int, done: bool) -> None:
        self.controller.db.daily_tasks.set_done(task_id, done)
        self.controller.notify_changed()

    def _delete_task(self, task_id: int) -> None:
        self.controller.db.daily_tasks.delete(task_id)
        self.controller.notify_changed()
