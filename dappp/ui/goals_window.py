"""Goals window: standing goals and long-term goals."""

from __future__ import annotations

from PySide6.QtCore import QDate, QSize, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QSpinBox,
    QStackedWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from dappp.app.controller import AppController
from dappp.core.models import Goal, GoalKind, LongTermGoal
from dappp.ui import theme
from dappp.ui.components import (
    Icon,
    IconButton,
    Row,
    Screen,
    Section,
    SegmentedControl,
    Sheet,
    Slider,
    ToggleSwitch,
    button,
    form_row,
)
from dappp.ui.long_term_goals_widget import deadline_text

M = theme.MARGIN


def text_field_row(edit: QLineEdit) -> QWidget:
    edit.setProperty("inline", True)
    row = QWidget()
    layout = QHBoxLayout(row)
    layout.setContentsMargins(M, 0, M, 0)
    layout.addWidget(edit)
    return row


def empty_state(title: str, hint: str, action: str | None = None, on_action=None) -> QVBoxLayout:
    box = QVBoxLayout()
    box.setSpacing(4)
    for text, role, tone in ((title, "headline", None), (hint, "subhead", "secondary")):
        label = theme.text_label(text, role, tone, wrap=True)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        box.addWidget(label)
    if action:
        add = button(action, "plain")
        add.clicked.connect(on_action)
        box.addWidget(add, 0, Qt.AlignmentFlag.AlignCenter)
    return box


def confirm_delete(parent: QWidget, title: str, text: str) -> bool:
    answer = QMessageBox.question(parent, title, text)
    return answer == QMessageBox.StandardButton.Yes


# ------------------------------------------------------------ standing goals


class GoalDialog(Sheet):
    """Add or edit a standing goal."""

    def __init__(self, controller: AppController, goal: Goal | None = None, parent=None):
        super().__init__("Edit Goal" if goal else "New Goal", "Save" if goal else "Add", parent)
        self.controller = controller
        self.goal = goal

        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("Title, e.g. Math practice")
        self.kind_control = SegmentedControl(["Time", "Checkbox"])
        self.category_combo = QComboBox()
        self.category_combo.setProperty("inline", "value")
        self.category_combo.setIconSize(QSize(10, 10))
        for category in controller.categories():
            self.category_combo.addItem(theme.color_icon(category.color), category.name, category.id)
        self.minutes_spin = QSpinBox()
        self.minutes_spin.setProperty("inline", True)
        self.minutes_spin.setRange(1, 24 * 60)
        self.minutes_spin.setSuffix(" min")
        self.minutes_spin.setValue(30)
        self.minutes_spin.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self.minutes_spin.setAlignment(Qt.AlignmentFlag.AlignRight)

        if goal:
            self.title_edit.setText(goal.title)
            self.kind_control.set_current(0 if goal.kind == GoalKind.TIME else 1, animate=False)
            if goal.category_id is not None:
                index = self.category_combo.findData(goal.category_id)
                if index < 0:  # archived category
                    category = controller.db.categories.get(goal.category_id)
                    self.category_combo.addItem(category.name, category.id)
                    index = self.category_combo.count() - 1
                self.category_combo.setCurrentIndex(index)
            if goal.target_minutes:
                self.minutes_spin.setValue(goal.target_minutes)

        title_section = Section()
        title_section.add(text_field_row(self.title_edit))
        self.add(title_section)

        self.kind_section = Section("Type")
        self.kind_section.card.add_padded(self.kind_control, (12, 12, 12, 12))
        self.add(self.kind_section)

        self.time_section = Section("Daily target")
        self.time_section.add(form_row("Category", self.category_combo))
        self.time_section.add(form_row("Minutes per day", self.minutes_spin))
        self.add(self.time_section)

        if goal:
            actions = Section(footer="Changes also apply to past days. Archive keeps the history.")
            archive = button("Restore Goal" if goal.archived_at else "Archive Goal", "row")
            archive.clicked.connect(self._toggle_archive)
            delete = button("Delete Goal", "row", tone="red")
            delete.clicked.connect(self._delete)
            actions.add(archive)
            actions.add(delete)
            self.add(actions)

        self.kind_control.current_changed.connect(lambda _i: self._update_kind())
        self._update_kind()

    def _is_time_goal(self) -> bool:
        return self.kind_control.current() == 0

    def _update_kind(self) -> None:
        time_goal = self._is_time_goal()
        self.time_section.setVisible(time_goal)
        self.kind_section.set_footer(
            "Filled automatically from the time you track in a category."
            if time_goal else "You tick it off yourself every day."
        )
        self.adjustSize()

    def on_confirm(self) -> None:
        self._save()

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
        goal.kind = GoalKind.TIME if is_time else GoalKind.CHECK
        goal.category_id = self.category_combo.currentData() if is_time else None
        goal.target_minutes = self.minutes_spin.value() if is_time else None
        if goal.id is None:
            self.controller.db.goals.add(goal)
        else:
            self.controller.db.goals.update(goal)
        self.controller.notify_changed()
        self.accept()

    def _toggle_archive(self) -> None:
        goal = self.goal
        goal.archived_at = None if goal.archived_at else self.controller.today()
        self.controller.db.goals.update(goal)
        self.controller.notify_changed()
        self.accept()

    def _delete(self) -> None:
        if confirm_delete(
            self,
            "Delete goal",
            f"Delete “{self.goal.title}” completely?\n\n"
            "Scores of past days will be recalculated without it. Use Archive to keep the history.",
        ):
            self.controller.db.goals.delete(self.goal.id)
            self.controller.notify_changed()
            self.accept()


