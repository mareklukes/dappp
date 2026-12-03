"""Settings: categories (name, colour, productive) and the streak threshold."""

from __future__ import annotations

import sqlite3

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from dappp.app.controller import AppController
from dappp.core.models import Category
from dappp.ui import theme

COL_NAME, COL_COLOR, COL_PRODUCTIVE, COL_ARCHIVED = range(4)
NEW_CATEGORY_COLORS = ["#F5A623", "#50C8C6", "#B8E986", "#D0021B", "#8B572A", "#4A90E2"]


def centered(widget: QWidget) -> QWidget:
    """Wrap a widget so it is centred in a table cell."""
    holder = QWidget()
    layout = QHBoxLayout(holder)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
    layout.addWidget(widget)
    return holder


class SettingsWindow(QWidget):
    def __init__(self, controller: AppController):
        super().__init__()
        self.controller = controller
        self.setWindowTitle("Settings – DAPPP")
        self.resize(560, 480)
        self._categories: list[Category] = []
        self._loading = False

        # --- categories
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Name", "Colour", "Productive", "Archived"])
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.table.horizontalHeader().setSectionResizeMode(COL_NAME, QHeaderView.ResizeMode.Stretch)
        self.table.itemChanged.connect(self._on_name_edited)

        add_button = QPushButton("Add category…")
        add_button.clicked.connect(self._add_category)
        category_buttons = QHBoxLayout()
        category_buttons.addWidget(theme.muted_label("Double-click a name to rename it."))
        category_buttons.addStretch()
        category_buttons.addWidget(add_button)

        categories_box = QGroupBox("Categories")
        categories_layout = QVBoxLayout(categories_box)
        categories_layout.addWidget(self.table)
        categories_layout.addLayout(category_buttons)
        categories_layout.addWidget(theme.muted_label(
            "Time in unproductive categories lowers the score. Archived categories "
            "are hidden from the timer but kept in history."
        ))

        # --- scoring
        self.threshold_spin = QSpinBox()
        self.threshold_spin.setRange(0, 200)
        self.threshold_spin.valueChanged.connect(self._on_threshold_changed)
        scoring_box = QGroupBox("Score and streak")
        scoring_form = QFormLayout(scoring_box)
        scoring_form.addRow("Streak threshold:", self.threshold_spin)
        scoring_form.addRow("", theme.muted_label("A day keeps the streak when its score is at least this value."))

        # --- data
        data_box = QGroupBox("Data")
        data_layout = QVBoxLayout(data_box)
        path_label = QLabel(f"Database: {controller.db.path}")
        path_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        path_label.setWordWrap(True)
        data_layout.addWidget(path_label)
        data_layout.addWidget(theme.muted_label("All data stays on this computer."))

        layout = QVBoxLayout(self)
        layout.addWidget(categories_box, 1)
        layout.addWidget(scoring_box)
        layout.addWidget(data_box)

        controller.data_changed.connect(self.refresh)
        self.refresh()

    # ------------------------------------------------------------ refresh

    def refresh(self) -> None:
        if self.table.state() == QTableWidget.State.EditingState:
            return  # do not interrupt renaming
        self._loading = True
        self._categories = self.controller.categories(include_archived=True)
        self.table.setRowCount(len(self._categories))
        for row, category in enumerate(self._categories):
            name_item = QTableWidgetItem(category.name)
            name_item.setFlags(name_item.flags() | Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(row, COL_NAME, name_item)

            color_button = QPushButton()
            color_button.setIcon(theme.color_icon(category.color, 14))
            color_button.setText(category.color.upper())
            color_button.clicked.connect(lambda _=False, c=category: self._pick_color(c))
            self.table.setCellWidget(row, COL_COLOR, color_button)

            productive = QCheckBox()
            productive.setChecked(category.is_productive)
            productive.toggled.connect(lambda value, c=category: self._set_flag(c, "is_productive", value))
            self.table.setCellWidget(row, COL_PRODUCTIVE, centered(productive))

            archived = QCheckBox()
            archived.setChecked(category.is_archived)
            archived.toggled.connect(lambda value, c=category: self._set_flag(c, "is_archived", value))
            self.table.setCellWidget(row, COL_ARCHIVED, centered(archived))
        self.table.resizeColumnsToContents()
        self.table.horizontalHeader().setSectionResizeMode(COL_NAME, QHeaderView.ResizeMode.Stretch)

        self.threshold_spin.blockSignals(True)
        self.threshold_spin.setValue(int(self.controller.db.settings.get("streak_threshold")))
        self.threshold_spin.blockSignals(False)
        self._loading = False

    # ------------------------------------------------------------ actions

    def _save(self, category: Category) -> bool:
        try:
            self.controller.db.categories.update(category)
        except sqlite3.IntegrityError:
            QMessageBox.warning(self, "DAPPP", f"A category named “{category.name}” already exists.")
            self.refresh()
            return False
        self.controller.notify_changed()
        return True

    def _on_name_edited(self, item: QTableWidgetItem) -> None:
        if self._loading or item.column() != COL_NAME:
            return
        category = self._categories[item.row()]
        name = item.text().strip()
        if not name:
            self.refresh()
            return
        if name != category.name:
            category.name = name
            self._save(category)

    def _pick_color(self, category: Category) -> None:
        color = QColorDialog.getColor(QColor(category.color), self, f"Colour of {category.name}")
        if color.isValid():
            category.color = color.name()
            self._save(category)

    def _set_flag(self, category: Category, attribute: str, value: bool) -> None:
        if attribute == "is_archived" and value:
            active = [c for c in self._categories if not c.is_archived]
            if len(active) <= 1:
                QMessageBox.information(self, "DAPPP", "At least one category must stay active.")
                self.refresh()
                return
            running = self.controller.sessions.current()
            if running and running.category_id == category.id:
                QMessageBox.information(self, "DAPPP", "This category is used by the running session.")
                self.refresh()
                return
        setattr(category, attribute, value)
        self._save(category)

    def _add_category(self) -> None:
        name, ok = QInputDialog.getText(self, "New category", "Name:")
        name = name.strip()
        if not ok or not name:
            return
        color = NEW_CATEGORY_COLORS[len(self._categories) % len(NEW_CATEGORY_COLORS)]
        try:
            self.controller.db.categories.add(name, color, is_productive=True)
        except sqlite3.IntegrityError:
            QMessageBox.warning(self, "DAPPP", f"A category named “{name}” already exists.")
            return
        self.controller.notify_changed()

    def _on_threshold_changed(self, value: int) -> None:
        self.controller.db.settings.set("streak_threshold", value)
        self.controller.notify_changed()
