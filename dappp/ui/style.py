"""Application-wide style sheet and palette, generated from the tokens in theme.py.

`apply_theme(app)` installs the Fusion style (the same look on macOS and
Windows), the palette and the style sheet, and reinstalls them whenever the
system switches between light and dark mode. Widgets that paint themselves
or show tinted icons connect to `notifier.changed` to refresh.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QGuiApplication, QPalette
from PySide6.QtWidgets import QApplication

from dappp.ui import icons, theme
from dappp.ui.theme import Colors


class _Notifier(QObject):
    changed = Signal()


notifier = _Notifier()

_ASSET_DIR = Path(tempfile.gettempdir()) / "dappp-ui-assets"


def _asset(name: str, shape: str, color: str, stroke: float = 1.75) -> str:
    """Write a tinted icon as an SVG file for use in `image: url(...)`."""
    _ASSET_DIR.mkdir(parents=True, exist_ok=True)
    path = _ASSET_DIR / f"{name}.svg"
    content = icons.svg(shape, color, stroke)
    if not path.exists() or path.read_text() != content:
        path.write_text(content)
    return path.as_posix()


def _hex(value: str) -> str:
    """Opaque hex for SVG files (alpha is dropped)."""
    return theme.qcolor(value).name()


def build_qss(c: Colors) -> str:
    check = _asset("check-white", "check", "#FFFFFF", 3.0)
    chevron = _asset("chevron-down", "chevron.down", "#8E8E93", 2.4)
    # Crisp outline for unchecked circles (a CSS border renders dashed at 1.5 px).
    ring_color = theme.flatten("tertiary").name()
    ring = _asset(f"ring-{ring_color[1:]}", "circle", ring_color, 1.6)
    i = theme.island_colors()
    island_ring_color = theme.qcolor(i.text3).name()
    island_ring = _asset(f"ring-{island_ring_color[1:]}", "circle", island_ring_color, 1.8)
    t = theme.TYPE
    radius_card = theme.RADIUS_CARD
    radius_control = theme.RADIUS_CONTROL
    radius_button = theme.RADIUS_BUTTON

    roles = "\n".join(
        f'QLabel[role="{name}"] {{ font-size: {size}px; font-weight: {weight}; }}'
        for name, (size, weight) in t.items()
    )

    return f"""
* {{
    font-size: {t['body'][0]}px;
    outline: 0;
}}
QWidget {{
    color: {c.label};
    selection-background-color: {c.accent};
    selection-color: {c.on_accent};
}}
QMainWindow, QDialog, QWidget[screen="true"] {{
    background: {c.background};
}}
QScrollArea, QScrollArea > QWidget > QWidget {{
    background: transparent;
    border: none;
}}

/* ---------------------------------------------------------------- text */
QLabel {{ background: transparent; }}
{roles}
QLabel[tone="secondary"] {{ color: {c.secondary}; }}
QLabel[tone="tertiary"] {{ color: {c.tertiary}; }}
QLabel[tone="accent"] {{ color: {c.accent}; }}
QLabel[tone="red"] {{ color: {c.red}; }}
QLabel[sectionHeader="true"] {{
    color: {c.secondary};
    font-size: {t['footnote'][0]}px;
    padding: 0 {theme.MARGIN}px;
}}
QLabel[sectionFooter="true"] {{
    color: {c.secondary};
    font-size: {t['footnote'][0]}px;
    padding: 0 {theme.MARGIN}px;
}}

/* --------------------------------------------------------- surfaces */
QFrame[card="true"] {{
    background: {c.surface};
    border: none;
    border-radius: {radius_card}px;
}}
QWidget[bar="top"] {{
    background: {c.background};
}}
QWidget[bar="top"][scrolled="true"] {{
    background: {c.bar};
}}
QWidget[bar="bottom"] {{
    background: {c.bar};
}}
QWidget[row="true"] {{
    background: transparent;
    border-radius: 0;
}}
QWidget[row="true"][pressed="true"] {{
    background: {c.fill_strong};
}}

