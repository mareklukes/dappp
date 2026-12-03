"""Dialog for adding or editing an entry (from - to, category, description)."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from PySide6.QtCore import QDateTime
from PySide6.QtWidgets import (
    QComboBox,
    QDateTimeEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QMessageBox,
    QWidget,
)

from dappp.app.controller import AppController
from dappp.core.models import Session
from dappp.core.session_service import SessionError
from dappp.core.timeutils import format_duration
from dappp.ui import theme

DATETIME_FORMAT = "dd.MM.yyyy HH:mm"


def to_qdatetime(value: datetime) -> QDateTime:
    local = value.astimezone()
    return QDateTime(local.date(), local.time().replace(second=0, microsecond=0))


def from_qdatetime(value: QDateTime) -> datetime:
    """QDateTimeEdit shows local time; convert to an aware datetime."""
    return value.toPython().replace(second=0, microsecond=0).astimezone()


class EntryDialog(QDialog):
    def __init__(
        self,
        controller: AppController,
        day: date,
        session: Session | None = None,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.controller = controller
        self.session = session
        self.setWindowTitle("Edit entry" if session else "Add entry")

        self.start_edit = QDateTimeEdit()
        self.end_edit = QDateTimeEdit()
        for edit in (self.start_edit, self.end_edit):
            edit.setCalendarPopup(True)
            edit.setDisplayFormat(DATETIME_FORMAT)

        self.category_combo = QComboBox()
        categories = controller.categories(include_archived=session is not None)
        for category in categories:
            if category.is_archived and (session is None or category.id != session.category_id):
                continue
            self.category_combo.addItem(theme.color_icon(category.color), category.name, category.id)

        self.description_edit = QLineEdit()
        self.description_edit.setPlaceholderText("Optional")
        self.duration_label = theme.muted_label()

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

        self.start_edit.dateTimeChanged.connect(self._update_duration)
        self.end_edit.dateTimeChanged.connect(self._update_duration)
        self._update_duration()

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)

        form = QFormLayout(self)
        form.addRow("From:", self.start_edit)
        form.addRow("To:", self.end_edit)
        form.addRow("", self.duration_label)
        form.addRow("Category:", self.category_combo)
        form.addRow("Description:", self.description_edit)
        form.addRow(buttons)

    def _update_duration(self) -> None:
        start = from_qdatetime(self.start_edit.dateTime())
        end = from_qdatetime(self.end_edit.dateTime())
        seconds = (end - start).total_seconds()
        self.duration_label.setText(f"Duration: {format_duration(seconds)}" if seconds > 0 else "Invalid range")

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
