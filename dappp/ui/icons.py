"""Thin-stroke line icons (24×24 grid, 1.75 px stroke, round caps and joins).

The shapes follow the look of Lucide / SF Symbols outlines. They are kept
as SVG snippets and tinted at render time, so one icon works in every
colour and in light and dark mode.
"""

from __future__ import annotations

import math
from functools import lru_cache

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QGuiApplication, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer


def _gear() -> str:
    """Gear outline with 8 rounded teeth, computed so it stays symmetric."""
    teeth, outer, inner = 8, 10.0, 7.6
    points = []
    for i in range(teeth * 4):
        angle = (i / (teeth * 4)) * 2 * math.pi - math.pi / 2
        radius = outer if i % 4 in (1, 2) else inner
        points.append(f"{12 + radius * math.cos(angle):.2f},{12 + radius * math.sin(angle):.2f}")
    return f'<polygon points="{" ".join(points)}"/><circle cx="12" cy="12" r="3"/>'


SHAPES = {
    "calendar": '<rect x="3" y="4.5" width="18" height="16.5" rx="3"/>'
    '<path d="M8 2.5v4M16 2.5v4M3 10h18"/>',
    "list": '<path d="M9 6h12M9 12h12M9 18h12"/>'
    '<circle cx="4.5" cy="6" r="0.6" fill="currentColor"/><circle cx="4.5" cy="12" r="0.6" fill="currentColor"/>'
    '<circle cx="4.5" cy="18" r="0.6" fill="currentColor"/>',
    "target": '<circle cx="12" cy="12" r="9.5"/><circle cx="12" cy="12" r="5.5"/>'
    '<circle cx="12" cy="12" r="1.5"/>',
    "gear": _gear(),
    "play": '<path d="M7 4.5v15l12.5-7.5z" fill="currentColor"/>',
    "pause": '<rect x="6" y="4.5" width="4" height="15" rx="1" fill="currentColor" stroke="none"/>'
    '<rect x="14" y="4.5" width="4" height="15" rx="1" fill="currentColor" stroke="none"/>',
    "stop": '<rect x="5.5" y="5.5" width="13" height="13" rx="2.5" fill="currentColor" stroke="none"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "plus.circle": '<circle cx="12" cy="12" r="9.5" fill="currentColor" stroke="none"/>'
    '<path d="M12 7.5v9M7.5 12h9" stroke="#FFFFFF" stroke-width="2"/>',
    "xmark": '<path d="M17 7 7 17M7 7l10 10"/>',
    "xmark.circle": '<circle cx="12" cy="12" r="9.5"/><path d="m15 9-6 6M9 9l6 6"/>',
    "check": '<path d="M20 6.5 9.5 17 4 11.5"/>',
    "check.circle": '<circle cx="12" cy="12" r="9.5" fill="currentColor" stroke="none"/>'
    '<path d="m7.5 12.2 3 3 6-6.4" stroke="#FFFFFF" stroke-width="2"/>',
    "circle": '<circle cx="12" cy="12" r="9.5"/>',
    "power": '<path d="M12 3.5v8"/><path d="M17.3 6.8a7.5 7.5 0 1 1-10.6 0"/>',
    "window": '<rect x="3" y="4.5" width="18" height="15" rx="3"/><path d="M3 9h18"/>',
    "chevron.updown": '<path d="m8 9.5 4-4 4 4M8 14.5l4 4 4-4"/>',
    "dot": '<circle cx="12" cy="12" r="11" fill="currentColor" stroke="none"/>',
    "check.circle.outline": '<circle cx="12" cy="12" r="9.5"/><path d="m8 12.2 2.8 2.8 5.2-5.6"/>',
    "chevron.left": '<path d="M15 18.5 8.5 12 15 5.5"/>',
    "chevron.right": '<path d="m9 18.5 6.5-6.5L9 5.5"/>',
    "chevron.down": '<path d="m6 9 6 6 6-6"/>',
    "clock": '<circle cx="12" cy="12" r="9.5"/><path d="M12 6.5V12l3.5 2"/>',
    "flame": '<path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.07-2.14-.22-4.05 2-6 '
    '.5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.15.43-2.29 1-3a2.5 2.5 0 0 0 2.5 2.5z"/>',
    "trash": '<path d="M3.5 6h17M18.5 6v13.5a2 2 0 0 1-2 2h-9a2 2 0 0 1-2-2V6M8.5 6V4.5a2 2 0 0 1 2-2h3'
    'a2 2 0 0 1 2 2V6M10 11v6M14 11v6"/>',
    "archive": '<rect x="2.5" y="3.5" width="19" height="5" rx="1.5"/>'
    '<path d="M4.5 8.5v10a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2v-10M10 12.5h4"/>',
    "tray": '<path d="M21.5 12.5h-6l-2 3h-3l-2-3h-6"/><path d="M5.5 5.5 2.5 12.5v6a2 2 0 0 0 2 2h15'
    'a2 2 0 0 0 2-2v-6l-3-7a2 2 0 0 0-1.8-1H7.3a2 2 0 0 0-1.8 1z"/>',
}


def svg(name: str, color: str, stroke: float = 1.75) -> str:
    body = SHAPES[name].replace("currentColor", color)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round">'
        f"{body}</svg>"
    )


def _ratio() -> float:
    screen = QGuiApplication.primaryScreen()
    return max(2.0, screen.devicePixelRatio()) if screen else 2.0


@lru_cache(maxsize=512)
def _pixmap(name: str, color: str, size: int, stroke: float, ratio: float) -> QPixmap:
    renderer = QSvgRenderer(QByteArray(svg(name, color, stroke).encode()))
    pixmap = QPixmap(round(size * ratio), round(size * ratio))
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter, QRectF(0, 0, pixmap.width(), pixmap.height()))
    painter.end()
    pixmap.setDevicePixelRatio(ratio)
    return pixmap


def pixmap(name: str, color: str, size: int = 22, stroke: float = 1.75) -> QPixmap:
    """Icon tinted with `color` (a hex or rgba token value)."""
    from dappp.ui.theme import qcolor

    tint = qcolor(color)
    hex_color = tint.name()
    if tint.alphaF() < 1:
        # SVG has no rgba(), so blend alpha via fill-opacity on the whole drawing instead.
        hex_color = tint.name()
    result = _pixmap(name, hex_color, size, stroke, _ratio())
    if tint.alphaF() < 1:
        faded = QPixmap(result.size())
        faded.setDevicePixelRatio(result.devicePixelRatio())
        faded.fill(Qt.GlobalColor.transparent)
        painter = QPainter(faded)
        painter.setOpacity(tint.alphaF())
        painter.drawPixmap(0, 0, result)
        painter.end()
        return faded
    return result


def icon(name: str, color: str, size: int = 22, stroke: float = 1.75) -> QIcon:
    return QIcon(pixmap(name, color, size, stroke))
