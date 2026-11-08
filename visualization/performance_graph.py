"""Real-time performance graph widget matching Windows 11 Task Manager.
Renders rolling 60-second CPU / Memory utilization graphs with dark grid,
stepped lines, and semi-transparent area gradients.
"""
from __future__ import annotations

from typing import Sequence
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget
from styles import colors
from styles import cpu_theme as T


class PerformanceGraph(QWidget):
    def __init__(self, mode: str = "cpu", is_mini: bool = False, parent=None):
        """
        mode: "cpu" or "memory"
        is_mini: True for compact sidebar sparklines, False for the full performance view.
        """
        super().__init__(parent)
        self.mode = mode
        self.is_mini = is_mini
        self._data: list[float] = [0.0] * 60
        self._max_value = 100.0
        self._custom_top_label: str | None = None

        if is_mini:
            self.setFixedSize(86, 52)
        else:
            self.setMinimumHeight(280)

    def set_data(self, data: Sequence[float], max_val: float = 100.0, top_label: str | None = None) -> None:
        self._data = list(data)[-60:]
        if len(self._data) < 60:
            self._data = [0.0] * (60 - len(self._data)) + self._data
        self._max_value = max(1.0, max_val)
        self._custom_top_label = top_label
        self.update()

    def set_mode(self, mode: str) -> None:
        self.mode = mode
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        w, h = self.width(), self.height()

        # Theme colors
        if self.mode == "cpu":
            line_color = QColor(T.AMBER)        # Signal Amber
            grad_top = QColor(242, 163, 58, 65)
            grad_bot = QColor(242, 163, 58, 6)
        else:
            line_color = QColor("#60A5FA")      # Sky Blue
            grad_top = QColor(96, 165, 250, 65)
            grad_bot = QColor(96, 165, 250, 6)

        bg_color = QColor(T.PANEL) if not self.is_mini else QColor(T.INSET)
        border_color = QColor(T.LINE)

        # In full mode, reserve margins for axis text
        if self.is_mini:
            gx, gy, gw, gh = 0, 0, w, h
        else:
            gx, gy, gw, gh = 6, 22, w - 12, h - 44

        # 1. Fill background & Draw border
        p.fillRect(QRectF(gx, gy, gw, gh), bg_color)
        p.setPen(QPen(border_color, 1.0))
        p.drawRect(QRectF(gx, gy, gw, gh))

        # 2. Draw Grid Lines
        grid_pen = QPen(QColor(T.LINE), 1.0, Qt.SolidLine)
        p.setPen(grid_pen)

        v_steps = 4 if self.is_mini else 10
        for i in range(1, v_steps):
            x = gx + (gw / v_steps) * i
            p.drawLine(QPointF(x, gy), QPointF(x, gy + gh))

        h_steps = 2 if self.is_mini else 4
        for j in range(1, h_steps):
            y = gy + (gh / h_steps) * j
            p.drawLine(QPointF(gx, y), QPointF(gx + gw, y))

        # 3. Build Data Points & Paths
        n = len(self._data)
        if n >= 2:
            step_x = gw / (n - 1)
            points: list[QPointF] = []
            for i, val in enumerate(self._data):
                clamped = max(0.0, min(self._max_value, val))
                ratio = clamped / self._max_value
                px = gx + i * step_x
                py = gy + gh - (ratio * gh)
                points.append(QPointF(px, py))

            # Area gradient under curve
            area_path = QPainterPath()
            area_path.moveTo(points[0].x(), gy + gh)
            for pt in points:
                area_path.lineTo(pt)
            area_path.lineTo(points[-1].x(), gy + gh)
            area_path.closeSubpath()

            grad = QLinearGradient(0, gy, 0, gy + gh)
            grad.setColorAt(0.0, grad_top)
            grad.setColorAt(1.0, grad_bot)
            p.fillPath(area_path, grad)

            # Trend line
            line_path = QPainterPath()
            line_path.moveTo(points[0])
            for pt in points[1:]:
                line_path.lineTo(pt)

            p.setPen(QPen(line_color, 1.4 if self.is_mini else 1.8))
            p.drawPath(line_path)

        # 4. Draw Header & Footer Labels (Full Mode Only)
        if not self.is_mini:
            p.setFont(T.ui_font(11))
            p.setPen(QColor(T.TEXT3))

            # Top labels
            top_title = "% Utilization" if self.mode == "cpu" else "Memory usage"
            p.drawText(QRectF(gx, 4, 180, 16), Qt.AlignLeft | Qt.AlignVCenter, top_title)

            p.setFont(T.mono_font(11))
            max_label = self._custom_top_label or ("100%" if self.mode == "cpu" else f"{self._max_value:.1f} GB")
            p.drawText(QRectF(gx + gw - 120, 4, 120, 16), Qt.AlignRight | Qt.AlignVCenter, max_label)

            # Bottom timeline markers
            p.drawText(QRectF(gx, gy + gh + 4, 120, 16), Qt.AlignLeft | Qt.AlignVCenter, "60 seconds")
            p.drawText(QRectF(gx + gw - 40, gy + gh + 4, 40, 16), Qt.AlignRight | Qt.AlignVCenter, "0")

