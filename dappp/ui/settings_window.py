"""Settings: categories (name, colour, productive, archived), the streak threshold and data."""

from __future__ import annotations

import sqlite3

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractButton,
    QColorDialog,
    QGridLayout,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from dappp.app.controller import AppController
from dappp.core.models import Category
from dappp.ui import theme
from dappp.ui.components import ColorDot, Row, Screen, Section, Sheet, ToggleSwitch, button, form_row

# iOS system colours, used as the swatches for categories.
SWATCHES = ["#FF3B30", "#FF9500", "#FFCC00", "#34C759", "#00C7BE", "#30B0C7",
            "#007AFF", "#5856D6", "#AF52DE", "#FF2D55", "#A2845E", "#8E8E93"]
NEW_CATEGORY_COLORS = ["#FF9500", "#30B0C7", "#34C759", "#FF2D55", "#A2845E", "#5856D6"]
M = theme.MARGIN


def compact_path(path) -> str:
    """Path with the home folder shortened to ~ (full path is in the tooltip)."""
    from pathlib import Path

    text = str(path)
    home = str(Path.home())
    if text.startswith(home):
        text = "~" + text[len(home):]
    return text


class Swatch(QAbstractButton):
    """Round colour button; the selected one gets a ring."""

    picked = Signal(str)

    def __init__(self, hex_color: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.hex_color = hex_color
        self.setCheckable(True)
        self.setFixedSize(QSize(36, 36))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(hex_color.upper())
        self.clicked.connect(lambda: self.picked.emit(self.hex_color))

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(self.hex_color))
        inset = 6 if self.isChecked() else 3
        painter.drawEllipse(QRectF(self.rect()).adjusted(inset, inset, -inset, -inset))
        if self.isChecked():
            pen = QPen(QColor(self.hex_color))
            pen.setWidthF(2)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5))
        painter.end()


class CategorySheet(Sheet):
    """Edit name, colour and flags of a category (or create a new one)."""

    def __init__(self, controller: AppController, category: Category | None, siblings: list[Category],
                 parent: QWidget | None = None):
        super().__init__("Edit Category" if category else "New Category", "Save" if category else "Add", parent)
        self.controller = controller
        self.category = category
        self.siblings = siblings
        self.color = category.color if category else NEW_CATEGORY_COLORS[len(siblings) % len(NEW_CATEGORY_COLORS)]

        self.name_edit = QLineEdit(category.name if category else "")
        self.name_edit.setProperty("inline", True)
        self.name_edit.setPlaceholderText("Name")
        self.preview = ColorDot(self.color, 14)
        name_row = QWidget()
        name_layout = QHBoxLayout(name_row)
        name_layout.setContentsMargins(M, 0, M, 0)
        name_layout.setSpacing(12)
        name_layout.addWidget(self.preview)
        name_layout.addWidget(self.name_edit, 1)
        name_section = Section()
        name_section.add(name_row)
        self.add(name_section)

        colors_section = Section("Colour")
        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(8)
        self.swatches: list[Swatch] = []
        palette = list(SWATCHES)
        if self.color.upper() not in (c.upper() for c in palette):
            palette[-1] = self.color
        for i, hex_color in enumerate(palette):
            swatch = Swatch(hex_color)
            swatch.picked.connect(self._pick)
            grid.addWidget(swatch, i // 6, i % 6)
            self.swatches.append(swatch)
        colors_section.card.add_padded(grid, (M, 12, M, 12))
        custom = button("Custom Colour…", "row")
        custom.clicked.connect(self._custom)
        colors_section.add(custom)
        self.add(colors_section)

        self.productive = ToggleSwitch(category.is_productive if category else True)
        self.archived = ToggleSwitch(category.is_archived if category else False)
        flags = Section(footer="Time in unproductive categories lowers the score. Archived categories are "
                               "hidden from the timer but kept in history.")
        flags.add(form_row("Productive", self.productive))
        if category:
            flags.add(form_row("Archived", self.archived))
        self.add(flags)
        self._sync_swatches()

    def _pick(self, hex_color: str) -> None:
        self.color = hex_color
        self._sync_swatches()

    def _sync_swatches(self) -> None:
        for swatch in self.swatches:
            swatch.setChecked(swatch.hex_color.upper() == self.color.upper())
            swatch.update()
        self.preview.set_color(self.color)

    def _custom(self) -> None:
        name = self.name_edit.text().strip() or "category"
        color = QColorDialog.getColor(QColor(self.color), self, f"Colour of {name}")
        if color.isValid():
            self.color = color.name()
            self.swatches[-1].hex_color = self.color
            self._sync_swatches()

    def on_confirm(self) -> None:
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "DAPPP", "Please enter a name.")
            return
        category = self.category
        if category and self.archived.isChecked() and not category.is_archived:
            active = [c for c in self.siblings if not c.is_archived]
            if len(active) <= 1:
                QMessageBox.information(self, "DAPPP", "At least one category must stay active.")
                return
            running = self.controller.sessions.current()
            if running and running.category_id == category.id:
                QMessageBox.information(self, "DAPPP", "This category is used by the running session.")
                return
        try:
            if category is None:
                self.controller.db.categories.add(name, self.color, is_productive=self.productive.isChecked())
            else:
                category.name = name
                category.color = self.color
                category.is_productive = self.productive.isChecked()
                category.is_archived = self.archived.isChecked()
                self.controller.db.categories.update(category)
        except sqlite3.IntegrityError:
            QMessageBox.warning(self, "DAPPP", f"A category named “{name}” already exists.")
            return
        self.controller.notify_changed()
        self.accept()


