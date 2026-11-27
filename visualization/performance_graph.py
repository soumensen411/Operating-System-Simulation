"""Real-time performance graph widget matching Windows 11 Task Manager.

Draws a rolling 60-second plot: grid, filled area and a line for the main series, and an
optional dashed second series (network send, disk write). It draws no text: the page owns the
axis captions, so nothing is labelled twice.
"""
from __future__ import annotations

from typing import Sequence

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from styles import colors

SAMPLES = 60


def _padded(data: Sequence[float]) -> list[float]:
    values = list(data)[-SAMPLES:]
    return [0.0] * (SAMPLES - len(values)) + values


class PerformanceGraph(QWidget):
    def __init__(self, mode: str = "cpu", is_mini: bool = False, parent=None,
                 min_height: int = 280):
        """
        mode: "cpu", "memory", "disk", "network" or "gpu" ("memory" uses the neutral text
              color, the others the accent).
        is_mini: True for compact sidebar sparklines, False for the full performance view.
        min_height: minimum height of the full graph (views with two graphs use less).
        """
        super().__init__(parent)
        self.mode = mode
        self.is_mini = is_mini
        self._data: list[float] = [0.0] * SAMPLES
        self._secondary: list[float] | None = None
        self._max_value = 100.0

        if is_mini:
            self.setFixedSize(86, 52)
        else:
            self.setMinimumHeight(min_height)

    def set_data(self, data: Sequence[float], max_val: float = 100.0,
                 top_label: str | None = None) -> None:
        """``top_label`` is accepted for backwards compatibility; the graph draws no text."""
        self._data = _padded(data)
        self._max_value = max(1e-9, max_val)
        self.update()

    def set_secondary(self, data: Sequence[float] | None) -> None:
        """Second series on the same scale, drawn dashed (None removes it)."""
        self._secondary = None if data is None else _padded(data)
        self.update()

    def set_mode(self, mode: str) -> None:
        self.mode = mode
        self.update()

    def _points(self, values: list[float], x0: float, y0: float, w: float, h: float):
        step = w / (len(values) - 1)
        return [QPointF(x0 + i * step,
                        y0 + h - max(0.0, min(1.0, v / self._max_value)) * h)
                for i, v in enumerate(values)]

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()

        line_color = QColor(colors.TEXT if self.mode == "memory" else colors.AMBER)
        fill_top, fill_bottom = QColor(line_color), QColor(line_color)
        fill_top.setAlpha(60)
        fill_bottom.setAlpha(6)

        bg = QColor(colors.PANEL) if not self.is_mini else QColor(colors.BG)
        rect = QRectF(0, 0, w - 1, h - 1) if not self.is_mini else QRectF(0, 0, w, h)
        p.fillRect(rect, bg)
        p.setPen(QPen(QColor(colors.LINE), 1.0))
        p.drawRect(rect)

        grid = QColor(colors.LINE)           # theme-aware: a fixed white grid vanished in light mode
        grid.setAlpha(150)
        p.setPen(QPen(grid, 1.0, Qt.SolidLine))
        v_steps, h_steps = (4, 2) if self.is_mini else (10, 4)
        for i in range(1, v_steps):
            x = rect.left() + rect.width() / v_steps * i
            p.drawLine(QPointF(x, rect.top()), QPointF(x, rect.bottom()))
        for j in range(1, h_steps):
            y = rect.top() + rect.height() / h_steps * j
            p.drawLine(QPointF(rect.left(), y), QPointF(rect.right(), y))

        pts = self._points(self._data, rect.left(), rect.top(), rect.width(), rect.height())
        area = QPainterPath()
        area.moveTo(pts[0].x(), rect.bottom())
        for pt in pts:
            area.lineTo(pt)
        area.lineTo(pts[-1].x(), rect.bottom())
        area.closeSubpath()
        grad = QLinearGradient(0, rect.top(), 0, rect.bottom())
        grad.setColorAt(0.0, fill_top)
        grad.setColorAt(1.0, fill_bottom)
        p.fillPath(area, grad)

        line = QPainterPath(pts[0])
        for pt in pts[1:]:
            line.lineTo(pt)
        p.setPen(QPen(line_color, 1.4 if self.is_mini else 1.8))
        p.drawPath(line)

        if self._secondary is not None:
            spts = self._points(self._secondary, rect.left(), rect.top(),
                                rect.width(), rect.height())
            dashed = QPainterPath(spts[0])
            for pt in spts[1:]:
                dashed.lineTo(pt)
            pen = QPen(QColor(colors.TEXT2), 1.2 if self.is_mini else 1.5, Qt.DashLine)
            p.setPen(pen)
            p.drawPath(dashed)