class StandingGoalsTab(QWidget):
    def __init__(self, controller: AppController):
        super().__init__()
        self.controller = controller
        self.list_section = Section(footer="Standing goals repeat every day and make up 30 % of the daily score.")
        self.show_archived = ToggleSwitch()
        self.show_archived.toggled.connect(lambda _c: self.refresh())
        archived_section = Section()
        archived_section.add(Row("Show Archived", trailing=self.show_archived))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(theme.SECTION_GAP)
        layout.addWidget(self.list_section)
        layout.addWidget(archived_section)
        layout.addStretch(1)

        controller.data_changed.connect(self.refresh)
        self.refresh()

    def refresh(self) -> None:
        categories = self.controller.category_map()
        goals = self.controller.db.goals.list(include_archived=self.show_archived.isChecked())
        card = self.list_section.card
        card.clear()
        if not goals:
            card.add_padded(empty_state("No Standing Goals", "Add a goal you want to meet every day.",
                                        "Add Goal", self._add), (M, 24, M, 12))
        for goal in goals:
            if goal.kind == GoalKind.TIME:
                category = categories.get(goal.category_id)
                subtitle = f"{goal.target_minutes} min of {category.name if category else '?'} a day"
                leading = Icon("clock", "accent", 22)
            else:
                subtitle = "Tick off every day"
                leading = Icon("check.circle.outline", "accent", 22)
            if goal.archived_at:
                subtitle = f"Archived {theme.short_date(goal.archived_at, year=True)}"
                leading = Icon("archive", "tertiary", 22)
            card.add(
                Row(goal.title, subtitle, leading=leading, chevron=True,
                    title_tone="secondary" if goal.archived_at else None,
                    on_click=lambda g=goal.id: self._edit(g)),
                M + 34,
            )

    def _add(self) -> None:
        GoalDialog(self.controller, parent=self).exec()

    def _edit(self, goal_id: int) -> None:
        goal = self.controller.db.goals.get(goal_id)
        if goal:
            GoalDialog(self.controller, goal, parent=self).exec()


# ----------------------------------------------------------- long-term goals


class LongTermGoalDialog(Sheet):
    def __init__(self, controller: AppController, goal: LongTermGoal | None = None, parent=None):
        super().__init__("Edit Goal" if goal else "New Long-term Goal", "Save" if goal else "Add", parent)
        self.controller = controller
        self.goal = goal

        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("Title, e.g. Finish the project")
        self.has_deadline = ToggleSwitch(True)
        self.deadline_edit = QDateEdit()
        self.deadline_edit.setProperty("inline", True)
        self.deadline_edit.setDisplayFormat("d MMM yyyy")
        self.deadline_edit.setButtonSymbols(QDateEdit.ButtonSymbols.NoButtons)
        self.deadline_edit.setDate(QDate(controller.today()).addMonths(1))
        self.progress_slider = Slider()
        self.progress_value = theme.text_label("0 %", "body", "secondary")
        self.progress_value.setMinimumWidth(48)
        self.progress_value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.progress_slider.valueChanged.connect(lambda v: self.progress_value.setText(f"{v} %"))
        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText("Notes")
        self.notes_edit.setFixedHeight(96)

        if goal:
            self.title_edit.setText(goal.title)
            self.has_deadline.setChecked(goal.deadline is not None)
            if goal.deadline:
                self.deadline_edit.setDate(QDate(goal.deadline))
            self.progress_slider.setValue(goal.progress_percent)
            self.notes_edit.setPlainText(goal.notes)

        title_section = Section()
        title_section.add(text_field_row(self.title_edit))
        self.add(title_section)

        deadline_section = Section()
        deadline_section.add(form_row("Deadline", self.has_deadline))
        self.deadline_row = form_row("Date", self.deadline_edit)
        deadline_section.add(self.deadline_row)
        self.add(deadline_section)

        progress_section = Section("Progress")
        progress_row = QHBoxLayout()
        progress_row.setSpacing(12)
        progress_row.addWidget(self.progress_slider, 1)
        progress_row.addWidget(self.progress_value)
        progress_section.card.add_padded(progress_row, (M, 10, M, 10))
        self.add(progress_section)

        notes_section = Section("Notes")
        self.notes_edit.setProperty("inline", True)
        notes_section.card.add_padded(self.notes_edit, (8, 4, 8, 4))
        self.add(notes_section)

        if goal:
            actions = Section()
            archive = button("Restore Goal" if goal.archived_at else "Archive Goal", "row")
            archive.clicked.connect(self._toggle_archive)
            delete = button("Delete Goal", "row", tone="red")
            delete.clicked.connect(self._delete)
            actions.add(archive)
            actions.add(delete)
            self.add(actions)

        self.has_deadline.toggled.connect(self._update_deadline)
        self._update_deadline()

    # kept for code that expects a spin box
    @property
    def progress_spin(self) -> Slider:
        return self.progress_slider

    def _update_deadline(self) -> None:
        self.deadline_row.setVisible(self.has_deadline.isChecked())
        self.adjustSize()

    def on_confirm(self) -> None:
        self._save()

    def _save(self) -> None:
        title = self.title_edit.text().strip()
        if not title:
            QMessageBox.warning(self, "DAPPP", "Please enter a title.")
            return
        goal = self.goal or LongTermGoal(None, title)
        goal.title = title
        goal.deadline = self.deadline_edit.date().toPython() if self.has_deadline.isChecked() else None
        goal.progress_percent = self.progress_slider.value()
        goal.notes = self.notes_edit.toPlainText().strip()
        if goal.id is None:
            self.controller.db.long_term_goals.add(goal)
        else:
            self.controller.db.long_term_goals.update(goal)
        self.controller.notify_changed()
        self.accept()

    def _toggle_archive(self) -> None:
        goal = self.goal
        goal.archived_at = None if goal.archived_at else self.controller.today()
        self.controller.db.long_term_goals.update(goal)
        self.controller.notify_changed()
        self.accept()

    def _delete(self) -> None:
        if confirm_delete(self, "Delete goal", f"Delete “{self.goal.title}”? This can't be undone."):
            self.controller.db.long_term_goals.delete(self.goal.id)
            self.controller.notify_changed()
            self.accept()


