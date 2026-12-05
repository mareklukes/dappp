"""Menu-bar island: a panel that drops out of the menu-bar icon.

Visual language follows Monocle (trymonocle.app): a dark, warm-neutral glass panel holding
floating tiles with a soft top sheen, a 1 pt inner highlight, a 0.5 pt outline and layered
shadows; 13 pt type (500 / 650); monochrome icons; one accent for "on" and progress.

    ╭──────────────────────────────────────╮
    │ ╭──────────────────────────────────╮ │
    │ │ ● School ⌄               ● Recording│ │   hero: the timer
    │ │ 25:13                     (■) (❚❚)│ │
    │ │ What are you working on?          │ │
    │ ╰──────────────────────────────────╯ │
    │ ( ◎ Score      92 ) ( 🜂 Streak   14 ) │   capsules
    │ ╭ Today                  3/4    (+) ╮ │
    │ │ ○ Math practice          25/30 min│ │
    │ │ ● Read 20 pages                   │ │
    │ ╰──────────────────────────────────╯ │
    │ ╭ Last 30 days              avg 82  ╮ │
    │ │ ▂▅▇▁▆▇▇▃▅▇▇▆▇▂▅▇█▆▇▅▇▆▇▇▅▆▇▆▇█  │ │   monochrome bars, today = accent
    │ ╰──────────────────────────────────╯ │
    │  (▦)(≡)(◎)(⚙)                (▭)(⏻)  │   icon-only footer
    ╰──────────────────────────────────────╯
"""

from __future__ import annotations

from datetime import timedelta
from typing import Callable

from PySide6.QtCore import QPoint, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QGuiApplication,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
)
from PySide6.QtWidgets import (
    QAbstractButton,
    QCheckBox,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QLayout,
    QLineEdit,
    QMenu,
    QMessageBox,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

from dappp import APP_NAME
from dappp.app.controller import AppController
from dappp.core.session_service import SessionError
from dappp.core.timeutils import format_clock
from dappp.ui import icons, theme
from dappp.ui.components import clear_layout
from dappp.ui.style import notifier

GAP = theme.ISLAND_GAP
HISTORY_DAYS = 30
MAX_ITEMS = 7  # rows in Today before the rest is summarised


def label(text: str = "", role: str = "monoLabel", tone: str | None = None) -> QLabel:
    result = QLabel(text)
    result.setProperty("role", role)
    result.setProperty("island", True)
    if tone:
        result.setProperty("tone", tone)
    return result


def ic(name: str) -> str:
    """Island colour token value (string) for icon tinting."""
    return getattr(theme.island_colors(), name)


# --------------------------------------------------------------- painting


def paint_tile(painter: QPainter, rect: QRectF, radius: float, hover: bool = False) -> None:
    """Monocle tile: soft shadow, fill, top sheen, inner top highlight, hairline outline."""
    radius = min(radius, rect.height() / 2)
    painter.setPen(Qt.PenStyle.NoPen)
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)
    # Opaque base first: the drop shadow is cast from the tile's alpha, so a see-through
    # tile would let its text cast shadows too (a blurry halo in dark mode).
    base = theme.icolor("panel")
    base.setAlphaF(1.0)
    painter.fillPath(path, base)
    painter.fillPath(path, theme.icolor("tile_hover" if hover else "tile"))
    sheen = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    top = theme.icolor("tile_sheen")
    sheen.setColorAt(0.0, top)
    mid = QColor(top)
    mid.setAlphaF(top.alphaF() * 0.3)
    sheen.setColorAt(0.45, mid)
    sheen.setColorAt(1.0, QColor(0, 0, 0, 0))
    painter.fillPath(path, sheen)
    # 0.5 pt outline and 1 pt inner top highlight
    pen = QPen(theme.icolor("tile_outline"))
    pen.setWidthF(0.5)
    painter.strokePath(path, pen)
    edge = QPainterPath()
    inner = rect.adjusted(0.75, 0.75, -0.75, -0.75)
    edge.addRoundedRect(inner, radius - 0.75, radius - 0.75)
    clip = QPainterPath()
    clip.addRect(QRectF(rect.left(), rect.top(), rect.width(), min(radius, rect.height() / 2)))
    pen = QPen(theme.icolor("tile_edge"))
    pen.setWidthF(1.0)
    painter.save()
    painter.setClipPath(clip)
    painter.strokePath(edge, pen)
    painter.restore()


