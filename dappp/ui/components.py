"""Reusable iOS-style building blocks. All sizes and colours come from theme.py.

- Screen: window body with a large title that collapses into a compact nav bar
  on scroll, and an optional bottom bar.
- Section / Card / Row: inset grouped lists with hairline separators.
- ToggleSwitch, SegmentedControl, IconButton, filled / gray / plain buttons.
- Sheet: dialog with Cancel · Title · Save at the top.
"""

from __future__ import annotations

from typing import Callable

from PySide6.QtCore import (
    Property,
    QEasingCurve,
    QPropertyAnimation,
    QRectF,
    QSize,
    Qt,
    QVariantAnimation,
    Signal,
)
from PySide6.QtGui import QMouseEvent, QPainter, QPainterPath, QPaintEvent
from PySide6.QtWidgets import (
    QAbstractButton,
    QDialog,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLayout,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from dappp.ui import icons, theme
from dappp.ui.style import notifier

M = theme.MARGIN


def repolish(widget: QWidget) -> None:
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


def clear_layout(layout: QLayout) -> None:
    """Remove and delete all widgets from a layout."""
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.hide()
            widget.deleteLater()
        elif item.layout():
            clear_layout(item.layout())


class Hairline(QWidget):
    """Separator that is exactly one device pixel thick (0.5 pt on Retina), like iOS."""

    def __init__(self, vertical: bool = False, parent: QWidget | None = None):
        super().__init__(parent)
        self.vertical = vertical
        if vertical:
            self.setFixedWidth(1)
        else:
            self.setFixedHeight(1)
        notifier.changed.connect(self.update)

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        ratio = self.devicePixelRatioF() or 1.0
        thickness = 1.0 / ratio
        color = theme.color("separator")
        if self.vertical:
            painter.fillRect(QRectF(self.width() - thickness, 0, thickness, self.height()), color)
        else:
            painter.fillRect(QRectF(0, self.height() - thickness, self.width(), thickness), color)
        painter.end()


def hairline(vertical: bool = False) -> QWidget:
    return Hairline(vertical)


def button(text: str, variant: str = "plain", **properties) -> QPushButton:
    """Push button in one of the variants: filled, gray, destructive, plain, row."""
    result = QPushButton(text)
    result.setProperty("variant", variant)
    for key, value in properties.items():
        result.setProperty(key, value)
    result.setCursor(Qt.CursorShape.PointingHandCursor)
    return result


class ColorDot(QLabel):
    """Round colour swatch (category colour)."""

    def __init__(self, hex_color: str, size: int = 12, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self.set_color(hex_color, size)

    def set_color(self, hex_color: str, size: int | None = None) -> None:
        self.setPixmap(theme.color_dot_pixmap(hex_color, size or self.width()))


class Icon(QLabel):
    """Line icon tinted with a theme colour; follows light/dark switches."""

    def __init__(self, name: str, tone: str = "secondary", size: int = 20, stroke: float = 1.75,
                 parent: QWidget | None = None):
        super().__init__(parent)
        self._name, self._tone, self._size, self._stroke = name, tone, size, stroke
        self.setFixedSize(size, size)
        self._render()
        notifier.changed.connect(self._render)

    def set_icon(self, name: str, tone: str | None = None) -> None:
        self._name = name
        self._tone = tone or self._tone
        self._render()

    def _render(self) -> None:
        self.setPixmap(icons.pixmap(self._name, getattr(theme.colors(), self._tone), self._size, self._stroke))


class IconButton(QToolButton):
    """44×44 tappable icon (chevrons, delete, add)."""

    def __init__(self, name: str, tone: str = "accent", size: int = 20, tooltip: str = "",
                 parent: QWidget | None = None):
        super().__init__(parent)
        self._name, self._tone, self._size = name, tone, size
        self.setProperty("variant", "icon")
        self.setToolTip(tooltip)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setIconSize(QSize(size, size))
        self._render()
        notifier.changed.connect(self._render)

    def _render(self) -> None:
        self.setIcon(icons.icon(self._name, getattr(theme.colors(), self._tone), self._size))


# ---------------------------------------------------------------- lists


class Card(QFrame):
    """White (or elevated dark) rounded surface holding rows separated by hairlines."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setProperty("card", True)
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(0)
        self._count = 0

    def add(self, widget: QWidget, separator_inset: int | None = M) -> QWidget:
        """Append a row. A hairline (inset from the left) separates it from the row above.

        `separator_inset=None` adds no hairline (for free content such as the timer block).
        """
        if self._count and separator_inset is not None:
            holder = QWidget()
            line_layout = QHBoxLayout(holder)
            line_layout.setContentsMargins(separator_inset, 0, 0, 0)
            line_layout.addWidget(hairline())
            holder.setFixedHeight(1)
            self._layout.addWidget(holder)
        self._layout.addWidget(widget)
        self._count += 1
        return widget

    def add_padded(self, widget: QWidget | QLayout, padding: tuple[int, int, int, int] | None = None) -> QWidget:
        """Add free content with the standard card padding."""
        holder = QWidget()
        layout = QVBoxLayout(holder)
        layout.setContentsMargins(*(padding or (M, M, M, M)))
        layout.setSpacing(theme.SPACE)
        if isinstance(widget, QLayout):
            layout.addLayout(widget)
        else:
            layout.addWidget(widget)
        return self.add(holder, None)

    def clear(self) -> None:
        clear_layout(self._layout)
        self._count = 0

    def row_count(self) -> int:
        return self._count

    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)


class Section(QWidget):
    """Inset grouped section: small header, card, optional footer text."""

    def __init__(self, title: str | None = None, footer: str | None = None, trailing: QWidget | None = None,
                 card: Card | None = None, parent: QWidget | None = None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        self.header = None
        if title is not None or trailing is not None:
            header_row = QHBoxLayout()
            header_row.setContentsMargins(0, 0, 0, 0)
            self.header = QLabel((title or "").upper())
            self.header.setProperty("sectionHeader", True)
            header_row.addWidget(self.header, 1, Qt.AlignmentFlag.AlignBottom)
            if trailing is not None:
                header_row.addWidget(trailing, 0, Qt.AlignmentFlag.AlignBottom)
            layout.addLayout(header_row)
        self.card = card or Card()
        layout.addWidget(self.card)
        self.footer = QLabel(footer or "")
        self.footer.setProperty("sectionFooter", True)
        self.footer.setWordWrap(True)
        self.footer.setVisible(bool(footer))
        layout.addWidget(self.footer)

    def set_footer(self, text: str) -> None:
        self.footer.setText(text)
        self.footer.setVisible(bool(text))

    def add(self, widget: QWidget, separator_inset: int | None = M) -> QWidget:
        return self.card.add(widget, separator_inset)


class Row(QWidget):
    """List row: [leading] title / subtitle ........ [trailing] [chevron].

    Rows with `on_click` highlight while pressed (like a table cell) and call it on release.
    """

    clicked = Signal()

    def __init__(
        self,
        title: str = "",
        subtitle: str | None = None,
        leading: QWidget | None = None,
        trailing: QWidget | str | None = None,
        chevron: bool = False,
        on_click: Callable[[], None] | None = None,
        title_tone: str | None = None,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.setProperty("row", True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setMinimumHeight(theme.ROW_HEIGHT)
        self._clickable = on_click is not None
        if on_click:
            self.clicked.connect(on_click)
            self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(M, 10 if subtitle else 0, M if not chevron else 12, 10 if subtitle else 0)
        layout.setSpacing(12)
        if leading is not None:
            layout.addWidget(leading, 0, Qt.AlignmentFlag.AlignVCenter)

        texts = QVBoxLayout()
        texts.setSpacing(2)
        self.title_label = theme.text_label(title, "body", title_tone)
        self.title_label.setWordWrap(True)
        texts.addWidget(self.title_label)
        self.subtitle_label = None
        if subtitle is not None:
            self.subtitle_label = theme.text_label(subtitle, "subhead", "secondary")
            self.subtitle_label.setWordWrap(True)
            texts.addWidget(self.subtitle_label)
        layout.addLayout(texts, 1)

        self.trailing = None
        if isinstance(trailing, str):
            trailing = theme.text_label(trailing, "body", "secondary")
        if trailing is not None:
            self.trailing = trailing
            layout.addWidget(trailing, 0, Qt.AlignmentFlag.AlignVCenter)
        if chevron:
            layout.addWidget(Icon("chevron.right", "tertiary", 16, 2.2), 0, Qt.AlignmentFlag.AlignVCenter)

    def _set_pressed(self, pressed: bool) -> None:
        self.setProperty("pressed", pressed)
        repolish(self)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if self._clickable and event.button() == Qt.MouseButton.LeftButton:
            self._set_pressed(True)
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._clickable and event.button() == Qt.MouseButton.LeftButton:
            self._set_pressed(False)
            if self.rect().contains(event.position().toPoint()):
                self.clicked.emit()
        super().mouseReleaseEvent(event)


# --------------------------------------------------------------- controls


class ToggleSwitch(QAbstractButton):
    """iOS switch (51×31) with a short animated knob."""

    def __init__(self, checked: bool = False, parent: QWidget | None = None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(51, 31)
        self._offset = 1.0 if checked else 0.0
        self._animation = QPropertyAnimation(self, b"offset", self)
        self._animation.setDuration(theme.ANIMATION_MS - 60)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.toggled.connect(self._animate)
        notifier.changed.connect(self.update)

    def _get_offset(self) -> float:
        return self._offset

    def _set_offset(self, value: float) -> None:
        self._offset = value
        self.update()

    offset = Property(float, _get_offset, _set_offset)

    def _animate(self, checked: bool) -> None:
        self._animation.stop()
        self._animation.setStartValue(self._offset)
        self._animation.setEndValue(1.0 if checked else 0.0)
        self._animation.start()

    def setChecked(self, checked: bool) -> None:  # noqa: N802 (Qt name)
        super().setChecked(checked)
        if not self.signalsBlocked():
            return
        self._offset = 1.0 if checked else 0.0  # silent change: jump
        self.update()

    def sizeHint(self) -> QSize:
        return QSize(51, 31)

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        track_off = theme.color("fill_strong")
        track_on = theme.color("green")
        t = self._offset
        track = theme.blend(track_on, theme.flatten("fill_strong"), t) if t > 0 else track_off
        if not self.isEnabled():
            painter.setOpacity(0.5)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(track)
        painter.drawRoundedRect(QRectF(0, 0, 51, 31), 15.5, 15.5)
        knob_x = 2 + t * 20
        shadow = theme.qcolor("rgba(0, 0, 0, 0.12)")
        painter.setBrush(shadow)
        painter.drawEllipse(QRectF(knob_x, 3, 27, 27))
        painter.setBrush(theme.qcolor("#FFFFFF"))
        painter.drawEllipse(QRectF(knob_x, 2, 27, 27))
        painter.end()


class Slider(QSlider):
    """iOS slider: 4 pt track, accent fill, white 28 pt knob with a soft shadow. Steps of 5 by default."""

    KNOB = 28

    def __init__(self, minimum: int = 0, maximum: int = 100, step: int = 5, parent: QWidget | None = None):
        super().__init__(Qt.Orientation.Horizontal, parent)
        self.setRange(minimum, maximum)
        self.setSingleStep(step)
        self.setPageStep(step * 2)
        self._step = step
        self.setFixedHeight(self.KNOB + 4)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        notifier.changed.connect(self.update)

    def _knob_x(self) -> float:
        span = self.maximum() - self.minimum() or 1
        usable = self.width() - self.KNOB
        return (self.value() - self.minimum()) / span * usable

    def _value_at(self, x: float) -> int:
        usable = max(1, self.width() - self.KNOB)
        fraction = min(1.0, max(0.0, (x - self.KNOB / 2) / usable))
        raw = self.minimum() + fraction * (self.maximum() - self.minimum())
        return int(round(raw / self._step) * self._step)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        self.setValue(self._value_at(event.position().x()))
        self.setSliderDown(True)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self.isSliderDown():
            self.setValue(self._value_at(event.position().x()))

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self.setSliderDown(False)

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        center = self.height() / 2
        left, right = self.KNOB / 2, self.width() - self.KNOB / 2
        knob_x = self._knob_x()
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(theme.color("fill_strong"))
        painter.drawRoundedRect(QRectF(left, center - 2, right - left, 4), 2, 2)
        painter.setBrush(theme.color("accent"))
        painter.drawRoundedRect(QRectF(left, center - 2, knob_x, 4), 2, 2)
        knob = QRectF(knob_x, center - self.KNOB / 2, self.KNOB, self.KNOB)
        painter.setBrush(theme.qcolor("rgba(0, 0, 0, 0.10)"))
        painter.drawEllipse(knob.adjusted(-0.5, 0.5, 0.5, 1.5))
        painter.setBrush(theme.qcolor("#FFFFFF"))
        painter.drawEllipse(knob)
        painter.end()


class SegmentedControl(QWidget):
    """iOS segmented control with a sliding selection pill."""

    current_changed = Signal(int)

    def __init__(self, segments: list[str], current: int = 0, parent: QWidget | None = None):
        super().__init__(parent)
        self.segments = segments
        self._current = current
        self._pill = float(current)
        self.setFixedHeight(32)
        self.setMinimumWidth(80 * len(segments))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._animation = QVariantAnimation(self)
        self._animation.setDuration(theme.ANIMATION_MS)
        self._animation.setEasingCurve(QEasingCurve.Type.OutBack)
        self._animation.valueChanged.connect(self._on_animate)
        notifier.changed.connect(self.update)

    def current(self) -> int:
        return self._current

    def set_current(self, index: int, animate: bool = True) -> None:
        if index == self._current:
            return
        self._current = index
        if animate:
            self._animation.stop()
            self._animation.setStartValue(self._pill)
            self._animation.setEndValue(float(index))
            self._animation.start()
        else:
            self._pill = float(index)
            self.update()
        self.current_changed.emit(index)

    def _on_animate(self, value) -> None:
        self._pill = float(value)
        self.update()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        width = self.width() / len(self.segments)
        index = int(event.position().x() // width)
        self.set_current(max(0, min(len(self.segments) - 1, index)))

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect())
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(theme.flatten("fill", "background") if not theme.is_dark_mode()
                         else theme.flatten("fill", "surface"))
        painter.drawRoundedRect(rect, 9, 9)

        width = rect.width() / len(self.segments)
        # separators between unselected segments
        separator = theme.color("separator")
        for i in range(1, len(self.segments)):
            if abs(i - self._pill) > 0.6 and abs(i - 1 - self._pill) > 0.6:
                painter.fillRect(QRectF(i * width - 0.5, 8, 1, rect.height() - 16), separator)

        pill = QRectF(2 + self._pill * width, 2, width - 4, rect.height() - 4)
        painter.setBrush(theme.qcolor("rgba(0, 0, 0, 0.06)"))
        painter.drawRoundedRect(pill.adjusted(0, 0.5, 0, 1), 7, 7)
        painter.setBrush(theme.color("surface_raised") if theme.is_dark_mode() else theme.color("surface"))
        if theme.is_dark_mode():
            painter.setBrush(theme.qcolor("#636366"))
        painter.drawRoundedRect(pill, 7, 7)

        painter.setPen(theme.color("label"))
        for i, text in enumerate(self.segments):
            painter.setFont(theme.font("footnote", 600 if i == self._current else 500))
            painter.drawText(QRectF(i * width, 0, width, rect.height()), Qt.AlignmentFlag.AlignCenter, text)
        painter.end()


# ----------------------------------------------------------------- screen


class Screen(QWidget):
    """Window body: compact nav bar, scrollable content with a large title, optional bottom bar.

    The compact bar shows the title only after the large title has scrolled away,
    and gets the translucent bar material and a hairline at that moment (iOS 15+).
    """

    def __init__(self, title: str, subtitle: str | None = None, parent: QWidget | None = None):
        super().__init__(parent)
        self.setProperty("screen", True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        # --- compact top bar
        self.top_bar = QWidget()
        self.top_bar.setProperty("bar", "top")
        self.top_bar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.top_bar.setFixedHeight(theme.ROW_HEIGHT)
        bar_layout = QHBoxLayout(self.top_bar)
        bar_layout.setContentsMargins(8, 0, 8, 0)
        self.bar_left = QHBoxLayout()
        self.bar_right = QHBoxLayout()
        self.compact_title = theme.text_label(title, "headline")
        self.compact_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._title_fx = QGraphicsOpacityEffect(self.compact_title)
        self._title_fx.setOpacity(0.0)
        self.compact_title.setGraphicsEffect(self._title_fx)
        self._fade = QPropertyAnimation(self._title_fx, b"opacity", self)
        self._fade.setDuration(180)
        left_holder, right_holder = QWidget(), QWidget()
        left_holder.setLayout(self.bar_left)
        right_holder.setLayout(self.bar_right)
        self.bar_left.setContentsMargins(0, 0, 0, 0)
        self.bar_right.setContentsMargins(0, 0, 0, 0)
        left_holder.setFixedWidth(110)
        right_holder.setFixedWidth(110)
        self.bar_right.addStretch()
        bar_layout.addWidget(left_holder)
        bar_layout.addWidget(self.compact_title, 1)
        bar_layout.addWidget(right_holder)

        # --- content
        self.content = QWidget()
        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setContentsMargins(M, 0, M, 24)
        self.content_layout.setSpacing(theme.SECTION_GAP)

        header = QVBoxLayout()
        header.setSpacing(2)
        header.setContentsMargins(0, 0, 0, 0)
        self.large_title = theme.text_label(title, "largeTitle")
        header.addWidget(self.large_title)
        self.subtitle = theme.text_label(subtitle or "", "subhead", "secondary")
        self.subtitle.setVisible(bool(subtitle))
        header.addWidget(self.subtitle)
        self.header_widget = QWidget()
        self.header_widget.setLayout(header)
        self.content_layout.addWidget(self.header_widget)
        self.content_layout.setSpacing(theme.SECTION_GAP)

        self.scroll = QScrollArea()
        self.scroll.setWidget(self.content)
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.verticalScrollBar().valueChanged.connect(self._on_scroll)

        self.bottom_bar = QWidget()
        self.bottom_bar.setProperty("bar", "bottom")
        self.bottom_bar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.bottom_layout = QHBoxLayout(self.bottom_bar)
        self.bottom_layout.setContentsMargins(M, 8, M, 8)
        self.bottom_bar.hide()

        self.top_line = hairline()
        self.top_line.hide()
        self.bottom_line = hairline()
        self.bottom_line.hide()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.top_bar)
        layout.addWidget(self.top_line)
        layout.addWidget(self.scroll, 1)
        layout.addWidget(self.bottom_line)
        layout.addWidget(self.bottom_bar)
        self._collapsed = False

    def show_bottom_bar(self) -> None:
        self.bottom_bar.show()
        self.bottom_line.show()

    def add(self, widget: QWidget) -> QWidget:
        self.content_layout.addWidget(widget)
        return widget

    def finish(self) -> None:
        """Call after adding all content: pushes it to the top."""
        self.content_layout.addStretch(1)

    def set_title(self, title: str, subtitle: str | None = None) -> None:
        self.large_title.setText(title)
        self.compact_title.setText(title)
        if subtitle is not None:
            self.subtitle.setText(subtitle)
            self.subtitle.setVisible(bool(subtitle))

    def _on_scroll(self, value: int) -> None:
        collapsed = value > self.large_title.height() - 4
        if collapsed == self._collapsed:
            return
        self._collapsed = collapsed
        self.top_bar.setProperty("scrolled", collapsed)
        repolish(self.top_bar)
        self.top_line.setVisible(collapsed)
        self._fade.stop()
        self._fade.setStartValue(self._title_fx.opacity())
        self._fade.setEndValue(1.0 if collapsed else 0.0)
        self._fade.start()


class TabBarButton(QToolButton):
    """Icon above a small label, used in the bottom bar of the main window."""

    def __init__(self, text: str, icon_name: str, on_click: Callable[[], None], parent: QWidget | None = None):
        super().__init__(parent)
        self._icon_name = icon_name
        self.setText(text)
        self.setProperty("variant", "tab")
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.setIconSize(QSize(24, 24))
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clicked.connect(on_click)
        self._render()
        notifier.changed.connect(self._render)

    def _render(self) -> None:
        self.setIcon(icons.icon(self._icon_name, theme.colors().accent, 24, 1.6))


# ------------------------------------------------------------------ sheet


class Sheet(QDialog):
    """Modal sheet: [Cancel]  Title  [Save] bar, grouped content below."""

    def __init__(self, title: str, confirm_text: str = "Save", parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(theme.WINDOW_WIDTH)

        bar = QWidget()
        bar.setProperty("bar", "top")
        bar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        bar.setFixedHeight(56)
        bar_layout = QHBoxLayout(bar)
        bar_layout.setContentsMargins(8, 6, 8, 0)
        self.cancel_button = button("Cancel", "plain")
        self.cancel_button.clicked.connect(self.reject)
        self.confirm_button = button(confirm_text, "plain", strong=True)
        self.confirm_button.setDefault(True)
        self.confirm_button.clicked.connect(self.on_confirm)
        title_label = theme.text_label(title, "headline")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        for side in (self.cancel_button, self.confirm_button):
            side.setFixedWidth(96)
        bar_layout.addWidget(self.cancel_button, 0, Qt.AlignmentFlag.AlignLeft)
        bar_layout.addWidget(title_label, 1)
        bar_layout.addWidget(self.confirm_button, 0, Qt.AlignmentFlag.AlignRight)
        self.cancel_button.setStyleSheet("text-align: left;")
        self.confirm_button.setStyleSheet("text-align: right;")

        self.body = QVBoxLayout()
        self.body.setContentsMargins(M, 12, M, 24)
        self.body.setSpacing(theme.SECTION_GAP)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(bar)
        layout.addLayout(self.body)
        layout.addStretch(1)

    def add(self, widget: QWidget) -> QWidget:
        self.body.addWidget(widget)
        return widget

    def on_confirm(self) -> None:
        self.accept()


def form_row(label: str, field: QWidget, stretch_field: bool = False) -> QWidget:
    """Row for a sheet: label on the left, control on the right (or filling the row)."""
    row = QWidget()
    row.setMinimumHeight(theme.ROW_HEIGHT)
    layout = QHBoxLayout(row)
    layout.setContentsMargins(M, 0, M if not stretch_field else 8, 0)
    layout.setSpacing(12)
    layout.addWidget(theme.text_label(label, "body"))
    if stretch_field:
        layout.addWidget(field, 1)
    else:
        layout.addStretch(1)
        layout.addWidget(field)
    return row


def rounded_clip(widget: QWidget, radius: float) -> QPainterPath:
    path = QPainterPath()
    path.addRoundedRect(QRectF(widget.rect()), radius, radius)
    return path
