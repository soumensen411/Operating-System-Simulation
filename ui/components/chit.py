"""The unit chit: one small square standing for one unit of a resource.

The Banker's page uses it everywhere a unit is shown, so one glyph reads across the
Work pool, the graph and the legend:
  held   solid, muted      a process holds this unit
  free   outlined          nobody holds it
  ready  solid, off-white  free and part of the current Work
  claim  solid, amber      the unit the process under evaluation would take
"""
from __future__ import annotations

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen

from styles import cpu_theme as T

CHIT = 8
GAP = 4
STEP = CHIT + GAP


def paint_chit(p: QPainter, x: float, y: float, state: str, size: int = CHIT) -> None:
    rect = QRectF(x, y, size, size)
    if state == "held":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(T.BLOCK))
    elif state == "ready":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(T.TEXT))
    elif state == "claim":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(T.AMBER))
    else:                                           # "free"
        p.setPen(QPen(QColor(T.TEXT3), 1))
        p.setBrush(Qt.NoBrush)
        rect = rect.adjusted(0.5, 0.5, -0.5, -0.5)
    p.drawRoundedRect(rect, 2, 2)


def chit_grid(count: int, max_cols: int) -> tuple[int, int]:
    """(columns, rows) for `count` chits wrapped at `max_cols`."""
    if count <= 0:
        return 0, 0
    cols = max(1, min(count, max_cols))
    return cols, -(-count // cols)
