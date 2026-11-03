from PySide6.QtCore import QEasingCurve, QRectF, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

from core.models import CpuResult
from styles import colors


class GanttChart(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(126)
        self._result: CpuResult | None = None
        self._upto = 0.0
        self._running: str | None = None
        self._colors: dict[str, str] = {}
        self._step_index = -1
        self._animations_enabled = True
        self._animation = QVariantAnimation(self)
        self._animation.setDuration(180)
        self._animation.setEasingCurve(QEasingCurve.OutCubic)
        self._animation.valueChanged.connect(self._set_animated_end)

    def _set_animated_end(self, value) -> None:
        self._upto = float(value)
        self.update()

    def set_result(self, result: CpuResult | None) -> None:
        self._result = result
        pids = sorted({s.pid for s in result.segments if s.pid}) if result else []
        self._colors = {p: colors.color_for(i) for i, p in enumerate(pids)}
        self._step_index = -1
        self.set_step(0, animate=False)

    def set_animations_enabled(self, enabled: bool) -> None:
        self._animations_enabled = enabled
        if not enabled:
            self._animation.stop()
            if self._step_index >= 0:
                self.set_step(self._step_index, animate=False)

    def set_step(self, index: int, animate: bool = True) -> None:
        if self._result and self._result.steps:
            if not 0 <= index < len(self._result.steps):
                return
            step = self._result.steps[index]
            target = float(step.time)
            for seg in self._result.segments:
                if seg.start <= step.time < seg.end:
                    target = float(seg.end)
                    break
            previous_index = self._step_index
            self._step_index = index
            self._running = step.running
            self._animation.stop()
            if (animate and self._animations_enabled and index == previous_index + 1
                    and target > self._upto):
                self._animation.setStartValue(self._upto)
                self._animation.setEndValue(target)
                self._animation.start()
            else:
                self._upto = target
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
        total = max(1, segs[-1].end - segs[0].start)
        left, right, top, h = 28, 28, 20, 46
        scale = max(0.01, (self.width() - left - right) / total)
        origin = segs[0].start
        p.setFont(QFont("Segoe UI", 9))
        visible = []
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
            if w >= 34:
                p.setPen(QColor(colors.TEXT))
                p.drawText(rect, Qt.AlignCenter, s.pid or "idle")
            visible.append((x, s.start))

        p.setPen(QPen(QColor(colors.TEXT2), 1))
        p.drawLine(left, top + h + 4, self.width() - right, top + h + 4)
        p.setFont(QFont("Segoe UI", 8))
        last_label_x = float("-inf")
        for x, time in visible:
            if x - last_label_x < 34 and time != self._upto:
                continue
            p.drawLine(int(x), top + h + 3, int(x), top + h + 8)
            p.drawText(QRectF(x - 19, top + h + 8, 38, 16), Qt.AlignHCenter | Qt.AlignTop,
                       str(int(time)))
            last_label_x = x
        end_x = left + (self._upto - origin) * scale
        if end_x - last_label_x >= 34:
            p.drawLine(int(end_x), top + h + 3, int(end_x), top + h + 8)
            p.drawText(QRectF(end_x - 19, top + h + 8, 38, 16), Qt.AlignHCenter | Qt.AlignTop,
                       str(int(self._upto)))