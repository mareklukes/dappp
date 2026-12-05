"""Tray icon (macOS menu bar / Windows notification area).

- The menu has Start / Pause / Stop, Open DAPPP and Quit.
- macOS: the running time is drawn into the menu bar icon itself ("▶ 25:13").
  Qt keeps the width of a wide icon there, and `setIsMask(True)` makes it a
  template image, so macOS colours it correctly in light and dark menu bars.
- Windows: tray icons are small squares, so the icon only shows the state
  (grey = idle, green = running, orange = paused) and the time is in the tooltip.
"""

from __future__ import annotations

import sys
from typing import Callable

from PySide6.QtCore import QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QAction, QColor, QFont, QFontMetrics, QIcon, QPainter, QPixmap, QPolygonF
from PySide6.QtWidgets import QMenu, QMessageBox, QSystemTrayIcon

from dappp import APP_NAME
from dappp.app.controller import AppController
from dappp.core.session_service import SessionError
from dappp.core.timeutils import format_clock

IS_MAC = sys.platform == "darwin"

STATE_COLORS = {"idle": "#8A8F98", "running": "#2EAD6B", "paused": "#F0A030"}


def _draw_symbol(painter: QPainter, state: str, rect: QRectF, color: QColor) -> None:
    """Draw ● (idle), ▶ (running) or ❚❚ (paused) inside rect."""
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(color)
    x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()
    if state == "running":
        painter.drawPolygon(QPolygonF([
            QPointF(x + w * 0.22, y + h * 0.15),
            QPointF(x + w * 0.88, y + h * 0.5),
            QPointF(x + w * 0.22, y + h * 0.85),
        ]))
    elif state == "paused":
        bar = w * 0.24
        painter.drawRect(QRectF(x + w * 0.18, y + h * 0.18, bar, h * 0.64))
        painter.drawRect(QRectF(x + w * 0.58, y + h * 0.18, bar, h * 0.64))
    else:
        pen_width = w * 0.14
        painter.setBrush(Qt.BrushStyle.NoBrush)
        pen = painter.pen()
        pen.setStyle(Qt.PenStyle.SolidLine)
        pen.setColor(color)
        pen.setWidthF(pen_width)
        painter.setPen(pen)
        painter.drawEllipse(rect.adjusted(w * 0.14, h * 0.14, -w * 0.14, -h * 0.14))
        painter.drawLine(QPointF(x + w * 0.5, y + h * 0.5), QPointF(x + w * 0.5, y + h * 0.28))
        painter.drawLine(QPointF(x + w * 0.5, y + h * 0.5), QPointF(x + w * 0.68, y + h * 0.5))


def windows_icon(state: str) -> QIcon:
    """Square coloured icon for the Windows tray."""
    size = 64
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(STATE_COLORS[state]))
    painter.drawEllipse(QRectF(2, 2, size - 4, size - 4))
    _draw_symbol(painter, state, QRectF(16, 16, 32, 32), QColor("white"))
    painter.end()
    return QIcon(pixmap)


def mac_menu_bar_icon(state: str, text: str) -> QIcon:
    """Black template image with a symbol and optional text, e.g. '▶ 25:13'."""
    height = 44  # drawn at 2x for Retina, Qt scales it to the menu bar height
    font = QFont()
    font.setPixelSize(30)
    font.setBold(True)
    text_width = QFontMetrics(font).horizontalAdvance(text) if text else 0
    symbol = height - 8
    width = symbol + (text_width + 10 if text else 0)

    pixmap = QPixmap(width, height)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    black = QColor("black")
    _draw_symbol(painter, state, QRectF(0, 4, symbol, symbol), black)
    if text:
        painter.setPen(black)
        painter.setFont(font)
        painter.drawText(
            QRectF(symbol + 8, 0, text_width + 2, height),
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
            text,
        )
    painter.end()
    icon = QIcon(pixmap)
    icon.setIsMask(True)  # template image: macOS picks the right colour
    return icon


