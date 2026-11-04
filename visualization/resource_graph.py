"""Process/resource graph. Solid arrow R->P = held (Allocation); dashed P->R = claim (Need)."""
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QWidget

from styles import colors

R_NODE = 16


class ResourceGraph(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(240)
        self._alloc: list[list[int]] = []
        self._need: list[list[int]] = []
        self._hi = -1

    def set_state(self, alloc: list[list[int]], need: list[list[int]]) -> None:
        self._alloc, self._need = alloc, need
        self.update()

    def set_highlight(self, process: int) -> None:
        self._hi = process
        self.update()

    def _arrow(self, p: QPainter, a: QPointF, b: QPointF, color: str, dashed: bool, label: str) -> None:
        dx, dy = b.x() - a.x(), b.y() - a.y()
        d = math.hypot(dx, dy) or 1.0
        ux, uy = dx / d, dy / d
        off = QPointF(-uy * 5, ux * 5)                      # sideways shift keeps edges apart
        s = QPointF(a.x() + ux * R_NODE, a.y() + uy * R_NODE) + off
        e = QPointF(b.x() - ux * R_NODE, b.y() - uy * R_NODE) + off
        pen = QPen(QColor(color), 1.6)
        if dashed:
            pen.setStyle(Qt.DashLine)
        p.setPen(pen)
        p.drawLine(s, e)
        head = QPolygonF([e, QPointF(e.x() - ux * 9 - uy * 4, e.y() - uy * 9 + ux * 4),
                          QPointF(e.x() - ux * 9 + uy * 4, e.y() - uy * 9 - ux * 4)])
        p.setBrush(QColor(color))
        p.drawPolygon(head)
        lx, ly = s.x() + (e.x() - s.x()) * 0.28, s.y() + (e.y() - s.y()) * 0.28
        box = QRectF(lx - 8, ly - 8, 16, 16)
        p.fillRect(box, QColor(colors.BG2))
        p.setPen(QColor(color))
        p.drawText(box, Qt.AlignCenter, label)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor(colors.BG2))
        n, m = len(self._alloc), (len(self._alloc[0]) if self._alloc else 0)
        if not n or not m:
            return
        p.setFont(QFont("Segoe UI", 9))
        top, bottom = 16, 30
        step_p, step_r = (self.height() - top - bottom) / n, (self.height() - top - bottom) / m
        xp, xr = self.width() * 0.22, self.width() * 0.78
        pp = [QPointF(xp, top + (i + 0.5) * step_p) for i in range(n)]
        rp = [QPointF(xr, top + (j + 0.5) * step_r) for j in range(m)]

        for i in range(n):
            for j in range(m):
                if self._alloc[i][j] > 0:
                    self._arrow(p, rp[j], pp[i], colors.SUCCESS, False, str(self._alloc[i][j]))
                if self._need[i][j] > 0:
                    self._arrow(p, pp[i], rp[j], colors.ACCENT2, True, str(self._need[i][j]))

        for i, c in enumerate(pp):                      # processes: circles
            p.setPen(QPen(QColor(colors.WARNING if i == self._hi else colors.TEXT), 3 if i == self._hi else 1))
            p.setBrush(QColor(colors.ACCENT))
            p.drawEllipse(c, R_NODE, R_NODE)
            p.setPen(QColor(colors.TEXT))
            p.drawText(QRectF(c.x() - R_NODE, c.y() - R_NODE, 2 * R_NODE, 2 * R_NODE), Qt.AlignCenter, f"P{i}")
        for j, c in enumerate(rp):                      # resources: squares
            p.setPen(QPen(QColor(colors.TEXT), 1))
            p.setBrush(QColor(colors.CARD))
            r = QRectF(c.x() - R_NODE, c.y() - R_NODE, 2 * R_NODE, 2 * R_NODE)
            p.drawRect(r)
            p.drawText(r, Qt.AlignCenter, chr(65 + j))
        p.setPen(QColor(colors.TEXT2))
        p.drawText(QRectF(8, self.height() - 22, self.width() - 16, 18), Qt.AlignLeft,
                   "Solid green R→P: allocated units    Dashed purple P→R: remaining Need (claim)")