class LongTermGoalsTab(QWidget):
    def __init__(self, controller: AppController):
        super().__init__()
        self.controller = controller
        self.list_section = Section(footer="Long-term goals have a deadline and progress you update yourself.")
        self.show_archived = ToggleSwitch()
        self.show_archived.toggled.connect(lambda _c: self.refresh())
        archived_section = Section()
        archived_section.add(Row("Show Archived", trailing=self.show_archived))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(theme.SECTION_GAP)
        layout.addWidget(self.list_section)
        layout.addWidget(archived_section)
        layout.addStretch(1)

        controller.data_changed.connect(self.refresh)
        self.refresh()

    def refresh(self) -> None:
        goals = self.controller.db.long_term_goals.list(include_archived=self.show_archived.isChecked())
        today = self.controller.today()
        card = self.list_section.card
        card.clear()
        if not goals:
            card.add_padded(empty_state("No Long-term Goals", "Add something bigger you're working towards.",
                                        "Add Goal", self._add), (M, 24, M, 12))
        for goal in goals:
            subtitle = deadline_text(goal.deadline, today)
            if goal.archived_at:
                subtitle = f"Archived {theme.short_date(goal.archived_at, year=True)}"
            card.add(
                Row(goal.title, subtitle, trailing=f"{goal.progress_percent} %", chevron=True,
                    title_tone="secondary" if goal.archived_at else None,
                    on_click=lambda g=goal.id: self._edit(g)),
            )

    def _add(self) -> None:
        LongTermGoalDialog(self.controller, parent=self).exec()

    def _edit(self, goal_id: int) -> None:
        goal = self.controller.db.long_term_goals.get(goal_id)
        if goal:
            LongTermGoalDialog(self.controller, goal, parent=self).exec()


class GoalsWindow(QWidget):
    def __init__(self, controller: AppController):
        super().__init__()
        self.setWindowTitle("Goals – DAPPP")
        self.resize(theme.WINDOW_WIDTH, 760)

        self.screen_body = Screen("Goals")
        self.standing = StandingGoalsTab(controller)
        self.long_term = LongTermGoalsTab(controller)
        self.pages = QStackedWidget()
        self.pages.addWidget(self.standing)
        self.pages.addWidget(self.long_term)
        self.segments = SegmentedControl(["Standing", "Long-term"])
        self.segments.current_changed.connect(self.show_page)

        add_button = IconButton("plus", "accent", 22, "Add goal")
        add_button.clicked.connect(self._add)
        self.screen_body.bar_right.addWidget(add_button)

        self.screen_body.add(self.segments)
        self.screen_body.add(self.pages)
        self.screen_body.finish()
        self.screen_body.content_layout.setSpacing(theme.SECTION_GAP - 8)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.screen_body)

    def show_page(self, index: int) -> None:
        self.segments.set_current(index, animate=False)
        self.pages.setCurrentIndex(index)
        # Let the stack take the height of the visible page only.
        for i in range(self.pages.count()):
            page = self.pages.widget(i)
            page.setSizePolicy(page.sizePolicy().horizontalPolicy(),
                               page.sizePolicy().Policy.Preferred if i == index else page.sizePolicy().Policy.Ignored)
        self.pages.adjustSize()

    def _add(self) -> None:
        (self.standing if self.pages.currentIndex() == 0 else self.long_term)._add()