class TrayIcon(QSystemTrayIcon):
    def __init__(
        self,
        controller: AppController,
        show_window: Callable[[], None],
        quit_app: Callable[[], None],
    ):
        super().__init__()
        self.controller = controller
        self._last_icon_key: tuple[str, str] | None = None

        menu = QMenu()
        self.status_action = QAction("Not running", menu)
        self.status_action.setEnabled(False)
        self.start_stop_action = QAction("Start", menu)
        self.start_stop_action.triggered.connect(self._toggle_start_stop)
        self.pause_action = QAction("Pause", menu)
        self.pause_action.triggered.connect(self._run(controller.toggle_pause))
        open_action = QAction(f"Open {APP_NAME}", menu)
        open_action.triggered.connect(show_window)
        quit_action = QAction(f"Quit {APP_NAME}", menu)
        quit_action.triggered.connect(quit_app)

        menu.addAction(self.status_action)
        menu.addSeparator()
        menu.addAction(self.start_stop_action)
        menu.addAction(self.pause_action)
        menu.addSeparator()
        menu.addAction(open_action)
        menu.addAction(quit_action)
        self._menu = menu  # keep a reference
        self.setContextMenu(menu)

        self._show_window = show_window
        self._island = None
        self.activated.connect(self._on_activated)

        controller.tick.connect(self.refresh)
        controller.session_changed.connect(self.refresh)
        self.refresh()

    # ------------------------------------------------------------ refresh

    def refresh(self) -> None:
        session = self.controller.sessions.current()
        if session is None:
            state, clock = "idle", ""
            status = "Not running"
        else:
            state = "paused" if session.is_paused else "running"
            clock = format_clock(self.controller.sessions.elapsed_seconds())
            category = self.controller.db.categories.get(session.category_id)
            name = category.name if category else ""
            status = f"{'Paused' if session.is_paused else 'Running'}: {clock} · {name}"

        self.status_action.setText(status)
        self.start_stop_action.setText("Stop" if session else "Start")
        self.pause_action.setEnabled(session is not None)
        self.pause_action.setText("Resume" if session and session.is_paused else "Pause")
        self.setToolTip(f"{APP_NAME} – {status}")

        # Only redraw the icon when it really changes.
        key = (state, clock if IS_MAC else "")
        if key != self._last_icon_key:
            self._last_icon_key = key
            self.setIcon(mac_menu_bar_icon(state, clock) if IS_MAC else windows_icon(state))

    # ------------------------------------------------------------ actions

    def _run(self, action):
        def handler():
            try:
                action()
            except SessionError as error:
                QMessageBox.warning(None, APP_NAME, str(error))

        return handler

    def _toggle_start_stop(self) -> None:
        if self.controller.is_running():
            self._run(self.controller.stop_session)()
        else:
            self._run(self.controller.start_session)()

    def set_island(self, island) -> None:
        """Use the Control Center style island instead of the plain menu.

        macOS: any click on the menu-bar icon opens the island (the island has Quit).
        Windows: left click opens the island, double click the window, right click the menu.
        """
        self._island = island
        if IS_MAC:
            self.setContextMenu(None)

    def anchor(self) -> QRect:
        """Screen rectangle of the icon (falls back to the top-right corner)."""
        rect = self.geometry()
        if rect.isValid() and not rect.isEmpty():
            return rect
        from PySide6.QtGui import QGuiApplication

        area = QGuiApplication.primaryScreen().geometry()
        return QRect(area.right() - 120, area.top(), 24, 24)

    def show_island(self) -> None:
        if self._island is not None and not self._island.isVisible():
            self._island.toggle_at(self.anchor())

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if self._island is not None and reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.Context if IS_MAC else QSystemTrayIcon.ActivationReason.Unknown,
        ):
            self._island.toggle_at(self.anchor())
            return
        if IS_MAC:
            return
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self._show_window()
