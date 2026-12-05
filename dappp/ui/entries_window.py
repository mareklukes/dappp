"""Entries window: the entries of one day; tap one to edit it, + to add one."""

from __future__ import annotations

from datetime import date, timedelta

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QCalendarWidget,
    QHBoxLayout,
    QMenu,
    QMessageBox,
    QVBoxLayout,
    QWidget,
    QWidgetAction,
)

from dappp.app.controller import AppController
from dappp.core.timeutils import format_duration
from dappp.ui import theme
from dappp.ui.components import Card, IconButton, Screen, Section, button
from dappp.ui.day_detail_dialog import entry_row, session_rows
from dappp.ui.entry_dialog import EntryDialog

M = theme.MARGIN


class EntriesWindow(QWidget):
    def __init__(self, controller: AppController):
        super().__init__()
        self.controller = controller
        self.setWindowTitle("Entries – DAPPP")
        self.resize(theme.WINDOW_WIDTH, 760)
        self._day = controller.today()

        self.screen_body = Screen("Entries")
        today_button = button("Today", "plain")
        today_button.clicked.connect(lambda: self.set_day(self.controller.today()))
        self.screen_body.bar_left.addWidget(today_button)
        self.screen_body.bar_left.addStretch()
        add_button = IconButton("plus", "accent", 22, "Add entry")
        add_button.clicked.connect(self._add)
        self.screen_body.bar_right.addWidget(add_button)

        # --- day switcher: ‹  Friday, 4 December  ›
        previous_button = IconButton("chevron.left", "accent", 20, "Previous day")
        previous_button.clicked.connect(lambda: self._shift_day(-1))
        next_button = IconButton("chevron.right", "accent", 20, "Next day")
        next_button.clicked.connect(lambda: self._shift_day(1))
        self.date_button = button("", "plain", strong=True)
        self.date_button.setToolTip("Choose a day")
        self.date_button.clicked.connect(self._pick_day)
        switcher = Card()
        row = QWidget()
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(4, 0, 4, 0)
        row_layout.addWidget(previous_button)
        row_layout.addWidget(self.date_button, 1)
        row_layout.addWidget(next_button)
        switcher.add(row)

        self.list_section = Section("Entries")
        self.screen_body.add(switcher)
        self.screen_body.add(self.list_section)
        self.screen_body.finish()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.screen_body)

        controller.data_changed.connect(self.refresh)
        self.refresh()

    # ------------------------------------------------------------ data

    def day(self) -> date:
        return self._day

    def set_day(self, day: date) -> None:
        self._day = day
        self.refresh()

    def _shift_day(self, days: int) -> None:
        self.set_day(self.day() + timedelta(days=days))

    def _pick_day(self) -> None:
        menu = QMenu(self)
        calendar = QCalendarWidget()
        calendar.setGridVisible(False)
        calendar.setVerticalHeaderFormat(QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
        calendar.setSelectedDate(QDate(self._day))
        calendar.setFirstDayOfWeek(Qt.DayOfWeek.Monday)
        action = QWidgetAction(menu)
        action.setDefaultWidget(calendar)
        menu.addAction(action)
        calendar.clicked.connect(lambda d: (menu.close(), self.set_day(d.toPython())))
        menu.exec(self.date_button.mapToGlobal(self.date_button.rect().bottomLeft()))

    def refresh(self) -> None:
        today = self.controller.today()
        day = self._day
        if day == today:
            label = "Today"
        elif day == today - timedelta(days=1):
            label = "Yesterday"
        else:
            label = theme.short_date(day, year=day.year != today.year, weekday=True)
        self.date_button.setText(label)

        categories = self.controller.category_map()
        rows = session_rows(self.controller, day)
        card = self.list_section.card
        card.clear()
        total = 0.0
        for session, start_text, end_text, seconds in rows:
            total += seconds
            card.add(
                entry_row(session, start_text, end_text, seconds, categories.get(session.category_id),
                          on_click=lambda s=session.id: self._edit(s)),
                M + 22,
            )
        if not rows:
            empty = QVBoxLayout()
            empty.setSpacing(4)
            title = theme.text_label("No Entries", "headline")
            title.setAlignment(Qt.AlignmentFlag.AlignCenter)
            hint = theme.text_label("Tracked time and entries you add will show up here.", "subhead",
                                    "secondary", wrap=True)
            hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
            add = button("Add Entry", "plain")
            add.clicked.connect(self._add)
            empty.addWidget(title)
            empty.addWidget(hint)
            empty.addWidget(add, 0, Qt.AlignmentFlag.AlignCenter)
            card.add_padded(empty, (M, 24, M, 12))
            self.list_section.set_footer("")
        else:
            count = len(rows)
            self.list_section.set_footer(f"{count} {'entry' if count == 1 else 'entries'} · {format_duration(total)}")

    # ------------------------------------------------------------ actions

    def _add(self) -> None:
        EntryDialog(self.controller, self.day(), parent=self).exec()

    def _edit(self, session_id: int) -> None:
        session = self.controller.db.sessions.get(session_id)
        if session is None:
            return
        if session.is_running:
            QMessageBox.information(self, "DAPPP", "Stop the running session before editing it.")
            return
        EntryDialog(self.controller, self.day(), session, parent=self).exec()
