"""Detail of one day: score breakdown, time per category, goals and entries."""

from __future__ import annotations

from datetime import date
from typing import Callable

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QDialog, QHBoxLayout, QVBoxLayout, QWidget

from dappp.app.controller import AppController
from dappp.core.timeutils import day_range_utc, format_duration
from dappp.ui import theme
from dappp.ui.components import ColorDot, Icon, Row, Screen, Section, button, clear_layout  # noqa: F401
from dappp.ui.style import notifier

M = theme.MARGIN


def session_rows(controller: AppController, day: date):
    """Sessions that touch the given day, as (session, start text, end text, seconds that day)."""
    start_utc, end_utc = day_range_utc(day, day)
    now = controller.sessions.now()
    rows = []
    for session in controller.db.sessions.overlapping(start_utc, end_utc):
        start = session.start_at.astimezone()
        end = session.end_at.astimezone() if session.end_at else None
        start_text = start.strftime("%H:%M") if start.date() == day else f"{theme.short_date(start)} {start:%H:%M}"
        if end is None:
            end_text = "now"
        else:
            end_text = end.strftime("%H:%M") if end.date() == day else f"{theme.short_date(end)} {end:%H:%M}"
        rows.append((session, start_text, end_text, session.active_seconds(now)))
    return rows


def entry_row(session, start_text: str, end_text: str, seconds: float, category, on_click=None) -> Row:
    """One time entry as a list row: description, time range and category, duration."""
    name = category.name if category else "Unknown"
    title = session.description or name
    subtitle = f"{start_text} – {end_text}" + ("" if not session.description else f" · {name}")
    dot = ColorDot(category.color if category else "#8E8E93", 10)
    return Row(title, subtitle, leading=dot, trailing=format_duration(seconds), chevron=on_click is not None,
               on_click=on_click)


class ColorBar(QWidget):
    """Thin horizontal bar in a category colour; `fraction` 0-1 of the width is filled."""

    def __init__(self, fraction: float, color: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.fraction = max(0.0, min(1.0, fraction))
        self.color = QColor(color)
        self.setFixedHeight(6)
        self.setMinimumWidth(60)
        notifier.changed.connect(self.update)

    def sizeHint(self) -> QSize:
        return QSize(120, 6)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(theme.color("fill_strong"))
        painter.drawRoundedRect(QRectF(self.rect()), 3, 3)
        filled = QRectF(0, 0, max(6.0, self.width() * self.fraction), self.height())
        if self.fraction > 0:
            painter.setBrush(self.color)
            painter.drawRoundedRect(filled, 3, 3)
        painter.end()


class DayDetailDialog(QDialog):
    def __init__(
        self,
        controller: AppController,
        day: date,
        open_entries: Callable[[date], None] | None = None,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.controller = controller
        self.day = day
        self.setWindowTitle(theme.long_date(day))
        self.resize(theme.WINDOW_WIDTH, 800)

        subtitle = day.strftime("%A") + ("" if day.year == controller.today().year else f", {day.year}")
        self.screen_body = Screen(f"{day.day} {day.strftime('%B')}", subtitle)
        done = button("Done", "plain", strong=True)
        done.clicked.connect(self.close)
        self.screen_body.bar_right.addWidget(done)
        if open_entries:
            edit = button("Edit", "plain")
            edit.clicked.connect(lambda: open_entries(self.day))
            self.screen_body.bar_left.addWidget(edit)
            self.screen_body.bar_left.addStretch()

        self.score_section = Section("Score")
        self.categories_section = Section("Time by category")
        self.goals_section = Section("Standing goals")
        self.entries_section = Section("Entries")
        for section in (self.score_section, self.categories_section, self.goals_section, self.entries_section):
            self.screen_body.add(section)
        self.screen_body.finish()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.screen_body)

        controller.data_changed.connect(self.refresh)
        self.refresh()

    def refresh(self) -> None:
        summary = self.controller.summaries.summary(self.day)
        categories = self.controller.category_map()

        # --- score
        card = self.score_section.card
        card.clear()
        value = theme.text_label(theme.format_score(summary.score.total if summary.score else None), "largeTitle")
        caption = theme.text_label("of 100" if summary.score else "no tracked time", "subhead", "secondary")
        top = QHBoxLayout()
        top.setSpacing(6)
        top.addWidget(value, 0, Qt.AlignmentFlag.AlignBaseline)
        top.addWidget(caption, 0, Qt.AlignmentFlag.AlignBaseline)
        top.addStretch()
        card.add_padded(top, (M, 10, M, 10))
        score = summary.score
        if score:
            productive = summary.productive_seconds / summary.total_seconds * 100 if summary.total_seconds else 0
            card.add(Row("Productive time", trailing=f"{productive:.0f} %"))
            if summary.goals:
                card.add(Row("Standing goals", trailing=f"{summary.goals_done} of {len(summary.goals)} done"))
            if score.bonus:
                card.add(Row("Bonus", trailing=f"+{score.bonus:g}"))
            if score.penalty:
                card.add(Row("Penalty", trailing=f"−{score.penalty:g}"))
            footer = ("Score = 70 % productive time + 30 % standing goals." if summary.goals
                      else "No standing goals that day, so time counts 100 %.")
            value.setToolTip("\n".join(score.explanation))
        else:
            footer = "Days without tracked time have no score."
        self.score_section.set_footer(footer)

        # --- time per category, longest first
        card = self.categories_section.card
        card.clear()
        total = summary.total_seconds or 1
        items = sorted(summary.seconds_by_category.items(), key=lambda kv: -kv[1])
        if not items:
            card.add_padded(theme.text_label("Nothing tracked.", "subhead", "secondary"), (M, 12, M, 12))
        for category_id, seconds in items:
            category = categories.get(category_id)
            row = QWidget()
            row.setMinimumHeight(theme.ROW_HEIGHT)
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(M, 0, M, 0)
            row_layout.setSpacing(12)
            row_layout.addWidget(ColorDot(category.color if category else "#8E8E93", 10))
            name = theme.text_label(category.name if category else "Unknown", "body")
            name.setFixedWidth(110)
            row_layout.addWidget(name)
            row_layout.addWidget(ColorBar(seconds / total, category.color if category else "#8E8E93"), 1)
            duration = theme.text_label(format_duration(seconds), "subhead", "secondary")
            duration.setMinimumWidth(76)
            duration.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            row_layout.addWidget(duration)
            card.add(row, M + 22)

        # --- goals
        card = self.goals_section.card
        card.clear()
        if not summary.goals:
            card.add_padded(theme.text_label("No standing goals for this day.", "subhead", "secondary"),
                            (M, 12, M, 12))
        for progress in summary.goals:
            mark = Icon("check.circle" if progress.done else "circle", "green" if progress.done else "tertiary", 22)
            trailing = None
            if progress.is_automatic:
                trailing = f"{progress.current_minutes:.0f} / {progress.target_minutes} min"
            card.add(Row(progress.goal.title, leading=mark, trailing=trailing), M + 34)

        # --- entries
        card = self.entries_section.card
        card.clear()
        rows = session_rows(self.controller, self.day)
        if not rows:
            card.add_padded(theme.text_label("No entries.", "subhead", "secondary"), (M, 12, M, 12))
        for session, start_text, end_text, seconds in rows:
            card.add(entry_row(session, start_text, end_text, seconds, categories.get(session.category_id)),
                     M + 22)
