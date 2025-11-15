"""
Qt theme PySide6.
"""

from __future__ import annotations

import colorsys
from typing import Tuple

from PySide6.QtCore import QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication, QWidget

# ------------------------------- Palette ---------------------------------- #

PALETTE_DARK = {
    "app_bg": "#0b0d13",
    "sidebar_bg": "#11141d",
    "surface": "#171b24",
    "surface_highlight": "#1c2230",
    "surface_alt": "#232a3a",
    "shadow": "#05060a",
    "accent": "#4C7EF0",
    "accent_dark": "#3154b5",
    "accent_light": "#7FA1FF",
    "success": "#4fd1a1",
    "warning": "#F2C84B",
    "error": "#ff5b7a",
    "text_primary": "#f3f5ff",
    "text_secondary": "#a3acc6",
    "divider": "#282f40",
}

PALETTE_LIGHT = {
    "app_bg": "#f5f7ff",
    "sidebar_bg": "#ffffff",
    "surface": "#ffffff",
    "surface_highlight": "#eef1ff",
    "surface_alt": "#e0e6ff",
    "shadow": "#c7d2fe",
    "accent": "#2563eb",
    "accent_dark": "#1d4ed8",
    "accent_light": "#60a5fa",
    "success": "#16a34a",
    "warning": "#eab308",
    "error": "#dc2626",
    "text_primary": "#111827",
    "text_secondary": "#4b5563",
    "divider": "#d4d4d8",
}

# Active palette is a mutable dict so existing imports see updates
PALETTE = dict(PALETTE_DARK)
CURRENT_THEME_MODE = "dark"

# Keeps your older code happy if it ever references this
TYPOGRAPHY = {
    "title": ("Segoe UI", 19, "bold"),
    "section": ("Segoe UI", 15, "semibold"),
    "body": ("Segoe UI", 11),
    "button": ("Segoe UI", 11, "semibold"),
    "caption": ("Segoe UI", 9),
}

# ------------------------------ Colour utils ----------------------------- #


def hex_to_rgb(hex_code: str) -> Tuple[int, int, int]:
    hex_code = hex_code.lstrip("#")
    return tuple(int(hex_code[i : i + 2], 16) for i in range(0, 6, 2))


def rgb_to_hex(rgb: Tuple[int, int, int]) -> str:
    return "#" + "".join(f"{component:02x}" for component in rgb)


def mix(color_a: str, color_b: str, weight: float) -> str:
    """Blend two hex colours by `weight` (0.0 => a, 1.0 => b)."""
    r1, g1, b1 = hex_to_rgb(color_a)
    r2, g2, b2 = hex_to_rgb(color_b)
    mixed = (
        int(r1 + (r2 - r1) * weight),
        int(g1 + (g2 - g1) * weight),
        int(b1 + (b2 - b1) * weight),
    )
    return rgb_to_hex(mixed)


def brighten(color: str, factor: float = 0.12) -> str:
    """Return a slightly brighter version of `color`."""
    r, g, b = hex_to_rgb(color)
    h, l, s = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
    l = min(1.0, l + factor)
    r_new, g_new, b_new = colorsys.hls_to_rgb(h, l, s)
    return rgb_to_hex((int(r_new * 255), int(g_new * 255), int(b_new * 255)))


# ---------------------------- Theme helpers ------------------------------ #


def get_current_theme_mode() -> str:
    return CURRENT_THEME_MODE


def set_theme_mode(mode: str) -> None:
    """Set the global theme mode to 'dark' or 'light' and re-apply styles."""
    global CURRENT_THEME_MODE
    mode = (mode or "dark").lower()
    if mode not in ("dark", "light"):
        mode = "dark"
    CURRENT_THEME_MODE = mode

    base = PALETTE_DARK if mode == "dark" else PALETTE_LIGHT
    PALETTE.clear()
    PALETTE.update(base)

    # re-apply global stylesheet
    apply_theme()


