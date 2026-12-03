"""Colours and small visual helpers that work in both light and dark mode.

The app uses the system style and palette, so it follows the macOS (or
Windows) light/dark setting automatically. Only the heatmap needs its own
colours, with one set for light and one for dark mode.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QIcon, QPainter, QPalette, QPixmap
from PySide6.QtWidgets import QApplication, QLabel

# Index 0 = no data, 1-4 = worse -> better, 5 = bonus day (score above 100)
HEATMAP_LIGHT = ["#E3E5E8", "#C6E9C8", "#8FD49A", "#45B75E", "#26843F", "#145A2A"]
# In dark mode "better" means brighter.
HEATMAP_DARK = ["#33373D", "#123D22", "#17602F", "#22893F", "#3CBF5A", "#7EEB92"]

LEVEL_LIMITS = [25, 50, 75]  # score < 25 -> level 1, < 50 -> 2, < 75 -> 3, <= 100 -> 4


def is_dark_mode() -> bool:
    """True when the system (or app) uses a dark colour scheme."""
    scheme = QGuiApplication.styleHints().colorScheme()
    if scheme == Qt.ColorScheme.Dark:
        return True
    if scheme == Qt.ColorScheme.Light:
        return False
    # Unknown: guess from the window background colour.
    return QApplication.palette().window().color().lightness() < 128


def score_level(score: float | None) -> int:
    """Map a score to a heatmap level 0-5."""
    if score is None:
        return 0
    if score > 100:
        return 5
    for level, limit in enumerate(LEVEL_LIMITS, start=1):
        if score < limit:
            return level
    return 4


def heatmap_color(score: float | None) -> QColor:
    colors = HEATMAP_DARK if is_dark_mode() else HEATMAP_LIGHT
    return QColor(colors[score_level(score)])


def level_colors() -> list[QColor]:
    colors = HEATMAP_DARK if is_dark_mode() else HEATMAP_LIGHT
    return [QColor(c) for c in colors]


def format_score(score: float | None) -> str:
    return "–" if score is None else f"{score:.0f}"


def color_icon(hex_color: str, size: int = 12) -> QIcon:
    """Small round colour swatch, used next to category names."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(hex_color))
    painter.drawEllipse(0, 0, size, size)
    painter.end()
    return QIcon(pixmap)


def section_title(text: str) -> QLabel:
    """Bold label used as a heading of a section."""
    label = QLabel(text)
    font = label.font()
    font.setBold(True)
    label.setFont(font)
    return label


def scaled_font(base: QFont, factor: float, bold: bool = False) -> QFont:
    font = QFont(base)
    font.setPointSizeF(base.pointSizeF() * factor)
    font.setBold(bold)
    return font


class MutedLabel(QLabel):
    """Secondary (grey) text that stays readable when light/dark mode switches."""

    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        self._apply_color()

    def _apply_color(self) -> None:
        palette = self.palette()
        grey = QApplication.palette().color(QPalette.ColorRole.PlaceholderText)
        palette.setColor(QPalette.ColorRole.WindowText, grey)
        self.setPalette(palette)

    def changeEvent(self, event: QEvent) -> None:
        if event.type() == QEvent.Type.ApplicationPaletteChange:
            self._apply_color()
        super().changeEvent(event)


def muted_label(text: str = "") -> QLabel:
    return MutedLabel(text)