class SettingsWindow(QWidget):
    def __init__(self, controller: AppController):
        super().__init__()
        self.controller = controller
        self.setWindowTitle("Settings – DAPPP")
        self.resize(theme.WINDOW_WIDTH, 780)
        self._categories: list[Category] = []

        self.screen_body = Screen("Settings")
        self.categories_section = Section("Categories")

        self.threshold_spin = QSpinBox()
        self.threshold_spin.setProperty("inline", True)
        self.threshold_spin.setRange(0, 200)
        self.threshold_spin.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self.threshold_spin.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.threshold_spin.setFixedWidth(72)
        self.threshold_spin.valueChanged.connect(self._on_threshold_changed)
        streak_section = Section("Streak", footer="A day keeps the streak when its score is at least this value.")
        streak_section.add(form_row("Minimum score", self.threshold_spin))

        data_section = Section("Data", footer="All data stays on this computer.")
        path_row = Row("Database", compact_path(controller.db.path))
        path_row.subtitle_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        path_row.subtitle_label.setProperty("role", "footnote")
        path_row.setToolTip(str(controller.db.path))
        data_section.add(path_row)

        self.screen_body.add(self.categories_section)
        self.screen_body.add(streak_section)
        self.screen_body.add(data_section)
        self.screen_body.finish()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.screen_body)

        controller.data_changed.connect(self.refresh)
        self.refresh()

    # ------------------------------------------------------------ refresh

    def refresh(self) -> None:
        self._categories = self.controller.categories(include_archived=True)
        card = self.categories_section.card
        card.clear()
        for category in self._categories:
            details = "Productive" if category.is_productive else "Unproductive"
            if category.is_archived:
                details += " · Archived"
            card.add(
                Row(category.name, details, leading=ColorDot(category.color, 12), chevron=True,
                    title_tone="secondary" if category.is_archived else None,
                    on_click=lambda c=category: self._edit(c)),
                M + 24,
            )
        add = button("Add Category", "row")
        add.clicked.connect(self._add_category)
        card.add(add, M + 24)

        self.threshold_spin.blockSignals(True)
        self.threshold_spin.setValue(int(self.controller.db.settings.get("streak_threshold")))
        self.threshold_spin.blockSignals(False)

    # ------------------------------------------------------------ actions

    def _edit(self, category: Category) -> None:
        CategorySheet(self.controller, category, self._categories, self).exec()

    def _add_category(self) -> None:
        CategorySheet(self.controller, None, self._categories, self).exec()

    def _on_threshold_changed(self, value: int) -> None:
        self.controller.db.settings.set("streak_threshold", value)
        self.controller.notify_changed()
