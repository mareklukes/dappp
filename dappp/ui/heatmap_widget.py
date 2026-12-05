"""Activity heatmap.

Two layouts share the same data and colours (grey = no data, light green =
worse, saturated green = better):

- "calendar": weeks are rows and weekdays columns, like a month in the iOS
  Calendar app, with the day number in each cell. Used on the main window.
- "github": weeks are columns and weekdays rows (Monday on top), like GitHub
  activity. Used in History for long periods.
"""

from __future__ import annotations

from datetime import date, timedelta

from PySide6.QtCore import QPoint, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QHBoxLayout, QSizePolicy, QToolTip, QWidget

from dappp.core.timeutils import local_today
from dappp.ui import theme
from dappp.ui.style import notifier

WEEKDAYS = ["M", "T", "W", "T", "F", "S", "S"]
MAX_CALENDAR_CELL = 34  # calendar cells stop growing here and the grid is centred
PAD = 4  # room around the grid for today's ring
GITHUB_WEEKDAY_LABELS = {0: "Mon", 2: "Wed", 4: "Fri"}


class HeatmapWidget(QWidget):
    """Draws one rounded square per day. Emits `day_clicked(date)` on click."""

    day_clicked = Signal(object)  # datetime.date

    def __init__(self, cell_size: int = 16, gap: int = 3, layout: str = "github",
                 parent: QWidget | None = None):
        super().__init__(parent)
        self.cell = cell_size
        self.gap = gap
        self.mode = layout
        self.fit_width = layout == "calendar"  # calendar cells grow to the available width
        if layout == "calendar":
            self.left_margin, self.top_margin = 0, 22  # weekday letters on top
        else:
            self.left_margin, self.top_margin = 32, 20  # weekday labels left, months on top
        today = local_today()
        self._first = today - timedelta(days=29)
        self._last = today
        self._scores: dict[date, float | None] = {}
        self.setMouseTracking(True)
        if self.fit_width:
            self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        notifier.changed.connect(self.update)

    # ------------------------------------------------------------ data

    def set_data(self, first: date, last: date, scores: dict[date, float | None]) -> None:
        """Show days first..last with the given scores."""
        self._first, self._last, self._scores = first, last, scores
        self.updateGeometry()
        self.update()

    # ---------------------------------------------------------- geometry

    @property
    def _grid_start(self) -> date:
        """Monday of the week that contains the first day."""
        return self._first - timedelta(days=self._first.weekday())

    def _weeks(self) -> int:
        return (self._last - self._grid_start).days // 7 + 1

    def _cell_size(self, width: int | None = None) -> float:
        if not self.fit_width:
            return float(self.cell)
        width = self.width() if width is None else width
        return min(MAX_CALENDAR_CELL, max(float(self.cell), (width - 2 * PAD - 6 * self.gap) / 7))

    def _origin_x(self) -> float:
        """Left edge of the grid (the calendar grid is centred)."""
        if self.mode != "calendar":
            return self.left_margin
        grid = 7 * self._cell_size() + 6 * self.gap
        return max(PAD, (self.width() - grid) / 2)

    def _step(self) -> float:
        return self._cell_size() + self.gap

    def _position(self, day: date) -> tuple[int, int]:
        """(column, row) of a day."""
        week, weekday = divmod((day - self._grid_start).days, 7)
        return (weekday, week) if self.mode == "calendar" else (week, weekday)

    def _cell_rect(self, day: date) -> QRectF:
        column, row = self._position(day)
        size = self._cell_size()
        return QRectF(self._origin_x() + column * self._step(), self.top_margin + row * self._step(), size, size)

    def _day_at(self, pos: QPoint) -> date | None:
        x = pos.x() - self._origin_x()
        y = pos.y() - self.top_margin
        if x < 0 or y < 0:
            return None
        step, size = self._step(), self._cell_size()
        column, row = int(x // step), int(y // step)
        if x - column * step >= size or y - row * step >= size:
            return None
        week, weekday = (row, column) if self.mode == "calendar" else (column, row)
        if weekday > 6:
            return None
        day = self._grid_start + timedelta(days=week * 7 + weekday)
        return day if self._first <= day <= self._last else None

    def sizeHint(self) -> QSize:
        if self.mode == "calendar":
            width = self.left_margin + 7 * self.cell + 6 * self.gap
            return QSize(width, self.heightForWidth(width))
        width = self.left_margin + self._weeks() * self._step() - self.gap + 22  # last month label
        height = self.top_margin + 7 * self._step() - self.gap + PAD
        return QSize(int(width), int(height))

    def hasHeightForWidth(self) -> bool:
        return self.fit_width

    def heightForWidth(self, width: int) -> int:
        size = self._cell_size(width)
        return int(self.top_margin + self._weeks() * (size + self.gap) - self.gap + PAD)

    def minimumSizeHint(self) -> QSize:
        if self.fit_width:
            return QSize(self.left_margin + 7 * self.cell + 6 * self.gap, self.heightForWidth(0))
        return self.sizeHint()

    def resizeEvent(self, event) -> None:
        if self.fit_width:
            self.setFixedHeight(self.heightForWidth(self.width()))
        super().resizeEvent(event)

    # ---------------------------------------------------------- painting

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        secondary = theme.color("secondary")
        painter.setPen(secondary)
        if self.mode == "calendar":
            self._paint_calendar_labels(painter)
        else:
            self._paint_github_labels(painter)

        today = local_today()
        size = self._cell_size()
        radius = max(3.0, size * (0.3 if self.mode == "calendar" else 0.22))
        colors = theme.level_colors()
        number_font = theme.font("caption2" if size < 34 else "footnote", 500)
        day = self._first
        while day <= self._last:
            rect = self._cell_rect(day)
            level = theme.score_level(self._scores.get(day))
            fill = colors[level]
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(fill)
            painter.drawRoundedRect(rect, radius, radius)
            if self.mode == "calendar":
                painter.setFont(number_font)
                painter.setPen(self._text_on(fill, level))
                painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, str(day.day))
            if day == today:
                pen = QPen(theme.color("accent"))
                pen.setWidthF(2.0)
                painter.setPen(pen)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRoundedRect(rect.adjusted(-2.5, -2.5, 2.5, 2.5), radius + 2, radius + 2)
            day += timedelta(days=1)
        painter.end()

    @staticmethod
    def _text_on(fill: QColor, level: int) -> QColor:
        """Grey on empty days, deep green on tinted tiles, white on strong ones."""
        if level == 0:
            return theme.color("secondary")
        if level >= 4 or theme.is_dark_mode():
            return QColor("#FFFFFF")
        return theme.blend(QColor("#0B3D1C"), theme.color("green"), 0.8)

    def _paint_calendar_labels(self, painter: QPainter) -> None:
        painter.setFont(theme.font("caption2", 600))
        for column, letter in enumerate(WEEKDAYS):
            x = self._origin_x() + column * self._step()
            painter.drawText(QRectF(x, 0, self._cell_size(), self.top_margin - 6),
                             Qt.AlignmentFlag.AlignCenter, letter)

    def _paint_github_labels(self, painter: QPainter) -> None:
        painter.setFont(theme.font("caption2"))
        for row, label in GITHUB_WEEKDAY_LABELS.items():
            rect = QRectF(0, self.top_margin + row * self._step(), self.left_margin - 6, self.cell)
            painter.drawText(rect, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, label)
        last_label_end = -1.0
        for column in range(self._weeks()):
            week_start = self._grid_start + timedelta(days=column * 7)
            visible = [d for d in (week_start + timedelta(days=i) for i in range(7))
                       if self._first <= d <= self._last]
            if not visible:
                continue
            first_of_month = next((d for d in visible if d.day == 1), None)
            if column == 0 or first_of_month:
                label_day = first_of_month or visible[0]
                x = self.left_margin + column * self._step()
                if x > last_label_end:
                    text = label_day.strftime("%b")
                    painter.drawText(QRectF(x, 0, 40, self.top_margin - 6),
                                     Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom, text)
                    last_label_end = x + painter.fontMetrics().horizontalAdvance(text) + 6

    # ------------------------------------------------------------- mouse

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        pos = event.position().toPoint()
        day = self._day_at(pos)
        if day is None:
            QToolTip.hideText()
            self.unsetCursor()
            return
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        score = self._scores.get(day)
        score_text = "No data" if score is None else f"Score {score:.0f}"
        QToolTip.showText(
            event.globalPosition().toPoint(),
            f"{day.strftime('%a %d %b %Y')} · {score_text}",
            self,
            self._cell_rect(day).toRect(),
        )

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            day = self._day_at(event.position().toPoint())
            if day is not None:
                self.day_clicked.emit(day)


class _LegendSwatch(QWidget):
    def __init__(self, level: int, size: int = 10):
        super().__init__()
        self.level = level
        self.setFixedSize(size, size)
        notifier.changed.connect(self.update)

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(theme.level_colors()[self.level])
        painter.drawRoundedRect(QRectF(self.rect()), 2.5, 2.5)
        painter.end()


class HeatmapLegend(QWidget):
    """'Less ■■■■■ More' legend under the heatmap."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)
        layout.addStretch()
        layout.addWidget(theme.text_label("Less", "caption", "secondary"))
        layout.addSpacing(3)
        for level in range(0, 6):
            layout.addWidget(_LegendSwatch(level))
        layout.addSpacing(3)
        layout.addWidget(theme.text_label("More", "caption", "secondary"))
