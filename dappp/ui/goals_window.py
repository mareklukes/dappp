"""Goals window: standing goals and long-term goals."""

from __future__ import annotations

from datetime import date

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSlider,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from dappp.app.controller import AppController
from dappp.core.models import Goal, GoalKind, LongTermGoal
from dappp.ui import theme


def make_table(headers: list[str]) -> QTableWidget:
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.verticalHeader().setVisible(False)
    table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
    table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
    table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
    return table


# ------------------------------------------------------------ standing goals


class GoalDialog(QDialog):
    """Add or edit a standing goal."""

    def __init__(self, controller: AppController, goal: Goal | None = None, parent=None):
        super().__init__(parent)
        self.controller = controller
        self.goal = goal
        self.setWindowTitle("Edit goal" if goal else "New standing goal")

        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("e.g. Math practice")
        self.kind_combo = QComboBox()
        self.kind_combo.addItem("Time goal (filled automatically)", GoalKind.TIME)
        self.kind_combo.addItem("Checkbox goal (tick it off yourself)", GoalKind.CHECK)
        self.category_combo = QComboBox()
        for category in controller.categories():
            self.category_combo.addItem(theme.color_icon(category.color), category.name, category.id)
        self.minutes_spin = QSpinBox()
        self.minutes_spin.setRange(1, 24 * 60)
        self.minutes_spin.setSuffix(" min per day")
        self.minutes_spin.setValue(30)

        if goal:
            self.title_edit.setText(goal.title)
            self.kind_combo.setCurrentIndex(self.kind_combo.findData(goal.kind))
            if goal.category_id is not None:
                index = self.category_combo.findData(goal.category_id)
                if index < 0:  # archived category
                    category = controller.db.categories.get(goal.category_id)
                    self.category_combo.addItem(category.name, category.id)
                    index = self.category_combo.count() - 1
                self.category_combo.setCurrentIndex(index)
            if goal.target_minutes:
                self.minutes_spin.setValue(goal.target_minutes)

        self.kind_combo.currentIndexChanged.connect(self._update_enabled)
        self._update_enabled()

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)

        form = QFormLayout(self)
        form.addRow("Title:", self.title_edit)
        form.addRow("Type:", self.kind_combo)
        form.addRow("Category:", self.category_combo)
        form.addRow("Target:", self.minutes_spin)
        if goal:
            form.addRow("", theme.muted_label("Changes also apply to past days."))
        form.addRow(buttons)

    def _is_time_goal(self) -> bool:
        return self.kind_combo.currentData() == GoalKind.TIME

    def _update_enabled(self) -> None:
        self.category_combo.setEnabled(self._is_time_goal())
        self.minutes_spin.setEnabled(self._is_time_goal())

    def _save(self) -> None:
        title = self.title_edit.text().strip()
        if not title:
            QMessageBox.warning(self, "DAPPP", "Please enter a title.")
            return
        is_time = self._is_time_goal()
        if is_time and self.category_combo.currentData() is None:
            QMessageBox.warning(self, "DAPPP", "Please choose a category.")
            return
        goal = self.goal or Goal(None, title, GoalKind.CHECK, active_from=self.controller.today())
        goal.title = title
        goal.kind = self.kind_combo.currentData()
        goal.category_id = self.category_combo.currentData() if is_time else None
        goal.target_minutes = self.minutes_spin.value() if is_time else None
        if goal.id is None:
            self.controller.db.goals.add(goal)
        else:
            self.controller.db.goals.update(goal)
        self.controller.notify_changed()
        self.accept()