/* ---------------------------------------------------------- buttons */
QPushButton, QToolButton {{
    background: transparent;
    border: none;
    color: {c.accent};
    font-size: {t['body'][0]}px;
    padding: 0 4px;
    min-height: {theme.ROW_HEIGHT}px;
}}
QPushButton:pressed, QToolButton:pressed {{ color: {c.accent_pressed}; }}
QPushButton:disabled, QToolButton:disabled {{ color: {c.tertiary}; }}
QPushButton[variant="filled"] {{
    background: {c.accent};
    color: {c.on_accent};
    border-radius: {radius_button}px;
    font-weight: 600;
    min-height: 50px;
    padding: 0 20px;
}}
QPushButton[variant="filled"]:pressed {{ background: {c.accent_pressed}; }}
QPushButton[variant="filled"]:disabled {{ background: {c.fill}; color: {c.tertiary}; }}
QPushButton[variant="gray"] {{
    background: {c.fill};
    color: {c.accent};
    border-radius: {radius_button}px;
    font-weight: 600;
    min-height: 50px;
    padding: 0 20px;
}}
QPushButton[variant="gray"]:pressed {{ background: {c.fill_strong}; }}
QPushButton[variant="destructive"] {{
    background: {c.fill};
    color: {c.red};
    border-radius: {radius_button}px;
    font-weight: 600;
    min-height: 50px;
    padding: 0 20px;
}}
QPushButton[variant="destructive"]:pressed {{ background: {c.fill_strong}; }}
QPushButton[variant="plain"] {{ padding: 0 8px; }}
QPushButton[variant="header"] {{
    font-size: {t['subhead'][0]}px;
    min-height: 18px;
    max-height: 18px;
    padding: 0 {theme.MARGIN}px 0 8px;
}}
QPushButton[variant="plain"][strong="true"] {{ font-weight: 600; }}
QPushButton[variant="plain"][tone="red"] {{ color: {c.red}; }}
QPushButton[variant="row"] {{
    text-align: left;
    padding: 0 {theme.MARGIN}px;
    border-radius: 0;
}}
QPushButton[variant="row"]:pressed {{ background: {c.fill_strong}; }}
QPushButton[variant="row"][tone="red"] {{ color: {c.red}; }}
QToolButton[variant="icon"] {{
    min-width: {theme.ROW_HEIGHT}px;
    min-height: {theme.ROW_HEIGHT}px;
    max-width: {theme.ROW_HEIGHT}px;
    max-height: {theme.ROW_HEIGHT}px;
    padding: 0;
    border-radius: {theme.ROW_HEIGHT // 2}px;
}}
QToolButton[variant="icon"]:pressed {{ background: {c.fill}; }}
QToolButton[variant="tab"] {{
    color: {c.accent};
    font-size: {t['caption2'][0]}px;
    font-weight: 500;
    padding: 4px 0 2px 0;
    min-height: 49px;
}}
QToolButton[variant="tab"]:pressed {{ color: {c.accent_pressed}; background: {c.fill}; border-radius: 10px; }}

/* ----------------------------------------------------------- inputs */
QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDateEdit, QDateTimeEdit {{
    background: {c.fill};
    border: none;
    border-radius: {radius_control + 2}px;
    padding: 0 12px;
    min-height: 36px;
    color: {c.label};
    selection-background-color: {c.accent};
}}
QTextEdit, QPlainTextEdit {{ padding: 8px 8px; }}
QTextEdit[inline="true"] {{ background: transparent; border-radius: 0; padding: 4px 0; }}
QLineEdit[inline="true"], QSpinBox[inline="true"], QDateEdit[inline="true"],
QDateTimeEdit[inline="true"] {{
    background: transparent;
    border-radius: 0;
    padding: 0;
    min-height: {theme.ROW_HEIGHT}px;
}}
QSpinBox[inline="true"], QDateEdit[inline="true"], QDateTimeEdit[inline="true"] {{
    background: {c.fill};
    border-radius: {radius_control}px;
    padding: 0 10px;
    min-height: 34px;
    max-height: 34px;
}}
QSpinBox::up-button, QSpinBox::down-button {{ width: 0; border: none; }}
QDateEdit::drop-down, QDateTimeEdit::drop-down {{ width: 0; border: none; }}
QDateEdit::down-arrow, QDateTimeEdit::down-arrow {{ image: none; }}

QComboBox {{
    background: transparent;
    border: none;
    padding: 0 0 0 0;
    min-height: {theme.ROW_HEIGHT}px;
    color: {c.label};
}}
QComboBox[inline="value"] {{ color: {c.secondary}; }}
QComboBox::drop-down {{
    border: none;
    width: 22px;
    subcontrol-position: center right;
}}
QComboBox::down-arrow {{
    image: url("{chevron}");
    width: 13px;
    height: 13px;
}}
QComboBox QAbstractItemView {{
    background: {c.surface_raised};
    border: 1px solid {c.separator};
    border-radius: {radius_control}px;
    padding: 4px;
    selection-background-color: {c.accent};
    selection-color: {c.on_accent};
    outline: 0;
}}

/* ----------------------------------------------------- check circles */
QCheckBox {{
    spacing: 12px;
    background: transparent;
    min-height: {theme.ROW_HEIGHT}px;
}}
QCheckBox[bare="true"] {{ min-height: 0; spacing: 0; }}
QCheckBox::indicator {{
    width: 24px;
    height: 24px;
    border: none;
    background: transparent;
    image: url("{ring}");
}}
QCheckBox::indicator:checked {{
    border-radius: 11px;
    margin: 1px;
    width: 22px;
    height: 22px;
    background: {c.accent};
    image: url("{check}");
}}
QCheckBox::indicator:disabled {{ border-color: {c.fill_strong}; }}
QCheckBox::indicator:checked:disabled {{ background: {c.fill_strong}; border-color: transparent; }}

/* ---------------------------------------------------------- misc */
QProgressBar {{
    background: {c.fill_strong};
    border: none;
    border-radius: 2px;
    min-height: 4px;
    max-height: 4px;
    text-align: center;
    color: transparent;
}}
QProgressBar::chunk {{ background: {c.accent}; border-radius: 2px; }}

QSlider {{ min-height: 30px; background: transparent; }}
QSlider::groove:horizontal {{
    height: 4px;
    background: {c.fill_strong};
    border-radius: 2px;
}}
QSlider::sub-page:horizontal {{ background: {c.accent}; border-radius: 2px; }}
QSlider::handle:horizontal {{
    background: #FFFFFF;
    width: 26px;
    height: 26px;
    margin: -11px 0;
    border-radius: 13px;
    border: 0.5px solid rgba(0, 0, 0, 0.12);
}}

QScrollBar:vertical {{
    background: transparent;
    width: 8px;
    margin: 4px 2px 4px 0;
}}
QScrollBar::handle:vertical {{
    background: {c.fill};
    border-radius: 3px;
    min-height: 40px;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 8px;
    margin: 0 4px 2px 4px;
}}
QScrollBar::handle:horizontal {{
    background: {c.fill};
    border-radius: 3px;
    min-width: 40px;
}}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{
    width: 0; height: 0; background: transparent; border: none;
}}