class Tile(QWidget):
    """Floating Monocle tile. Clickable tiles brighten on hover and emit `clicked`."""

    clicked = Signal()

    def __init__(self, radius: float = theme.MODULE_RADIUS, clickable: bool = False,
                 parent: QWidget | None = None):
        super().__init__(parent)
        self.radius = radius
        self._clickable = clickable
        self._hover = False
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, clickable)
        if clickable:
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        # Soft, blurred drop shadow (Monocle stacks 0/1/2 and 0/16/36 shadows).
        self._shadow = QGraphicsDropShadowEffect(self)
        self.setGraphicsEffect(self._shadow)
        self._style_shadow()
        notifier.changed.connect(self._style_shadow)

    def _style_shadow(self) -> None:
        dark = theme.is_dark_mode()
        self._shadow.setColor(theme.icolor("shadow"))
        self._shadow.setBlurRadius(26 if dark else 22)
        self._shadow.setOffset(0, 8 if dark else 5)
        self.update()

    def enterEvent(self, event) -> None:
        self._hover = self._clickable
        self.update()

    def leaveEvent(self, event) -> None:
        self._hover = False
        self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._clickable and event.button() == Qt.MouseButton.LeftButton \
                and self.rect().contains(event.position().toPoint()):
            self.clicked.emit()

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        paint_tile(painter, QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), self.radius, self._hover)
        painter.end()

    def inner_layout(self, layout: QLayout, margins: tuple[int, int, int, int]) -> QLayout:
        layout.setContentsMargins(*margins)
        self.setLayout(layout)
        return layout


class RoundButton(QAbstractButton):
    """Circle button. Kinds: 'control' (tile fill), 'hero' (high-contrast), 'accent', 'red'."""

    def __init__(self, icon_name: str, size: int = 36, kind: str = "control", tooltip: str = "",
                 icon_size: int | None = None, parent: QWidget | None = None):
        super().__init__(parent)
        self.icon_name = icon_name
        self.kind = kind
        self.icon_px = icon_size or round(size * 0.44)
        self._hover = False
        self.setFixedSize(size, size)
        self.setToolTip(tooltip)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        notifier.changed.connect(self.update)

    def set_icon(self, icon_name: str, kind: str | None = None) -> None:
        self.icon_name = icon_name
        if kind:
            self.kind = kind
        self.update()

    def enterEvent(self, event) -> None:
        self._hover = True
        self.update()

    def leaveEvent(self, event) -> None:
        self._hover = False
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        rect = QRectF(self.rect())
        colors = theme.island_colors()
        if self.kind == "hero":
            fill, tint = theme.icolor("hero"), colors.on_hero
        elif self.kind == "accent":
            fill, tint = theme.icolor("accent"), "#FFFFFF"
        elif self.kind == "red":
            fill, tint = theme.icolor("control_hover" if self._hover else "control"), colors.red
        else:
            fill = theme.icolor("control_hover" if self._hover else "control")
            tint = colors.text
        if self.kind in ("hero", "accent") and self._hover:
            fill = fill.lighter(112) if theme.is_dark_mode() else fill.lighter(150)
        if self.isDown():
            fill = fill.darker(110)
        painter.setBrush(fill)
        painter.drawEllipse(rect)
        size = self.icon_px
        pixmap = icons.pixmap(self.icon_name, tint, size, 2.0)
        offset_x = (rect.width() - size) / 2 + (1 if self.icon_name == "play" else 0)
        offset_y = (rect.height() - size) / 2
        painter.drawPixmap(QRectF(offset_x, offset_y, size, size), pixmap, QRectF(pixmap.rect()))
        painter.end()


class IconGlyph(QLabel):
    """Monochrome glyph in an island tone; follows light/dark."""

    def __init__(self, name: str, tone: str = "text", size: int = 16, stroke: float = 1.9):
        super().__init__()
        self._name, self._tone, self._size, self._stroke = name, tone, size, stroke
        self.setFixedSize(size, size)
        self._render()
        notifier.changed.connect(self._render)

    def _render(self) -> None:
        self.setPixmap(icons.pixmap(self._name, ic(self._tone), self._size, self._stroke))