class StandingGoalsTab(QWidget):
    def __init__(self, controller: AppController):
        super().__init__()
        self.controller = controller
        self._goal_ids: list[int] = []

        self.table = make_table(["Title", "Type", "Target", "Active"])
        self.table.doubleClicked.connect(self._edit)
        self.show_archived = QCheckBox("Show archived")
        self.show_archived.toggled.connect(self.refresh)

        add_button = QPushButton("Add goal…")
        add_button.clicked.connect(self._add)
        edit_button = QPushButton("Edit…")
        edit_button.clicked.connect(self._edit)
        self.archive_button = QPushButton("Archive")
        self.archive_button.setToolTip("Stop counting this goal from today on (past days keep it)")
        self.archive_button.clicked.connect(self._toggle_archive)
        delete_button = QPushButton("Delete")
        delete_button.clicked.connect(self._delete)
        self.table.itemSelectionChanged.connect(self._update_buttons)

        buttons = QHBoxLayout()
        buttons.addWidget(self.show_archived)
        buttons.addStretch()
        for button in (add_button, edit_button, self.archive_button, delete_button):
            buttons.addWidget(button)

        layout = QVBoxLayout(self)
        layout.addWidget(theme.muted_label(
            "Standing goals repeat every day and make up 30 % of the daily score."
        ))
        layout.addWidget(self.table, 1)
        layout.addLayout(buttons)

        controller.data_changed.connect(self.refresh)
        self.refresh()

    def refresh(self) -> None:
        categories = self.controller.category_map()
        goals = self.controller.db.goals.list(include_archived=self.show_archived.isChecked())
        self._goal_ids = [g.id for g in goals]
        self.table.setRowCount(len(goals))
        for row, goal in enumerate(goals):
            if goal.kind == GoalKind.TIME:
                category = categories.get(goal.category_id)
                kind = "Time"
                target = f"{goal.target_minutes} min of {category.name if category else '?'}"
            else:
                kind, target = "Checkbox", "tick off daily"
            active = f"since {goal.active_from.strftime('%d %b %Y')}"
            if goal.archived_at:
                active = f"archived {goal.archived_at.strftime('%d %b %Y')}"
            for col, value in enumerate([goal.title, kind, target, active]):
                self.table.setItem(row, col, QTableWidgetItem(value))
        self.table.resizeColumnsToContents()
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self._update_buttons()

    def _selected(self) -> Goal | None:
        row = self.table.currentRow()
        if not self.table.selectedItems() or not 0 <= row < len(self._goal_ids):
            return None
        return self.controller.db.goals.get(self._goal_ids[row])

    def _update_buttons(self) -> None:
        goal = self._selected()
        self.archive_button.setText("Restore" if goal and goal.archived_at else "Archive")

    def _add(self) -> None:
        GoalDialog(self.controller, parent=self).exec()

    def _edit(self) -> None:
        goal = self._selected()
        if goal:
            GoalDialog(self.controller, goal, parent=self).exec()

    def _toggle_archive(self) -> None:
        goal = self._selected()
        if not goal:
            return
        goal.archived_at = None if goal.archived_at else self.controller.today()
        self.controller.db.goals.update(goal)
        self.controller.notify_changed()

    def _delete(self) -> None:
        goal = self._selected()
        if not goal:
            return
        answer = QMessageBox.question(
            self,
            "Delete goal",
            f"Delete “{goal.title}” completely?\n\n"
            "Scores of past days will be recalculated without it. "
            "Use Archive to keep the history.",
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.controller.db.goals.delete(goal.id)
            self.controller.notify_changed()


# ----------------------------------------------------------- long-term goals


class LongTermGoalDialog(QDialog):
    def __init__(self, controller: AppController, goal: LongTermGoal | None = None, parent=None):
        super().__init__(parent)
        self.controller = controller
        self.goal = goal
        self.setWindowTitle("Edit long-term goal" if goal else "New long-term goal")

        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("e.g. Finish the DAPPP project")
        self.has_deadline = QCheckBox("Has a deadline")
        self.deadline_edit = QDateEdit()
        self.deadline_edit.setCalendarPopup(True)
        self.deadline_edit.setDisplayFormat("dd.MM.yyyy")
        self.deadline_edit.setDate(QDate(controller.today()).addMonths(1))
        self.progress_slider = QSlider(Qt.Orientation.Horizontal)
        self.progress_slider.setRange(0, 100)
        self.progress_spin = QSpinBox()
        self.progress_spin.setRange(0, 100)
        self.progress_spin.setSuffix(" %")
        self.progress_slider.valueChanged.connect(self.progress_spin.setValue)
        self.progress_spin.valueChanged.connect(self.progress_slider.setValue)
        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText("Notes (optional)")
        self.notes_edit.setMaximumHeight(90)

        self.has_deadline.setChecked(True)
        if goal:
            self.title_edit.setText(goal.title)
            self.has_deadline.setChecked(goal.deadline is not None)
            if goal.deadline:
                self.deadline_edit.setDate(QDate(goal.deadline))
            self.progress_spin.setValue(goal.progress_percent)
            self.notes_edit.setPlainText(goal.notes)
        self.has_deadline.toggled.connect(self.deadline_edit.setEnabled)
        self.deadline_edit.setEnabled(self.has_deadline.isChecked())

        progress_row = QHBoxLayout()
        progress_row.addWidget(self.progress_slider, 1)
        progress_row.addWidget(self.progress_spin)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)

        form = QFormLayout(self)
        form.addRow("Title:", self.title_edit)
        form.addRow("", self.has_deadline)
        form.addRow("Deadline:", self.deadline_edit)
        form.addRow("Progress:", progress_row)
        form.addRow("Notes:", self.notes_edit)
        form.addRow(buttons)

    def _save(self) -> None:
        title = self.title_edit.text().strip()
        if not title:
            QMessageBox.warning(self, "DAPPP", "Please enter a title.")
            return
        goal = self.goal or LongTermGoal(None, title)
        goal.title = title
        goal.deadline = self.deadline_edit.date().toPython() if self.has_deadline.isChecked() else None
        goal.progress_percent = self.progress_spin.value()
        goal.notes = self.notes_edit.toPlainText().strip()
        if goal.id is None:
            self.controller.db.long_term_goals.add(goal)
        else:
            self.controller.db.long_term_goals.update(goal)
        self.controller.notify_changed()
        self.accept()


