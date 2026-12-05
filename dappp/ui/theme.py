"""Design tokens: the single source of truth for colours, type, spacing and radii.

The look follows Apple's iOS Human Interface Guidelines (grouped backgrounds,
white / elevated surfaces, one accent colour, SF type scale). Every widget,
the style sheet (`style.py`) and all custom painting read their values from here,
so nothing is hard-coded in the components.

Light and dark mode have their own colour sets. `colors()` returns the set for
the current system scheme.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QLabel

# --------------------------------------------------------------------- colours


@dataclass(frozen=True)
class Colors:
    background: str  # grouped background (behind cards)
    surface: str  # cards, grouped lists
    surface_raised: str  # controls on a card (segmented pill, sheet on black)
    label: str
    secondary: str  # secondary label
    tertiary: str  # placeholder / disabled
    separator: str
    fill: str  # neutral control fill (gray buttons, search fields, switch off)
    fill_strong: str  # pressed rows, track of progress bars
    bar: str  # nav / tab bar material
    accent: str
    accent_pressed: str
    red: str
    orange: str
    green: str
    on_accent: str  # text on accent colour


LIGHT = Colors(
    background="#F2F2F7",
    surface="#FFFFFF",
    surface_raised="#FFFFFF",
    label="#000000",
    secondary="rgba(60, 60, 67, 0.6)",
    tertiary="rgba(60, 60, 67, 0.3)",
    separator="rgba(60, 60, 67, 0.29)",
    fill="rgba(118, 118, 128, 0.12)",
    fill_strong="rgba(120, 120, 128, 0.2)",
    bar="rgba(249, 249, 249, 0.94)",
    accent="#007AFF",
    accent_pressed="#0062CC",
    red="#FF3B30",
    orange="#FF9500",
    green="#34C759",
    on_accent="#FFFFFF",
)

DARK = Colors(
    background="#000000",
    surface="#1C1C1E",
    surface_raised="#2C2C2E",
    label="#FFFFFF",
    secondary="rgba(235, 235, 245, 0.6)",
    tertiary="rgba(235, 235, 245, 0.3)",
    separator="rgba(84, 84, 88, 0.65)",
    fill="rgba(118, 118, 128, 0.24)",
    fill_strong="rgba(120, 120, 128, 0.36)",
    bar="rgba(22, 22, 23, 0.94)",
    accent="#0A84FF",
    accent_pressed="#409CFF",
    red="#FF453A",
    orange="#FF9F0A",
    green="#30D158",
    on_accent="#FFFFFF",
)


@dataclass(frozen=True)
class IslandColors:
    """Monocle-inspired palette for the menu-bar island (warm neutrals, one accent)."""

    panel: str
    panel_edge: str  # 0.5 pt outline of the panel
    panel_highlight: str  # 1 pt inner highlight along the top edge
    tile: str
    tile_hover: str
    tile_sheen: str  # top of the vertical sheen gradient
    tile_edge: str  # inset top highlight of tiles
    tile_outline: str
    shadow: str
    text: str
    text2: str  # values
    text3: str  # captions
    control: str  # circle buttons, empty bars
    control_hover: str
    hero: str  # the primary circle button
    on_hero: str
    accent: str
    red: str


ISLAND_DARK = IslandColors(
    panel="rgba(22, 22, 21, 0.97)",
    panel_edge="rgba(255, 255, 255, 0.12)",
    panel_highlight="rgba(255, 255, 255, 0.06)",
    tile="rgba(236, 236, 234, 0.07)",
    tile_hover="rgba(236, 236, 234, 0.11)",
    tile_sheen="rgba(255, 255, 255, 0.07)",
    tile_edge="rgba(255, 255, 255, 0.10)",
    tile_outline="rgba(0, 0, 0, 0.50)",
    shadow="rgba(0, 0, 0, 0.55)",
    text="#ECECEA",
    text2="rgba(236, 236, 234, 0.80)",
    text3="#7B7B77",
    control="rgba(236, 236, 234, 0.08)",
    control_hover="rgba(236, 236, 234, 0.16)",
    hero="#ECECEA",
    on_hero="#141413",
    accent="#0A84FF",
    red="#FF6961",
)

ISLAND_LIGHT = IslandColors(
    panel="rgba(239, 239, 236, 0.97)",
    panel_edge="rgba(0, 0, 0, 0.10)",
    panel_highlight="rgba(255, 255, 255, 0.9)",
    tile="rgba(255, 255, 255, 0.92)",
    tile_hover="rgba(255, 255, 255, 1.0)",
    tile_sheen="rgba(255, 255, 255, 0.0)",
    tile_edge="rgba(255, 255, 255, 1.0)",
    tile_outline="rgba(20, 20, 18, 0.07)",
    shadow="rgba(60, 50, 40, 0.13)",
    text="#1C1C1A",
    text2="rgba(28, 28, 26, 0.75)",
    text3="#8E8E89",
    control="rgba(28, 28, 26, 0.06)",
    control_hover="rgba(28, 28, 26, 0.11)",
    hero="#1C1C1A",
    on_hero="#F6F6F3",
    accent="#007AFF",
    red="#FF3B30",
)


def island_colors() -> IslandColors:
    return ISLAND_DARK if is_dark_mode() else ISLAND_LIGHT


def icolor(name: str) -> QColor:
    """Island token as a QColor, e.g. icolor('tile')."""
    return qcolor(getattr(island_colors(), name))


def is_dark_mode() -> bool:
    """True when the system (or app) uses a dark colour scheme."""
    scheme = QGuiApplication.styleHints().colorScheme()
    if scheme == Qt.ColorScheme.Dark:
        return True
    if scheme == Qt.ColorScheme.Light:
        return False
    return QApplication.palette().window().color().lightness() < 128


def colors() -> Colors:
    return DARK if is_dark_mode() else LIGHT


def qcolor(value: str) -> QColor:
    """QColor from '#RRGGBB' or 'rgba(r, g, b, a)' (a = 0-1)."""
    value = value.strip()
    if value.startswith("rgba"):
        r, g, b, a = (part.strip() for part in value[value.index("(") + 1 : -1].split(","))
        color = QColor(int(r), int(g), int(b))
        color.setAlphaF(float(a))
        return color
    return QColor(value)


def color(name: str) -> QColor:
    """Token colour of the current scheme as a QColor, e.g. color('accent')."""
    return qcolor(getattr(colors(), name))


def blend(top: QColor, bottom: QColor, amount: float) -> QColor:
    """`amount` of `top` over `bottom` (both opaque)."""
    return QColor(
        round(top.red() * amount + bottom.red() * (1 - amount)),
        round(top.green() * amount + bottom.green() * (1 - amount)),
        round(top.blue() * amount + bottom.blue() * (1 - amount)),
    )


def flatten(name: str, on: str = "surface") -> QColor:
    """A translucent token colour flattened onto an opaque one (for painting)."""
    top = color(name)
    return blend(QColor(top.red(), top.green(), top.blue()), color(on), top.alphaF())


# ----------------------------------------------------------------- typography

# iOS text styles: (size in px, weight)
TYPE = {
    "largeTitle": (34, 700),
    "title1": (28, 700),
    "title2": (22, 700),
    "title3": (20, 600),
    "headline": (17, 600),
    "body": (17, 400),
    "callout": (16, 400),
    "subhead": (15, 400),
    "footnote": (13, 400),
    "caption": (12, 400),
    "caption2": (11, 400),
    # Not an iOS text style: big light digits for the running timer (like the Clock app).
    "display": (56, 300),
    # Menu-bar island (Monocle-like): 13 pt labels at 500, titles at 650
    "monoLabel": (13, 500),
    "monoTitle": (13, 650),
    "monoCaption": (11, 400),
    "monoClock": (44, 300),
}

_WEIGHTS = {
    300: QFont.Weight.Light,
    400: QFont.Weight.Normal,
    500: QFont.Weight.Medium,
    600: QFont.Weight.DemiBold,
    700: QFont.Weight.Bold,
}


def font(style: str = "body", weight: int | None = None, tabular: bool = False) -> QFont:
    """System font in one of the iOS text styles (for custom painting)."""
    size, default_weight = TYPE[style]
    result = QFont(QApplication.font())
    result.setPixelSize(size)
    result.setWeight(_WEIGHTS[weight or default_weight])
    if tabular:
        result.setFeature(QFont.Tag("tnum"), 1)
    return result


# -------------------------------------------------------------- spacing, radii

SPACE = 8  # base grid unit (4/8 pt grid)
MARGIN = 16  # screen margins and row insets
ROW_HEIGHT = 44  # minimum touch target / list row height
SECTION_GAP = 28  # vertical gap between grouped sections
RADIUS_CARD = 12
RADIUS_CONTROL = 8
RADIUS_BUTTON = 12
ISLAND_WIDTH = 320
ISLAND_RADIUS = 38  # = tile radius + panel padding, so corners are concentric
MODULE_RADIUS = 26  # cards; single-line tiles become capsules
ISLAND_GAP = 10
ISLAND_PADDING = 12
WINDOW_WIDTH = 390

ANIMATION_MS = 280  # springs and fades

# ------------------------------------------------------------------ heatmap

# Index 0 = no data, 1-4 = worse -> better, 5 = bonus day (score above 100)
LEVEL_LIMITS = [25, 50, 75]  # score < 25 -> level 1, < 50 -> 2, < 75 -> 3, <= 100 -> 4
_LEVEL_STRENGTH = [0.0, 0.22, 0.4, 0.62, 0.82]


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


def level_colors() -> list[QColor]:
    """Heatmap colours: an empty cell, then the system green at growing strength."""
    surface = color("surface")
    green = color("green")
    empty = flatten("fill_strong")
    ramp = [empty] + [blend(green, surface, s) for s in _LEVEL_STRENGTH[1:]]
    # Bonus day: deeper green in light mode, brighter in dark mode.
    ramp.append(blend(QColor("#0B6B2B"), green, 0.55) if not is_dark_mode() else QColor("#6BE38A"))
    return ramp


def heatmap_color(score: float | None) -> QColor:
    return level_colors()[score_level(score)]


# ------------------------------------------------------------------ helpers


def format_score(score: float | None) -> str:
    return "–" if score is None else f"{score:.0f}"


def short_date(day, year: bool = False, weekday: bool = False) -> str:
    """'5 Dec', '5 Dec 2026', 'Sat 5 Dec' (portable: no %-d, which Windows lacks)."""
    text = f"{day.day} {day.strftime('%b')}"
    if year:
        text += f" {day.year}"
    if weekday:
        text = f"{day.strftime('%a')} {text}"
    return text


def long_date(day) -> str:
    """'Saturday, 5 December'."""
    return f"{day.strftime('%A')}, {day.day} {day.strftime('%B')}"


def color_dot_pixmap(hex_color: str, size: int = 12) -> QPixmap:
    """Round colour swatch, drawn at the screen's resolution."""
    ratio = QGuiApplication.primaryScreen().devicePixelRatio() if QGuiApplication.primaryScreen() else 2.0
    pixmap = QPixmap(round(size * ratio), round(size * ratio))
    pixmap.setDevicePixelRatio(ratio)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(hex_color))
    painter.drawEllipse(0, 0, size, size)
    painter.end()
    return pixmap


def color_icon(hex_color: str, size: int = 12) -> QIcon:
    """Small round colour swatch, used next to category names."""
    return QIcon(color_dot_pixmap(hex_color, size))


def text_label(text: str = "", role: str = "body", tone: str | None = None, wrap: bool = False) -> QLabel:
    """QLabel in one of the type styles; tone 'secondary' / 'tertiary' / 'accent' / 'red'."""
    label = QLabel(text)
    label.setProperty("role", role)
    if tone:
        label.setProperty("tone", tone)
    label.setWordWrap(wrap)
    return label


def muted_label(text: str = "") -> QLabel:
    return text_label(text, "footnote", "secondary", wrap=True)


def section_title(text: str) -> QLabel:
    return text_label(text, "headline")
