from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget
from core.models import CpuResult
from styles import colors


class GanttChart(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(130)
        self._result: CpuResult | None = None
        self._upto = 0            # simulation time revealed so far
        self._current_time = 0    # start time of current step
        self._running: str | None = None
        self._colors: dict[str, str] = {}

    def set_result(self, result: CpuResult | None) -> None:
        self._result = result
        if result and result.segments:
            pids = sorted({s.pid for s in result.segments if s.pid})
            self._colors = {p: colors.color_for(i) for i, p in enumerate(pids)}
            self.set_step(0)
        else:
            self._colors = {}
            self._upto = 0
            self._current_time = 0
            self._running = None
            self.update()

    def set_step(self, index: int) -> None:
        if self._result and self._result.steps:
            step = self._result.steps[index]
            self._current_time = step.time
            self._running = step.running
            if index + 1 < len(self._result.steps):
                self._upto = self._result.steps[index + 1].time
            elif self._result.segments:
                self._upto = self._result.segments[-1].end
            else:
                self._upto = step.time
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor(colors.BG2))
        if not self._result or not self._result.segments:
            p.setPen(QColor(colors.TEXT2))
            p.setFont(QFont("Segoe UI", 10))
            p.drawText(self.rect(), Qt.AlignCenter, "Run a simulation to see the Gantt chart")
            return

        segs = self._result.segments
        origin = segs[0].start
        total = segs[-1].end - origin
        if total <= 0:
            return

        left, right, top, h = 24, 24, 28, 52
        available_width = max(10, self.width() - left - right)
        scale = available_width / total

        p.setFont(QFont("Segoe UI", 9))
        drawn_ticks = set()

        for s in segs:
            if s.start >= self._upto:
                break
            end = min(s.end, self._upto)
            if end <= s.start:
                continue

            x = left + (s.start - origin) * scale
            w = (end - s.start) * scale
            rect = QRectF(x, top, w, h)

            # Active if current step time falls within this segment
            is_active = (s.start <= self._current_time < s.end) and (s.pid == self._running)
            fill = colors.IDLE if s.pid is None else self._colors.get(s.pid, colors.ACCENT)

            p.setPen(QPen(QColor(colors.TEXT), 2.5) if is_active else QPen(QColor(colors.BG), 1))
            p.setBrush(QColor(fill))
            p.drawRoundedRect(rect, 6, 6)

            # Text label
            label = s.pid or "idle"
            p.setPen(QColor(colors.TEXT))
            if w >= 28:
                p.drawText(rect, Qt.AlignCenter, label)
            elif w >= 14:
                p.drawText(rect, Qt.AlignCenter, label[:2])

            # Draw time ticks below the bar without collision/double drawing
            if s.start not in drawn_ticks:
                p.setPen(QColor(colors.TEXT2))
                p.drawText(QRectF(x - 16, top + h + 6, 32, 16), Qt.AlignCenter, str(s.start))
                drawn_ticks.add(s.start)

            if end == s.end and end not in drawn_ticks:
                p.setPen(QColor(colors.TEXT2))
                p.drawText(QRectF(x + w - 16, top + h + 6, 32, 16), Qt.AlignCenter, str(end))
                drawn_ticks.add(end)