class LongTermGoalsTab(QWidget):
    def __init__(self, controller: AppController):
        super().__init__()
        self.controller = controller
        self._goal_ids: list[int] = []

        self.table = make_table(["Title", "Deadline", "Progress"])
        self.table.doubleClicked.connect(self._edit)
        self.show_archived = QCheckBox("Show archived")
        self.show_archived.toggled.connect(self.refresh)

        add_button = QPushButton("Add goal…")
        add_button.clicked.connect(self._add)
        edit_button = QPushButton("Edit…")
        edit_button.clicked.connect(self._edit)
        archive_button = QPushButton("Archive / Restore")
        archive_button.clicked.connect(self._toggle_archive)
        delete_button = QPushButton("Delete")
        delete_button.clicked.connect(self._delete)

        buttons = QHBoxLayout()
        buttons.addWidget(self.show_archived)
        buttons.addStretch()
        for button in (add_button, edit_button, archive_button, delete_button):
            buttons.addWidget(button)

        layout = QVBoxLayout(self)
        layout.addWidget(theme.muted_label("Long-term goals have a deadline and progress you update by hand."))
        layout.addWidget(self.table, 1)
        layout.addLayout(buttons)

        controller.data_changed.connect(self.refresh)
        self.refresh()

    def refresh(self) -> None:
        goals = self.controller.db.long_term_goals.list(include_archived=self.show_archived.isChecked())
        self._goal_ids = [g.id for g in goals]
        self.table.setRowCount(len(goals))
        for row, goal in enumerate(goals):
            deadline = goal.deadline.strftime("%d %b %Y") if goal.deadline else "–"
            title = goal.title + ("  (archived)" if goal.archived_at else "")
            for col, value in enumerate([title, deadline, f"{goal.progress_percent} %"]):
                self.table.setItem(row, col, QTableWidgetItem(value))
        self.table.resizeColumnsToContents()
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)

    def _selected(self) -> LongTermGoal | None:
        row = self.table.currentRow()
        if not self.table.selectedItems() or not 0 <= row < len(self._goal_ids):
            return None
        return self.controller.db.long_term_goals.get(self._goal_ids[row])

    def _add(self) -> None:
        LongTermGoalDialog(self.controller, parent=self).exec()

    def _edit(self) -> None:
        goal = self._selected()
        if goal:
            LongTermGoalDialog(self.controller, goal, parent=self).exec()

    def _toggle_archive(self) -> None:
        goal = self._selected()
        if goal:
            goal.archived_at = None if goal.archived_at else self.controller.today()
            self.controller.db.long_term_goals.update(goal)
            self.controller.notify_changed()

    def _delete(self) -> None:
        goal = self._selected()
        if not goal:
            return
        answer = QMessageBox.question(self, "Delete goal", f"Delete “{goal.title}”?")
        if answer == QMessageBox.StandardButton.Yes:
            self.controller.db.long_term_goals.delete(goal.id)
            self.controller.notify_changed()


class GoalsWindow(QWidget):
    def __init__(self, controller: AppController):
        super().__init__()
        self.setWindowTitle("Goals – DAPPP")
        self.resize(640, 420)
        tabs = QTabWidget()
        tabs.addTab(StandingGoalsTab(controller), "Standing goals")
        tabs.addTab(LongTermGoalsTab(controller), "Long-term goals")
        layout = QVBoxLayout(self)
        layout.addWidget(tabs)