class Dot(QWidget):
    """Category colour dot."""

    def __init__(self, size: int = 9):
        super().__init__()
        self.color = QColor("#8E8E93")
        self.setFixedSize(size, size)

    def set_color(self, hex_color: str) -> None:
        self.color = QColor(hex_color)
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self.color)
        painter.drawEllipse(QRectF(self.rect()))
        painter.end()


class BarSpark(QWidget):
    """Monochrome bar sparkline of daily scores; empty days are dots; today in the accent.

    Hovering a bar shows its day and score.
    """

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.scores: list[float | None] = []
        self.days: list = []
        self.setFixedHeight(38)
        self.setMouseTracking(True)
        notifier.changed.connect(self.update)

    def set_scores(self, scores: list[float | None], days: list | None = None) -> None:
        self.scores = scores
        self.days = days or []
        self.update()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if not self.scores or not self.days:
            return
        index = min(len(self.scores) - 1, max(0, int(event.position().x() / (self.width() / len(self.scores)))))
        score = self.scores[index]
        text = f"{theme.short_date(self.days[index], weekday=True)} · " + ("no data" if score is None
                                                                         else f"score {score:.0f}")
        QToolTip.showText(event.globalPosition().toPoint(), text, self)

    def paintEvent(self, event: QPaintEvent) -> None:
        if not self.scores:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        count = len(self.scores)
        step = self.width() / count
        bar = max(3.0, min(5.0, step * 0.5))
        height = self.height()
        text = theme.icolor("text")
        dim = theme.icolor("control_hover")
        for i, score in enumerate(self.scores):
            x = i * step + (step - bar) / 2
            today = i == count - 1
            if score is None:
                painter.setBrush(dim)
                painter.drawEllipse(QRectF(x, height - bar, bar, bar))
                continue
            h = max(bar, min(1.0, score / 100) * height)
            color = theme.icolor("accent") if today else QColor(text)
            if not today:
                color.setAlphaF(0.35 + 0.55 * min(1.0, score / 100))
            painter.setBrush(color)
            painter.drawRoundedRect(QRectF(x, height - h, bar, h), bar / 2, bar / 2)
        painter.end()


class ElidedLabel(QLabel):
    """One-line label that ends in an ellipsis when it does not fit; full text in the tooltip."""

    def __init__(self, text: str, role: str = "monoLabel", tone: str | None = None):
        super().__init__(text)
        self._full = text
        self.setProperty("role", role)
        self.setProperty("island", True)
        if tone:
            self.setProperty("tone", tone)
        self.setMinimumWidth(40)
        self.setSizePolicy(self.sizePolicy().Policy.Ignored, self.sizePolicy().Policy.Preferred)

    def resizeEvent(self, event) -> None:
        elided = self.fontMetrics().elidedText(self._full, Qt.TextElideMode.ElideRight, self.width())
        super().setText(elided)
        self.setToolTip(self._full if elided != self._full else "")
        super().resizeEvent(event)


class ItemRow(QWidget):
    """Goal / task row with hover highlight; clicking anywhere toggles its check."""

    def __init__(self, box: QCheckBox, title: str, trailing: str = "", muted: bool = False,
                 interactive: bool = True):
        super().__init__()
        self._hover = False
        self._box = box
        self._interactive = interactive
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, interactive)
        if interactive:
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(10)
        box.setProperty("island", True)
        layout.addWidget(box)
        layout.addWidget(ElidedLabel(title, "monoLabel", "tertiary" if muted else None), 1)
        if trailing:
            layout.addWidget(label(trailing, "monoCaption", "tertiary"))
        notifier.changed.connect(self.update)

    def enterEvent(self, event) -> None:
        self._hover = self._interactive
        self.update()

    def leaveEvent(self, event) -> None:
        self._hover = False
        self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._interactive and event.button() == Qt.MouseButton.LeftButton:
            self._box.toggle()

    def paintEvent(self, event: QPaintEvent) -> None:
        if not self._hover:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(theme.icolor("control"))
        painter.drawRoundedRect(QRectF(self.rect()), 10, 10)
        painter.end()


