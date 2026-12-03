"""GitHub-style activity heatmap.

Columns are weeks, rows are days of the week (Monday on top). The colour of a
day depends on its score: grey = no data, light = worse, saturated = better.
"""

from __future__ import annotations

from datetime import date, timedelta

from PySide6.QtCore import QPoint, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QMouseEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QToolTip, QWidget

from dappp.core.timeutils import local_today
from dappp.ui import theme

WEEKDAY_LABELS = {0: "Mon", 2: "Wed", 4: "Fri"}


class HeatmapWidget(QWidget):
    """Draws one coloured square per day. Emits `day_clicked(date)` on click."""

    day_clicked = Signal(object)  # datetime.date

    def __init__(self, cell_size: int = 16, gap: int = 3, parent: QWidget | None = None):
        super().__init__(parent)
        self.cell = cell_size
        self.gap = gap
        self.left_margin = 30  # room for weekday labels
        self.top_margin = 16  # room for month labels
        today = local_today()
        self._first = today - timedelta(days=29)
        self._last = today
        self._scores: dict[date, float | None] = {}
        self.setMouseTracking(True)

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

    def _columns(self) -> int:
        return (self._last - self._grid_start).days // 7 + 1

    def _step(self) -> int:
        return self.cell + self.gap

    def _cell_rect(self, day: date) -> QRect:
        offset = (day - self._grid_start).days
        column, row = divmod(offset, 7)
        x = self.left_margin + column * self._step()
        y = self.top_margin + row * self._step()
        return QRect(x, y, self.cell, self.cell)

    def _day_at(self, pos: QPoint) -> date | None:
        x = pos.x() - self.left_margin
        y = pos.y() - self.top_margin
        if x < 0 or y < 0:
            return None
        column, row = x // self._step(), y // self._step()
        if row > 6 or x % self._step() >= self.cell or y % self._step() >= self.cell:
            return None
        day = self._grid_start + timedelta(days=column * 7 + row)
        return day if self._first <= day <= self._last else None

    def sizeHint(self) -> QSize:
        width = self.left_margin + self._columns() * self._step()
        height = self.top_margin + 7 * self._step()
        return QSize(width, height)

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()

    # ---------------------------------------------------------- painting

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        text_color = QApplication.palette().placeholderText().color()

        # Weekday labels
        small = theme.scaled_font(self.font(), 0.8)
        painter.setFont(small)
        painter.setPen(text_color)
        for row, label in WEEKDAY_LABELS.items():
            rect = QRect(0, self.top_margin + row * self._step(), self.left_margin - 4, self.cell)
            painter.drawText(rect, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, label)

        # Month labels above the first column of each month
        last_label_end = -1
        for column in range(self._columns()):
            week_start = self._grid_start + timedelta(days=column * 7)
            days = [week_start + timedelta(days=i) for i in range(7)]
            visible = [d for d in days if self._first <= d <= self._last]
            if not visible:
                continue
            starts_month = any(d.day == 1 for d in visible)
            if column == 0 or starts_month:
                label_day = next((d for d in visible if d.day == 1), visible[0])
                x = self.left_margin + column * self._step()
                if x > last_label_end:
                    text = label_day.strftime("%b")
                    painter.drawText(QRect(x, 0, 40, self.top_margin - 2),
                                     Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom, text)
                    last_label_end = x + painter.fontMetrics().horizontalAdvance(text) + 4

        # Day cells
        today = local_today()
        radius = max(2.0, self.cell / 5)
        day = self._first
        while day <= self._last:
            rect = QRectF(self._cell_rect(day))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(theme.heatmap_color(self._scores.get(day)))
            painter.drawRoundedRect(rect, radius, radius)
            if day == today:
                pen = QPen(self.palette().windowText().color())
                pen.setWidthF(1.5)
                painter.setPen(pen)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRoundedRect(rect.adjusted(0.75, 0.75, -0.75, -0.75), radius, radius)
            day += timedelta(days=1)
        painter.end()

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
        score_text = "No data" if score is None else f"Score: {score:.0f}"
        QToolTip.showText(
            event.globalPosition().toPoint(),
            f"{day.strftime('%a %d %b %Y')}\n{score_text}",
            self,
            self._cell_rect(day),
        )

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            day = self._day_at(event.position().toPoint())
            if day is not None:
                self.day_clicked.emit(day)


class _LegendSwatch(QWidget):
    def __init__(self, level: int, size: int = 11):
        super().__init__()
        self.level = level
        self.setFixedSize(size, size)

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(theme.level_colors()[self.level])
        painter.drawRoundedRect(QRectF(self.rect()), 2, 2)
        painter.end()


class HeatmapLegend(QWidget):
    """'No data ■   Less ■■■■■ More' legend under the heatmap."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)
        layout.addWidget(theme.muted_label("No data"))
        layout.addWidget(_LegendSwatch(0))
        layout.addSpacing(10)
        layout.addWidget(theme.muted_label("Less"))
        for level in range(1, 6):
            layout.addWidget(_LegendSwatch(level))
        layout.addWidget(theme.muted_label("More"))
        layout.addStretch()
        for label in self.findChildren(QLabel):
            label.setFont(theme.scaled_font(label.font(), 0.85))