def toggle_theme_mode() -> str:
    """Toggle between dark and light themes. Returns the new mode."""
    new_mode = "light" if CURRENT_THEME_MODE == "dark" else "dark"
    set_theme_mode(new_mode)
    return CURRENT_THEME_MODE


# ---------------------------- Style / animation -------------------------- #


def build_stylesheet() -> str:
    """Return a QSS stylesheet string using the active PALETTE."""
    p = PALETTE  # shorthand

    return f"""
/* Global */
QWidget {{
    background-color: {p["app_bg"]};
    color: {p["text_primary"]};
    font-family: "Segoe UI", "Noto Sans", "Ubuntu", "Sans-Serif";
    font-size: 11px;
}}

QMainWindow {{
    background-color: {p["app_bg"]};
}}

QToolTip {{
    background-color: {p["surface_highlight"]};
    color: {p["text_primary"]};
    border: 1px solid {p["divider"]};
    border-radius: 4px;
    padding: 4px 6px;
}}

QFrame#HeaderBar {{
    background: transparent;
}}

QFrame#Sidebar {{
    background-color: {p["sidebar_bg"]};
    border: none;
}}

QFrame#ContentShell {{
    background-color: {p["app_bg"]};
    border: none;
}}

QFrame#ContentCard {{
    background-color: {p["surface"]};
    border-radius: 16px;
}}

QFrame#ToolBody {{
    background-color: {p["surface_highlight"]};
    border-radius: 12px;
}}

QFrame#InfoCard {{
    background-color: {p["surface_alt"]};
    border-radius: 10px;
}}

QLabel#AppTitle {{
    font-size: 19px;
    font-weight: 700;
}}

QLabel#AppSubtitle {{
    font-size: 11px;
    color: {p["text_secondary"]};
}}

QLabel#HeaderStatus {{
    font-size: 11px;
    font-weight: 600;
    color: {p["accent_light"]};
}}

QLabel#ToolTitle {{
    font-size: 13px;
    font-weight: 600;
}}

QLabel#ToolDescription {{
    font-size: 10px;
    color: {p["text_secondary"]};
}}

QLabel#ToolMeta {{
    font-size: 9px;
    color: {p["text_secondary"]};
}}

QLabel#SidebarMiniLabel {{
    font-size: 10px;
    color: {p["text_secondary"]};
}}

QLabel#SidebarSearchStatus {{
    font-size: 9px;
    color: {p["text_secondary"]};
}}

QLabel#PlaceholderEmoji {{
    font-size: 32px;
}}

QScrollArea {{
    border: none;
    background-color: transparent;
}}

QStatusBar {{
    background-color: {p["app_bg"]};
    color: {p["text_secondary"]};
    border-top: 1px solid {p["divider"]};
}}

QStatusBar QLabel {{
    background-color: transparent;
    color: {p["text_secondary"]};
    font-size: 9px;
}}

QLabel#StatusLed {{
    font-size: 11px;
    font-weight: 900;
}}

/* Sidebar search */
QLineEdit#SidebarSearch {{
    background-color: {p["surface_highlight"]};
    border-radius: 14px;
    padding: 4px 10px;
    border: 1px solid {p["divider"]};
    color: {p["text_primary"]};
}}

QLineEdit#SidebarSearch:focus {{
    border-color: {p["accent_light"]};
}}

/* Header action buttons */
QPushButton#HeaderActionButton {{
    background-color: {p["surface_alt"]};
    color: {p["text_primary"]};
    border-radius: 16px;
    padding: 4px 10px;
    font-size: 10px;
    border: 1px solid transparent;
}}
QPushButton#HeaderActionButton:hover {{
    background-color: {brighten(p["surface_alt"], 0.08)};
}}
QPushButton#HeaderActionButton:pressed {{
    background-color: {p["accent"]};
    border-color: {brighten(p["accent"], 0.25)};
    color: #ffffff;
}}

/* Sidebar buttons */
QPushButton#SidebarButton {{
    background-color: {p["surface_alt"]};
    color: {p["text_primary"]};
    border-radius: 8px;
    padding: 6px 12px;
    text-align: left;
    border: 1px solid transparent;
}}

QPushButton#SidebarButton:hover {{
    background-color: {brighten(p["surface_alt"], 0.08)};
}}

QPushButton#SidebarButton:checked {{
    background-color: {p["accent"]};
    color: #ffffff;
    border: 1px solid {brighten(p["accent"], 0.25)};
}}

QPushButton#SidebarButton:pressed {{
    background-color: {p["accent_dark"]};
}}

/* History button */
QPushButton#HistoryButton {{
    background-color: {p["accent"]};
    color: #ffffff;
    border-radius: 16px;
    padding: 5px 12px;
    font-size: 10px;
    font-weight: 600;
    border: none;
}}

QPushButton#HistoryButton:hover {{
    background-color: {p["accent_dark"]};
}}

/* Generic push buttons inside tools */
QPushButton {{
    background-color: {p["accent"]};
    color: #ffffff;
    border-radius: 6px;
    padding: 5px 10px;
    border: none;
}}

QPushButton:hover {{
    background-color: {p["accent_dark"]};
}}

QPushButton:disabled {{
    background-color: {p["surface_alt"]};
    color: {p["text_secondary"]};
}}

/* Line edits & combos */
QLineEdit {{
    background-color: {p["surface_highlight"]};
    border: 1px solid {p["divider"]};
    border-radius: 4px;
    padding: 4px 6px;
    selection-background-color: {p["accent"]};
    selection-color: #ffffff;
}}

QLineEdit:focus {{
    border-color: {p["accent_light"]};
}}

QComboBox {{
    background-color: {p["surface_highlight"]};
    border: 1px solid {p["divider"]};
    border-radius: 4px;
    padding: 2px 6px;
}}

QComboBox::drop-down {{
    border: none;
}}

/* Tables */
QHeaderView::section {{
    background-color: {p["surface_alt"]};
    color: {p["text_secondary"]};
    border: none;
    padding: 4px 6px;
    font-size: 10px;
}}

QTableView {{
    background-color: {p["surface_highlight"]};
    gridline-color: {p["divider"]};
    border-radius: 6px;
    border: 1px solid {p["divider"]};
    selection-background-color: {p["accent_dark"]};
    selection-color: #ffffff;
}}

/* List widgets (history dialog) */
QListWidget {{
    background-color: {p["surface_highlight"]};
    border-radius: 8px;
    border: 1px solid {p["divider"]};
    padding: 6px;
}}
QListWidget::item:selected {{
    background-color: {p["accent_dark"]};
}}

QDialog {{
    background-color: {p["surface"]};
}}
"""


def apply_theme(target: QWidget | QApplication | None = None) -> None:
    """
    Apply the ODAT theme to the current QApplication.

    `target` is kept for backwards compatibility with the old Tk signature;
    it is ignored except that, if it's a QWidget, its background will be set.
    """
    app = QApplication.instance()
    if app is None:
        return

    app.setStyle("Fusion")
    app.setStyleSheet(build_stylesheet())

    if isinstance(target, QWidget):
        pal = target.palette()
        pal.setColor(target.backgroundRole(), QColor(PALETTE["app_bg"]))
        target.setPalette(pal)


def pulse(
    widget, *, color_from: str, color_to: str, duration_ms: int = 260, steps: int = 6
) -> None:
    """
    Tiny "pulse" animation on a label's text colour.
    Safe no-op if widget is None.
    """
    if widget is None:
        return

    def _step(step: int = 0) -> None:
        t = step / max(steps, 1)
        colour = mix(color_from, color_to, t)
        widget.setStyleSheet(f"color: {colour};")

        if step < steps:
            QTimer.singleShot(duration_ms // steps, lambda: _step(step + 1))
        else:
            widget.setStyleSheet(f"color: {color_from};")

    _step(0)