# ------------------------------------------------------------------ island


class Island(QWidget):
    """The menu-bar panel. Call `toggle_at(icon_rect)` from the tray icon."""

    def __init__(
        self,
        controller: AppController,
        open_window: Callable[[], None],
        open_history: Callable[[], None],
        open_entries: Callable[[], None],
        open_goals: Callable[[], None],
        open_settings: Callable[[], None],
        quit_app: Callable[[], None],
        parent: QWidget | None = None,
    ):
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.controller = controller
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setProperty("island", True)
        self.setFixedWidth(theme.ISLAND_WIDTH)

        def later(action: Callable[[], None]) -> Callable[[], None]:
            def handler():
                self.hide()
                action()
            return handler

        # ------------------------------------------------ hero: timer
        self.hero = Tile(theme.MODULE_RADIUS)
        self.category_dot = Dot()
        self.category_name = label("", "monoLabel")
        self.category_button = QWidget()
        self.category_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.category_button.setToolTip("Category")
        category_row = QHBoxLayout(self.category_button)
        category_row.setContentsMargins(0, 0, 0, 0)
        category_row.setSpacing(7)
        category_row.addWidget(self.category_dot)
        category_row.addWidget(self.category_name)
        category_row.addWidget(IconGlyph("chevron.updown", "text3", 12, 2.2))
        self.category_button.mouseReleaseEvent = lambda event: self._pick_category()
        self.state = label("", "monoCaption", "tertiary")
        self.live_dot = Dot(6)
        self.live_dot.set_color(theme.island_colors().red)
        top = QHBoxLayout()
        top.setSpacing(6)
        top.addWidget(self.category_button)
        top.addStretch()
        top.addWidget(self.live_dot, 0, Qt.AlignmentFlag.AlignVCenter)
        top.addWidget(self.state)

        self.clock = label("0:00", "monoClock")
        self.clock.setFont(theme.font("body", tabular=True))
        self.stop_button = RoundButton("stop", 36, "red", "Stop and save", 13)
        self.play_button = RoundButton("play", 48, "hero", "Start", 18)
        self.stop_button.clicked.connect(self._stop)
        self.play_button.clicked.connect(self._play_pause)
        clock_row = QHBoxLayout()
        clock_row.setSpacing(10)
        clock_row.addWidget(self.clock, 1, Qt.AlignmentFlag.AlignVCenter)
        clock_row.addWidget(self.stop_button, 0, Qt.AlignmentFlag.AlignVCenter)
        clock_row.addWidget(self.play_button, 0, Qt.AlignmentFlag.AlignVCenter)

        self.description = QLineEdit()
        self.description.setProperty("island", True)
        self.description.setPlaceholderText("What are you working on?")
        self.description.textChanged.connect(self._on_description)
        self.description.returnPressed.connect(self._on_return)

        hero = QVBoxLayout()
        hero.setSpacing(4)
        hero.addLayout(top)
        hero.addLayout(clock_row)
        hero.addWidget(self.description)
        self.hero.inner_layout(hero, (18, 14, 14, 12))

        # ------------------------------------------------ capsules
        self.score_tile, self.score_value, _ = self._capsule("target", "score", open_history, later)
        self.streak_tile, self.streak_value, self.streak_unit = self._capsule("flame", "days", open_history,
                                                                             later)
        capsules = QHBoxLayout()
        capsules.setSpacing(GAP - 2)
        capsules.addWidget(self.score_tile, 1)
        capsules.addWidget(self.streak_tile, 1)

        # ------------------------------------------------ today
        self.today = Tile()
        self.today_count = label("", "monoLabel", "secondary")
        self.add_button = RoundButton("plus", 28, "control", "Add a task", 13)
        self.add_button.clicked.connect(self._show_task_field)
        header = QHBoxLayout()
        header.setContentsMargins(8, 0, 0, 0)
        header.setSpacing(8)
        header.addWidget(label("Today", "monoTitle"))
        header.addStretch()
        header.addWidget(self.today_count)
        header.addWidget(self.add_button)
        self.items = QVBoxLayout()
        self.items.setSpacing(0)
        self.new_task = QLineEdit()
        self.new_task.setProperty("island", True)
        self.new_task.setPlaceholderText("New task, then Return")
        self.new_task.returnPressed.connect(self._add_task)
        self.new_task.hide()
        today = QVBoxLayout()
        today.setSpacing(4)
        today.addLayout(header)
        today.addLayout(self.items)
        today.addWidget(self.new_task)
        self.today.inner_layout(today, (8, 10, 10, 10))

        # ------------------------------------------------ last 30 days
        self.history = Tile(clickable=True)
        self.history.setToolTip("Open History")
        self.history.clicked.connect(later(open_history))
        self.average = label("", "monoLabel", "secondary")
        history_header = QHBoxLayout()
        history_header.addWidget(label(f"Last {HISTORY_DAYS} days", "monoTitle"))
        history_header.addStretch()
        history_header.addWidget(self.average)
        self.spark = BarSpark()
        history = QVBoxLayout()
        history.setSpacing(12)
        history.addLayout(history_header)
        history.addWidget(self.spark)
        self.history.inner_layout(history, (16, 12, 16, 14))

        # ------------------------------------------------ footer
        footer = QHBoxLayout()
        footer.setContentsMargins(2, 2, 2, 0)
        footer.setSpacing(6)
        for icon_name, tip, action in (
            ("calendar", "History", open_history),
            ("list", "Entries", open_entries),
            ("target", "Goals", open_goals),
            ("gear", "Settings", open_settings),
        ):
            footer_button = RoundButton(icon_name, 36, "control", tip, 16)
            footer_button.clicked.connect(later(action))
            footer.addWidget(footer_button)
        footer.addStretch()
        window_button = RoundButton("window", 36, "control", f"Open {APP_NAME}", 16)
        window_button.clicked.connect(later(open_window))
        quit_button = RoundButton("power", 36, "control", f"Quit {APP_NAME}", 16)
        quit_button.clicked.connect(quit_app)
        footer.addWidget(window_button)
        footer.addWidget(quit_button)

        outer = QVBoxLayout(self)
        pad = theme.ISLAND_PADDING
        outer.setContentsMargins(pad, pad, pad, pad)
        outer.setSpacing(GAP)
        outer.addWidget(self.hero)
        outer.addLayout(capsules)
        outer.addWidget(self.today)
        outer.addWidget(self.history)
        outer.addSpacing(2)
        outer.addLayout(footer)

        controller.tick.connect(self._tick)
        controller.session_changed.connect(self.refresh)
        controller.data_changed.connect(self.refresh)
        notifier.changed.connect(self._on_theme)
        self.refresh()

    def _capsule(self, icon_name: str, unit: str, action, later) -> tuple[Tile, QLabel, QLabel]:
        """Capsule that reads as a phrase: [icon]  92 score  /  [icon]  14 days."""
        tile = Tile(radius=100, clickable=True)
        tile.setFixedHeight(48)
        pad = theme.ISLAND_PADDING
        tile.setFixedWidth((theme.ISLAND_WIDTH - 2 * pad - (GAP - 2)) // 2)  # two equal capsules
        tile.setToolTip("Open History")
        tile.clicked.connect(later(action))
        value = label("–", "monoTitle")
        caption = label(unit, "monoLabel", "tertiary")
        row = QHBoxLayout()
        row.setSpacing(6)
        row.addWidget(IconGlyph(icon_name, "text2", 15, 1.9))
        row.addSpacing(4)
        row.addWidget(value)
        row.addWidget(caption)
        row.addStretch()
        row.addWidget(IconGlyph("chevron.right", "text3", 10, 2.4))
        tile.inner_layout(row, (16, 0, 16, 0))
        return tile, value, caption

    # ------------------------------------------------------------ showing

    def _fit(self) -> None:
        """Resize to the content. Nested layouts cache size hints while hidden, so drop them."""
        for layout in self.findChildren(QLayout):
            layout.invalidate()
        for child in self.findChildren(QWidget):
            child.updateGeometry()
        self.layout().invalidate()
        self.layout().activate()
        self.resize(self.sizeHint())

    def show_page(self, index: int = 0) -> None:  # kept for callers; the island has one page now
        self.refresh()
        self._fit()

    def toggle_at(self, anchor: QRect) -> None:
        """Show under (or above, on Windows) the menu-bar icon; hide if already open."""
        if self.isVisible():
            self.hide()
            return
        self.new_task.hide()
        self.refresh()
        self._fit()
        screen = QGuiApplication.screenAt(anchor.center()) or QGuiApplication.primaryScreen()
        area = screen.availableGeometry()
        x = anchor.center().x() - self.width() // 2
        x = max(area.left() + 8, min(x, area.right() - self.width() - 8))
        if anchor.top() > area.center().y():  # tray at the bottom (Windows)
            y = anchor.top() - self.height() - 8
        else:
            y = max(anchor.bottom() + 6, area.top() + 6)
        self.move(QPoint(x, y))
        self.show()
        self.raise_()
        self.activateWindow()

    def sizeHint(self) -> QSize:
        return QSize(theme.ISLAND_WIDTH, self.layout().sizeHint().height())

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(rect, theme.ISLAND_RADIUS, theme.ISLAND_RADIUS)
        painter.fillPath(path, theme.icolor("panel"))
        pen = QPen(theme.icolor("panel_edge"))
        pen.setWidthF(0.5)
        painter.strokePath(path, pen)
        highlight = QPainterPath()
        highlight.addRoundedRect(rect.adjusted(1, 1, -1, -1), theme.ISLAND_RADIUS - 1, theme.ISLAND_RADIUS - 1)
        clip = QPainterPath()
        clip.addRect(QRectF(0, 0, self.width(), theme.ISLAND_RADIUS))
        painter.save()
        painter.setClipPath(clip)
        pen = QPen(theme.icolor("panel_highlight"))
        pen.setWidthF(1.0)
        painter.strokePath(highlight, pen)
        painter.restore()
        painter.end()

    def _on_theme(self) -> None:
        self.live_dot.set_color(theme.island_colors().red)
        self.update()

    # ------------------------------------------------------------ refresh

    def _tick(self) -> None:
        if self.isVisible() and self.controller.is_running():
            self.clock.setText(format_clock(self.controller.sessions.elapsed_seconds()))

    def refresh(self) -> None:
        controller = self.controller
        session = controller.sessions.current()
        running = session is not None
        paused = bool(session and session.is_paused)

        # hero
        categories = controller.categories()
        category_id = session.category_id if running else controller.selected_category_id
        current = next((c for c in categories if c.id == category_id), categories[0] if categories else None)
        if current is not None and controller.selected_category_id is None:
            controller.selected_category_id = current.id
        self.category_dot.set_color(current.color if current else "#8E8E93")
        self.category_name.setText(current.name if current else "No category")
        self.clock.setText(format_clock(controller.sessions.elapsed_seconds()))
        self.clock.setProperty("tone", None if running else "tertiary")
        self.clock.style().unpolish(self.clock)
        self.clock.style().polish(self.clock)
        self.state.setText("Paused" if paused else ("Recording" if running else "Ready"))
        self.live_dot.setVisible(running and not paused)
        self.stop_button.setVisible(running)
        if running and not paused:
            self.play_button.set_icon("pause", "hero")
            self.play_button.setToolTip("Pause")
        else:
            self.play_button.set_icon("play", "hero")
            self.play_button.setToolTip("Resume" if paused else "Start")
        if not self.description.hasFocus():
            self.description.setText(session.description if running else controller.pending_description)

        # capsules
        today = controller.today()
        first = today - timedelta(days=HISTORY_DAYS - 1)
        summaries = controller.summaries.summaries(first, today)
        summary = summaries[today]
        score = summary.score.total if summary.score else None
        self.score_value.setText(theme.format_score(score))
        streak = controller.summaries.streak(today)
        self.streak_value.setText(str(streak))
        self.streak_unit.setText("day" if streak == 1 else "days")  # the flame says "streak"
        self.streak_tile.setToolTip(f"{streak} {'day' if streak == 1 else 'days'} in a row")

        # today
        self._fill_items(summary)

        # history
        scored = [s.score.total for s in summaries.values() if s.score]
        self.average.setText(f"avg {sum(scored) / len(scored):.0f}" if scored else "no data")
        ordered = sorted(summaries.items())
        self.spark.set_scores([s.score.total if s.score else None for _, s in ordered], [d for d, _ in ordered])

        if self.isVisible():
            self._fit()

    def _fill_items(self, summary) -> None:
        clear_layout(self.items)
        tasks = self.controller.db.daily_tasks.for_day(summary.day)
        total = len(summary.goals) + len(tasks)
        done = summary.goals_done + sum(1 for t in tasks if t.is_done)
        self.today_count.setText(f"{done}/{total}" if total else "")
        if not total:
            empty = label("Nothing planned. Add a task with +", "monoLabel", "tertiary")
            empty.setContentsMargins(8, 6, 8, 6)
            self.items.addWidget(empty)
        for progress in summary.goals:
            box = QCheckBox()
            box.setChecked(progress.done)
            if progress.is_automatic:
                current = min(progress.current_minutes or 0, progress.target_minutes or 0)
                box.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
                row = ItemRow(box, progress.goal.title, f"{current:.0f}/{progress.target_minutes} min",
                              interactive=False)
                row.setToolTip("Filled automatically from tracked time")
            else:
                box.toggled.connect(lambda checked, g=progress.goal.id: self._set_goal(g, checked))
                row = ItemRow(box, progress.goal.title)
            self.items.addWidget(row)
        shown = len(summary.goals)
        for task in tasks:
            if shown >= MAX_ITEMS:
                break
            box = QCheckBox()
            box.setChecked(task.is_done)
            box.toggled.connect(lambda checked, t=task.id: self._set_task(t, checked))
            self.items.addWidget(ItemRow(box, task.title, muted=task.is_done))
            shown += 1
        hidden = total - shown
        if hidden > 0:
            more = label(f"{hidden} more in the {APP_NAME} window", "monoCaption", "tertiary")
            more.setContentsMargins(36, 2, 8, 2)
            self.items.addWidget(more)

    # ------------------------------------------------------------ actions

    def _guard(self, action: Callable[[], None]) -> None:
        try:
            action()
        except SessionError as error:
            QMessageBox.warning(None, APP_NAME, str(error))

    def _play_pause(self) -> None:
        if self.controller.is_running():
            self._guard(self.controller.toggle_pause)
        else:
            self.controller.pending_description = self.description.text()
            self._guard(self.controller.start_session)

    def _stop(self) -> None:
        if self.controller.is_running():
            self._guard(self.controller.stop_session)

    def _pick_category(self) -> None:
        menu = QMenu(self)
        menu.setProperty("island", True)
        current = self.controller.selected_category_id
        session = self.controller.sessions.current()
        if session:
            current = session.category_id
        for category in self.controller.categories():
            action = menu.addAction(theme.color_icon(category.color, 10), category.name)
            action.setCheckable(True)
            action.setChecked(category.id == current)
            action.triggered.connect(lambda _=False, c=category.id: self._choose_category(c))
        menu.exec(self.category_button.mapToGlobal(QPoint(0, self.category_button.height() + 4)))

    def _choose_category(self, category_id: int) -> None:
        self.controller.selected_category_id = category_id
        if self.controller.is_running():
            self.controller.update_running_session(category_id, self.description.text())
        self.refresh()

    def _on_description(self, text: str) -> None:
        self.controller.pending_description = text

    def _on_return(self) -> None:
        session = self.controller.sessions.current()
        if session is None:
            self._play_pause()
        elif session.description != self.description.text().strip():
            self.controller.update_running_session(session.category_id, self.description.text())

    def _show_task_field(self) -> None:
        self.new_task.setVisible(not self.new_task.isVisible())
        if self.new_task.isVisible():
            self.new_task.setFocus()
        self._fit()

    def _set_goal(self, goal_id: int, checked: bool) -> None:
        self.controller.db.goals.set_checked(goal_id, self.controller.today(), checked)
        self.controller.notify_changed()

    def _set_task(self, task_id: int, done: bool) -> None:
        self.controller.db.daily_tasks.set_done(task_id, done)
        self.controller.notify_changed()

    def _add_task(self) -> None:
        title = self.new_task.text().strip()
        if title:
            self.controller.db.daily_tasks.add(self.controller.today(), title)
            self.new_task.clear()
            self.controller.notify_changed()