QToolTip {{
    background: {c.surface_raised};
    color: {c.label};
    border: 1px solid {c.separator};
    border-radius: 6px;
    padding: 6px 8px;
    font-size: {t['footnote'][0]}px;
}}

QMessageBox, QInputDialog, QColorDialog {{ background: {c.surface}; }}
QMessageBox QLabel {{ font-size: {t['subhead'][0]}px; }}
QMessageBox QPushButton, QInputDialog QPushButton, QColorDialog QPushButton,
QDialogButtonBox QPushButton {{
    background: {c.fill};
    border-radius: {radius_control}px;
    min-height: 32px;
    min-width: 80px;
    padding: 0 14px;
    font-weight: 600;
}}
QMessageBox QPushButton:default, QInputDialog QPushButton:default,
QDialogButtonBox QPushButton:default {{
    background: {c.accent};
    color: {c.on_accent};
}}

QCalendarWidget QWidget {{ background: {c.surface_raised}; }}
QCalendarWidget QAbstractItemView {{
    background: {c.surface_raised};
    selection-background-color: {c.accent};
    selection-color: {c.on_accent};
    font-size: {t['subhead'][0]}px;
}}
QCalendarWidget QToolButton {{ color: {c.label}; font-weight: 600; min-height: 32px; }}
QCalendarWidget QWidget#qt_calendar_navigationbar {{ background: {c.surface_raised}; }}

