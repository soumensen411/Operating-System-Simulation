"""Graphite + amber tokens for the CPU scheduling page.

World: a dispatcher's timetable board. Neutral graphite surfaces, one amber
accent (a signal lamp) that only ever means "this is on the CPU now" or
"this is the action to take". Spacing is on a 4px scale.
"""
from PySide6.QtGui import QFont

BG = "#141414"        # page
PANEL = "#1B1B1B"     # raised surface
INSET = "#242423"     # hover, selected row, tokens
LINE = "#2E2E2C"      # hairlines
TEXT = "#ECEBE8"      # primary
TEXT2 = "#A3A29D"     # secondary
TEXT3 = "#86857F"     # muted (meta, captions)
BLOCK = "#55544F"     # CPU time that already ran
AMBER = "#F2A33A"
AMBER_HOVER = "#F5B25A"
AMBER_PRESSED = "#DE9230"
ON_AMBER = "#1A1204"  # dark text on amber, 9:1 contrast

UI_FAMILIES = ["Segoe UI Variable Text", "Segoe UI", "Inter", "Helvetica Neue", "sans-serif"]
MONO_FAMILIES = ["Cascadia Mono", "Consolas", "DejaVu Sans Mono", "monospace"]


def ui_font(px: int, medium: bool = False) -> QFont:
    f = QFont()
    f.setFamilies(UI_FAMILIES)
    f.setPixelSize(px)
    f.setWeight(QFont.Weight.Medium if medium else QFont.Weight.Normal)
    return f


def mono_font(px: int, medium: bool = True) -> QFont:
    f = QFont()
    f.setFamilies(MONO_FAMILIES)
    f.setPixelSize(px)
    f.setWeight(QFont.Weight.Medium if medium else QFont.Weight.Normal)
    return f
