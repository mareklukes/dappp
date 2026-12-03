"""Entries window: list of entries for a day, add / edit / delete."""

from __future__ import annotations

from datetime import date, timedelta

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QDateEdit,
    QHBoxLayout,
    QHeaderView,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from dappp.app.controller import AppController
from dappp.core.models import SessionMode
from dappp.core.session_service import SessionError
from dappp.core.timeutils import format_duration
from dappp.ui import theme
from dappp.ui.day_detail_dialog import session_rows
from dappp.ui.entry_dialog import EntryDialog

COLUMNS = ["From", "To", "Duration", "Category", "Description", "Source"]


class EntriesWindow(QWidget):
    def __init__(self, controller: AppController):
        super().__init__()
        self.controller = controller
        self.setWindowTitle("Entries – DAPPP")
        self.resize(720, 460)
        self._session_ids: list[int] = []

        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("ddd dd.MM.yyyy")
        self.date_edit.setDate(QDate(controller.today()))
        self.date_edit.dateChanged.connect(self.refresh)
        previous_button = QPushButton("◀")
        previous_button.setToolTip("Previous day")
        previous_button.clicked.connect(lambda: self._shift_day(-1))
        next_button = QPushButton("▶")
        next_button.setToolTip("Next day")
        next_button.clicked.connect(lambda: self._shift_day(1))
        today_button = QPushButton("Today")
        today_button.clicked.connect(lambda: self.set_day(self.controller.today()))

        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.doubleClicked.connect(self._edit)
        self.table.itemSelectionChanged.connect(self._update_buttons)

        self.total_label = theme.muted_label()

        add_button = QPushButton("Add entry…")
        add_button.clicked.connect(self._add)
        self.edit_button = QPushButton("Edit…")
        self.edit_button.clicked.connect(self._edit)
        self.delete_button = QPushButton("Delete")
        self.delete_button.clicked.connect(self._delete)

        top = QHBoxLayout()
        top.addWidget(previous_button)
        top.addWidget(self.date_edit)
        top.addWidget(next_button)
        top.addWidget(today_button)
        top.addStretch()

        bottom = QHBoxLayout()
        bottom.addWidget(self.total_label)
        bottom.addStretch()
        bottom.addWidget(add_button)
        bottom.addWidget(self.edit_button)
        bottom.addWidget(self.delete_button)

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.table, 1)
        layout.addLayout(bottom)

        controller.data_changed.connect(self.refresh)
        self.refresh()

    # ------------------------------------------------------------ data

    def day(self) -> date:
        return self.date_edit.date().toPython()

    def set_day(self, day: date) -> None:
        self.date_edit.setDate(QDate(day))

    def _shift_day(self, days: int) -> None:
        self.set_day(self.day() + timedelta(days=days))

    def refresh(self) -> None:
        categories = self.controller.category_map()
        rows = session_rows(self.controller, self.day())
        self._session_ids = [session.id for session, *_ in rows]
        self.table.setRowCount(len(rows))
        total = 0.0
        for r, (session, start_text, end_text, seconds) in enumerate(rows):
            total += seconds
            category = categories.get(session.category_id)
            source = str(session.source)
            if session.mode == SessionMode.TRESTACI:
                source += " · Trestací mode"
            values = [
                start_text,
                end_text,
                format_duration(seconds),
                category.name if category else "?",
                session.description,
                source,
            ]
            for c, value in enumerate(values):
                item = QTableWidgetItem(value)
                if c == 3 and category:
                    item.setIcon(theme.color_icon(category.color))
                self.table.setItem(r, c, item)
        self.table.resizeColumnsToContents()
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.total_label.setText(f"{len(rows)} entries · {format_duration(total)}")
        self._update_buttons()

    def _selected_session_id(self) -> int | None:
        row = self.table.currentRow()
        if not self.table.selectedItems() or row < 0 or row >= len(self._session_ids):
            return None
        return self._session_ids[row]

    def _update_buttons(self) -> None:
        session_id = self._selected_session_id()
        session = self.controller.db.sessions.get(session_id) if session_id else None
        editable = session is not None and not session.is_running
        self.edit_button.setEnabled(editable)
        self.delete_button.setEnabled(editable)

    # ------------------------------------------------------------ actions

    def _add(self) -> None:
        EntryDialog(self.controller, self.day(), parent=self).exec()

    def _edit(self) -> None:
        session_id = self._selected_session_id()
        session = self.controller.db.sessions.get(session_id) if session_id else None
        if session is None:
            return
        if session.is_running:
            QMessageBox.information(self, "DAPPP", "Stop the running session before editing it.")
            return
        EntryDialog(self.controller, self.day(), session, parent=self).exec()

    def _delete(self) -> None:
        session_id = self._selected_session_id()
        if session_id is None:
            return
        answer = QMessageBox.question(self, "Delete entry", "Delete the selected entry?")
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.controller.sessions.delete_entry(session_id)
        except SessionError as error:
            QMessageBox.warning(self, "DAPPP", str(error))
            return
        self.controller.notify_changed()
