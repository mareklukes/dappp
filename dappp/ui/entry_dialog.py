"""Sheet for adding or editing an entry (from - to, category, description)."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from PySide6.QtCore import QDateTime, QSize
from PySide6.QtWidgets import (
    QComboBox,
    QDateTimeEdit,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QWidget,
)

from dappp.app.controller import AppController
from dappp.core.models import Session
from dappp.core.session_service import SessionError
from dappp.core.timeutils import format_duration
from dappp.ui import theme
from dappp.ui.components import Section, Sheet, button, form_row

DATETIME_FORMAT = "d MMM yyyy   HH:mm"
M = theme.MARGIN


def to_qdatetime(value: datetime) -> QDateTime:
    local = value.astimezone()
    return QDateTime(local.date(), local.time().replace(second=0, microsecond=0))


def from_qdatetime(value: QDateTime) -> datetime:
    """QDateTimeEdit shows local time; convert to an aware datetime."""
    return value.toPython().replace(second=0, microsecond=0).astimezone()


class EntryDialog(Sheet):
    def __init__(
        self,
        controller: AppController,
        day: date,
        session: Session | None = None,
        parent: QWidget | None = None,
    ):
        super().__init__("Edit Entry" if session else "New Entry", "Save" if session else "Add", parent)
        self.controller = controller
        self.session = session

        self.start_edit = QDateTimeEdit()
        self.end_edit = QDateTimeEdit()
        for edit in (self.start_edit, self.end_edit):
            edit.setProperty("inline", True)
            edit.setDisplayFormat(DATETIME_FORMAT)
            edit.setButtonSymbols(QDateTimeEdit.ButtonSymbols.NoButtons)
            edit.setCalendarPopup(False)

        self.category_combo = QComboBox()
        self.category_combo.setProperty("inline", "value")
        self.category_combo.setIconSize(QSize(10, 10))
        categories = controller.categories(include_archived=session is not None)
        for category in categories:
            if category.is_archived and (session is None or category.id != session.category_id):
                continue
            self.category_combo.addItem(theme.color_icon(category.color), category.name, category.id)

        self.description_edit = QLineEdit()
        self.description_edit.setProperty("inline", True)
        self.description_edit.setPlaceholderText("Description (optional)")

        if session:
            self.start_edit.setDateTime(to_qdatetime(session.start_at))
            self.end_edit.setDateTime(to_qdatetime(session.end_at))
            self.category_combo.setCurrentIndex(self.category_combo.findData(session.category_id))
            self.description_edit.setText(session.description)
        else:
            # Default: one hour ending now (today) or 9:00-10:00 on another day.
            if day == controller.today():
                end = datetime.now().replace(second=0, microsecond=0)
                start = end - timedelta(hours=1)
            else:
                start = datetime.combine(day, time(9, 0))
                end = start + timedelta(hours=1)
            self.start_edit.setDateTime(QDateTime(start.date(), start.time()))
            self.end_edit.setDateTime(QDateTime(end.date(), end.time()))
            if controller.selected_category_id is not None:
                index = self.category_combo.findData(controller.selected_category_id)
                self.category_combo.setCurrentIndex(max(0, index))

        self.time_section = Section("Time")
        self.time_section.add(form_row("Starts", self.start_edit))
        self.time_section.add(form_row("Ends", self.end_edit))
        self.duration_label = theme.text_label("", "body", "secondary")
        self.time_section.add(form_row("Duration", self.duration_label))

        details = Section("Details")
        details.add(form_row("Category", self.category_combo))
        description_row = QWidget()
        description_layout = QHBoxLayout(description_row)
        description_layout.setContentsMargins(M, 0, M, 0)
        description_layout.addWidget(self.description_edit)
        details.add(description_row)

        self.add(self.time_section)
        self.add(details)

        if session:
            delete_section = Section()
            delete = button("Delete Entry", "row", tone="red")
            delete.clicked.connect(self._delete)
            delete_section.add(delete)
            self.add(delete_section)

        self.start_edit.dateTimeChanged.connect(self._update_duration)
        self.end_edit.dateTimeChanged.connect(self._update_duration)
        self._update_duration()

    def _update_duration(self) -> None:
        start = from_qdatetime(self.start_edit.dateTime())
        end = from_qdatetime(self.end_edit.dateTime())
        seconds = (end - start).total_seconds()
        valid = seconds > 0
        self.duration_label.setText(format_duration(seconds) if valid else "Ends before it starts")
        self.duration_label.setProperty("tone", "secondary" if valid else "red")
        self.duration_label.style().unpolish(self.duration_label)
        self.duration_label.style().polish(self.duration_label)
        self.confirm_button.setEnabled(valid)

    def on_confirm(self) -> None:
        self._save()

    def _save(self) -> None:
        start = from_qdatetime(self.start_edit.dateTime())
        end = from_qdatetime(self.end_edit.dateTime())
        category_id = self.category_combo.currentData()
        description = self.description_edit.text()
        service = self.controller.sessions
        exclude_id = self.session.id if self.session else None

        try:
            service.validate_entry(start, end)
        except SessionError as error:
            QMessageBox.warning(self, "DAPPP", str(error))
            return

        overlaps = service.overlapping_entries(start, end, exclude_id)
        if overlaps:
            answer = QMessageBox.question(
                self,
                "Overlapping entries",
                f"This entry overlaps {len(overlaps)} other entr{'y' if len(overlaps) == 1 else 'ies'}. "
                "The overlapping time would be counted twice.\n\nSave anyway?",
            )
            if answer != QMessageBox.StandardButton.Yes:
                return

        try:
            if self.session:
                service.update_entry(self.session.id, category_id, start, end, description)
            else:
                service.add_entry(category_id, start, end, description)
        except SessionError as error:
            QMessageBox.warning(self, "DAPPP", str(error))
            return
        self.controller.notify_changed()
        self.accept()

    def _delete(self) -> None:
        if self.session is None:
            return
        answer = QMessageBox.question(self, "Delete entry", "Delete this entry? This can't be undone.")
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.controller.sessions.delete_entry(self.session.id)
        except SessionError as error:
            QMessageBox.warning(self, "DAPPP", str(error))
            return
        self.controller.notify_changed()
        self.accept()
