"""Tokens (re-exported) and fonts shared by every page."""
from PySide6.QtGui import QFont

from styles.colors import (  # noqa: F401
    AMBER,
    AMBER_HOVER,
    AMBER_PRESSED,
    BG,
    BLOCK,
    ERROR,
    GOLDEN,
    GOLDEN_DIM,
    GOLDEN_GLOW,
    GOLDEN_HOVER,
    GOLDEN_PRESSED,
    INSET,
    INSET_GLASS,
    LINE,
    LINE_GLASS,
    LINE_HOVER,
    LINE_SHINE,
    NEON,
    NEON_DIM,
    NEON_GLOW,
    NEON_HOVER,
    NEON_PRESSED,
    ON_AMBER,
    ON_GOLDEN,
    ON_NEON,
    PANEL,
    PANEL_GLASS,
    SUCCESS,
    TEXT,
    TEXT2,
    TEXT3,
)

UI_FAMILIES = ["Segoe UI Variable Text", "Segoe UI", "Inter", "Helvetica Neue", "sans-serif"]
MONO_FAMILIES = ["Cascadia Mono", "Consolas", "DejaVu Sans Mono", "monospace"]


def ui_font(px: int, medium: bool = False, bold: bool = False) -> QFont:
    f = QFont()
    f.setFamilies(UI_FAMILIES)
    f.setPixelSize(px)
    if bold:
        f.setWeight(QFont.Weight.Bold)
    elif medium:
        f.setWeight(QFont.Weight.Medium)
    else:
        f.setWeight(QFont.Weight.Normal)
    return f


def mono_font(px: int, medium: bool = True) -> QFont:
    f = QFont()
    f.setFamilies(MONO_FAMILIES)
    f.setPixelSize(px)
    f.setWeight(QFont.Weight.Medium if medium else QFont.Weight.Normal)
    return f
