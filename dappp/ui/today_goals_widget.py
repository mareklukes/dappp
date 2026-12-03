"""Today's goals: standing goals (time + check) and one-off tasks for today."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLineEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from dappp.app.controller import AppController
from dappp.core.goals import GoalProgress
from dappp.core.summary import DaySummary
from dappp.ui import theme


def clear_layout(layout) -> None:
    """Remove and delete all widgets from a layout."""
    while layout.count():
        item = layout.takeAt(0)
        if item.widget():
            item.widget().deleteLater()
        elif item.layout():
            clear_layout(item.layout())


class TodayGoalsWidget(QWidget):
    def __init__(self, controller: AppController, parent: QWidget | None = None):
        super().__init__(parent)
        self.controller = controller

        self.goals_layout = QVBoxLayout()
        self.goals_layout.setSpacing(2)
        self.tasks_layout = QVBoxLayout()
        self.tasks_layout.setSpacing(2)

        self.new_task_edit = QLineEdit()
        self.new_task_edit.setPlaceholderText("Add a task for today and press Enter")
        self.new_task_edit.returnPressed.connect(self._add_task)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(theme.section_title("Standing goals"))
        layout.addLayout(self.goals_layout)
        layout.addSpacing(6)
        layout.addWidget(theme.section_title("Tasks for today"))
        layout.addLayout(self.tasks_layout)
        layout.addWidget(self.new_task_edit)

    # ------------------------------------------------------------ refresh

    def update_from(self, summary: DaySummary) -> None:
        """Rebuild the lists from today's summary and today's tasks."""
        clear_layout(self.goals_layout)
        if not summary.goals:
            self.goals_layout.addWidget(theme.muted_label("No standing goals yet. Add them in Goals."))
        for progress in summary.goals:
            self.goals_layout.addWidget(self._goal_checkbox(progress))

        clear_layout(self.tasks_layout)
        for task in self.controller.db.daily_tasks.for_day(summary.day):
            self.tasks_layout.addLayout(self._task_row(task.id, task.title, task.is_done))

    def _goal_checkbox(self, progress: GoalProgress) -> QCheckBox:
        goal = progress.goal
        if progress.is_automatic:
            current = min(progress.current_minutes or 0, progress.target_minutes or 0)
            text = f"{goal.title}  ·  {current:.0f}/{progress.target_minutes} min"
            box = QCheckBox(text)
            box.setChecked(progress.done)
            # Time goals are filled automatically: show the state but ignore clicks.
            box.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            box.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            box.setToolTip("Completed automatically from tracked time")
        else:
            box = QCheckBox(goal.title)
            box.setChecked(progress.done)
            box.toggled.connect(lambda checked, gid=goal.id: self._set_goal_checked(gid, checked))
        return box

    def _task_row(self, task_id: int, title: str, done: bool) -> QHBoxLayout:
        row = QHBoxLayout()
        box = QCheckBox(title)
        box.setChecked(done)
        box.toggled.connect(lambda checked: self._set_task_done(task_id, checked))
        delete = QToolButton()
        delete.setText("✕")
        delete.setAutoRaise(True)
        delete.setToolTip("Delete task")
        delete.clicked.connect(lambda: self._delete_task(task_id))
        row.addWidget(box, 1)
        row.addWidget(delete)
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

    def _set_task_done(self, task_id: int, done: bool) -> None:
        self.controller.db.daily_tasks.set_done(task_id, done)
        self.controller.notify_changed()

    def _delete_task(self, task_id: int) -> None:
        self.controller.db.daily_tasks.delete(task_id)
        self.controller.notify_changed()
