from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

from core.models import CpuResult
from styles import colors


class GanttChart(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(120)
        self._result: CpuResult | None = None
        self._upto = 0            # simulation time revealed so far
        self._running: str | None = None
        self._colors: dict[str, str] = {}

    def set_result(self, result: CpuResult | None) -> None:
        self._result = result
        pids = sorted({s.pid for s in result.segments if s.pid}) if result else []
        self._colors = {p: colors.color_for(i) for i, p in enumerate(pids)}
        self.set_step(0)

    def set_step(self, index: int) -> None:
        if self._result and self._result.steps:
            step = self._result.steps[index]
            self._upto, self._running = step.time, step.running
            # reveal the whole current segment so the running block is visible
            for seg in self._result.segments:
                if seg.start == step.time:
                    self._upto = seg.end
                    break
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor(colors.BG2))
        if not self._result:
            p.setPen(QColor(colors.TEXT2))
            p.drawText(self.rect(), Qt.AlignCenter, "Run a simulation to see the Gantt chart")
            return
        segs = self._result.segments
        total = segs[-1].end - segs[0].start
        left, right, top, h = 20, 20, 30, 50
        scale = (self.width() - left - right) / total
        origin = segs[0].start
        p.setFont(QFont("Segoe UI", 9))
        for s in segs:
            if s.start >= self._upto:
                break
            end = min(s.end, self._upto)
            x = left + (s.start - origin) * scale
            w = (end - s.start) * scale
            rect = QRectF(x, top, w, h)
            current = s.pid == self._running and s.end == self._upto
            fill = colors.IDLE if s.pid is None else self._colors[s.pid]
            p.setPen(QPen(QColor(colors.TEXT), 2) if current else Qt.NoPen)
            p.setBrush(QColor(fill))
            p.drawRoundedRect(rect, 6, 6)
            p.setPen(QColor(colors.TEXT))
            p.drawText(rect, Qt.AlignCenter, s.pid or "idle")
            p.drawText(QRectF(x - 15, top + h + 4, 30, 16), Qt.AlignCenter, str(s.start))
            if end == s.end:
                p.drawText(QRectF(x + w - 15, top + h + 4, 30, 16), Qt.AlignCenter, str(end))