/* ------------------------------------------------- menu-bar island (Monocle look) */
QLabel[island="true"] {{ color: {i.text}; letter-spacing: -0.04px; }}
QLabel[island="true"][tone="secondary"] {{ color: {i.text2}; }}
QLabel[island="true"][tone="tertiary"] {{ color: {i.text3}; }}
QLineEdit[island="true"] {{
    font-size: {t['monoLabel'][0]}px;
    color: {i.text};
    background: transparent;
    border: none;
    border-radius: 0;
    padding: 0;
    min-height: 22px;
    max-height: 22px;
    selection-background-color: {i.accent};
}}
QCheckBox[island="true"] {{ min-height: 0; spacing: 0; }}
QCheckBox[island="true"]::indicator {{
    width: 18px; height: 18px; border: none; background: transparent; image: url("{island_ring}");
}}
QCheckBox[island="true"]::indicator:checked {{
    width: 16px; height: 16px; margin: 1px; border-radius: 8px;
    background: {i.accent}; image: url("{check}");
}}
QMenu[island="true"] {{
    background: {i.panel};
    border: 1px solid {i.panel_edge};
    border-radius: 12px;
    padding: 5px;
    color: {i.text};
    font-size: {t['monoLabel'][0]}px;
}}
QMenu[island="true"]::item {{ padding: 6px 22px 6px 10px; border-radius: 7px; }}
QMenu[island="true"]::item:selected {{ background: {i.control_hover}; color: {i.text}; }}
QMenu[island="true"]::indicator {{ width: 0; }}

QMenu {{
    background: {c.surface_raised};
    border: 1px solid {c.separator};
    border-radius: {radius_control}px;
    padding: 4px;
}}
QMenu::item {{ padding: 6px 16px; border-radius: 5px; }}
QMenu::item:selected {{ background: {c.accent}; color: {c.on_accent}; }}
"""


def _palette(c: Colors) -> QPalette:
    q = theme.qcolor
    palette = QPalette()
    roles = QPalette.ColorRole
    for role, value in (
        (roles.Window, c.background),
        (roles.Base, c.surface),
        (roles.AlternateBase, c.surface),
        (roles.WindowText, c.label),
        (roles.Text, c.label),
        (roles.ButtonText, c.accent),
        (roles.Button, c.surface),
        (roles.Highlight, c.accent),
        (roles.HighlightedText, c.on_accent),
        (roles.ToolTipBase, c.surface_raised),
        (roles.ToolTipText, c.label),
        (roles.Link, c.accent),
        (roles.Accent, c.accent),
    ):
        palette.setColor(role, q(value))
    palette.setColor(roles.PlaceholderText, q(c.tertiary))
    palette.setColor(roles.Mid, q(c.separator))
    palette.setColor(QPalette.ColorGroup.Disabled, roles.Text, q(c.tertiary))
    palette.setColor(QPalette.ColorGroup.Disabled, roles.WindowText, q(c.tertiary))
    palette.setColor(QPalette.ColorGroup.Disabled, roles.ButtonText, q(c.tertiary))
    return palette


def _install(app: QApplication) -> None:
    c = theme.colors()
    app.setPalette(_palette(c))
    app.setStyleSheet(build_qss(c))
    notifier.changed.emit()


def apply_theme(app: QApplication) -> None:
    """Install style, palette and style sheet; follow light/dark switches."""
    app.setStyle("Fusion")
    _install(app)
    if not getattr(app, "_dappp_theme_hooked", False):
        QGuiApplication.styleHints().colorSchemeChanged.connect(lambda _scheme: _install(app))
        app._dappp_theme_hooked = True  # type: ignore[attr-defined]
