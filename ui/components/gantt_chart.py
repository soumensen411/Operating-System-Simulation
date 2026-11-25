"""Animated Gantt Chart with smooth transitions, glow effects, and a pulsing CPU core indicator."""
from __future__ import annotations

from PySide6.QtCore import Property, QPropertyAnimation, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QWidget

from core.models import CpuResult
from styles import colors


class GanttChart(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(160)
        self._result: CpuResult | None = None
        self._upto = 0
        self._current_time = 0
        self._running: str | None = None
        self._colors: dict[str, str] = {}
        self._target_upto = 0

        # Smooth reveal animation
        self._reveal = 0.0
        self._reveal_anim = QPropertyAnimation(self, b"reveal_progress")
        self._reveal_anim.setDuration(400)

        # CPU pulse glow
        self._pulse = 0.0
        self._pulse_timer = QTimer(self)
        self._pulse_timer.timeout.connect(self._tick_pulse)
        self._pulse_timer.start(30)
        self._pulse_dir = 1

    def _get_reveal(self) -> float:
        return self._reveal

    def _set_reveal(self, v: float):
        self._reveal = v
        self.update()

    reveal_progress = Property(float, _get_reveal, _set_reveal)

    def _tick_pulse(self):
        self._pulse += 0.04 * self._pulse_dir
        if self._pulse >= 1.0:
            self._pulse = 1.0
            self._pulse_dir = -1
        elif self._pulse <= 0.0:
            self._pulse = 0.0
            self._pulse_dir = 1
        if self._running:
            self.update()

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
            self._reveal = 0.0
            self.update()

    def set_step(self, index: int) -> None:
        if self._result and self._result.steps:
            step = self._result.steps[index]
            self._current_time = step.time
            self._running = step.running
            if index + 1 < len(self._result.steps):
                self._target_upto = self._result.steps[index + 1].time
            elif self._result.segments:
                self._target_upto = self._result.segments[-1].end
            else:
                self._target_upto = step.time

            # Animate reveal
            self._reveal_anim.stop()
            self._reveal_anim.setStartValue(self._reveal)
            self._reveal_anim.setEndValue(float(self._target_upto))
            self._reveal_anim.start()
            self._upto = self._target_upto  # Final target for logic

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, ht = self.width(), self.height()

        # Background with subtle gradient
        bg_grad = QLinearGradient(0, 0, w, ht)
        bg_grad.setColorAt(0, QColor(colors.BG2))
        bg_grad.setColorAt(1, QColor(colors.BG))
        p.fillRect(self.rect(), bg_grad)

        if not self._result or not self._result.segments:
            p.setPen(QColor(colors.TEXT_MUTED))
            p.setFont(QFont("Segoe UI", 11))
            p.drawText(self.rect(), Qt.AlignCenter, "▶  Run a simulation to see the Gantt chart")
            return

        segs = self._result.segments
        origin = segs[0].start
        total = segs[-1].end - origin
        if total <= 0:
            return

        left, right, top, bar_h = 30, 30, 36, 56
        available_width = max(10, w - left - right)
        scale = available_width / total
        revealed = self._reveal

        # Title
        p.setPen(QColor(colors.TEXT2))
        p.setFont(QFont("Segoe UI", 9, QFont.DemiBold))
        p.drawText(QRectF(left, 6, available_width, 22), Qt.AlignLeft | Qt.AlignVCenter, "EXECUTION TIMELINE")

        # CPU core pulse indicator
        if self._running:
            pulse_x = w - right - 14
            pulse_y = 16
            glow_r = 6 + self._pulse * 3
            glow = QRadialGradient(pulse_x, pulse_y, glow_r * 2)
            c = QColor(colors.ACCENT)
            c.setAlpha(int(80 + 100 * self._pulse))
            glow.setColorAt(0, c)
            glow.setColorAt(1, QColor(0, 0, 0, 0))
            p.setBrush(glow)
            p.setPen(Qt.NoPen)
            p.drawEllipse(QRectF(pulse_x - glow_r * 2, pulse_y - glow_r * 2, glow_r * 4, glow_r * 4))
            p.setBrush(QColor(colors.ACCENT))
            p.drawEllipse(QRectF(pulse_x - 4, pulse_y - 4, 8, 8))

        p.setFont(QFont("Segoe UI", 9))
        drawn_ticks: set[int] = set()

        for s in segs:
            if s.start >= revealed:
                break
            end = min(s.end, revealed)
            if end <= s.start:
                continue

            x = left + (s.start - origin) * scale
            bw = (end - s.start) * scale
            rect = QRectF(x, top, bw, bar_h)

            is_active = (s.start <= self._current_time < s.end) and (s.pid == self._running)
            is_idle = s.pid is None

            if is_idle:
                # Idle — dark hatched
                p.setPen(QPen(QColor(colors.IDLE), 1))
                p.setBrush(QColor(colors.IDLE))
                p.drawRoundedRect(rect, 8, 8)
                if bw >= 28:
                    p.setPen(QColor(colors.TEXT_MUTED))
                    p.drawText(rect, Qt.AlignCenter, "idle")
            else:
                fill_hex = self._colors.get(s.pid, colors.ACCENT)
                fill = QColor(fill_hex)

                if is_active:
                    # Active segment — gradient + glow border
                    seg_grad = QLinearGradient(x, top, x + bw, top + bar_h)
                    seg_grad.setColorAt(0, fill.lighter(120))
                    seg_grad.setColorAt(1, fill)
                    p.setBrush(seg_grad)

                    glow_pen = QPen(QColor(fill_hex))
                    glow_pen.setWidth(2)
                    p.setPen(glow_pen)
                    p.drawRoundedRect(rect, 8, 8)

                    # Outer glow
                    glow_color = QColor(fill_hex)
                    glow_color.setAlpha(int(40 + 30 * self._pulse))
                    p.setPen(Qt.NoPen)
                    p.setBrush(glow_color)
                    p.drawRoundedRect(rect.adjusted(-2, -2, 2, 2), 10, 10)

                    # Redraw on top
                    p.setBrush(seg_grad)
                    p.setPen(QPen(QColor(255, 255, 255, 80), 1.5))
                    p.drawRoundedRect(rect, 8, 8)
                else:
                    # Inactive segment
                    p.setPen(QPen(QColor(colors.BG), 1))
                    p.setBrush(fill)
                    p.drawRoundedRect(rect, 8, 8)

                # Text label
                p.setPen(QColor(colors.TEXT))
                p.setFont(QFont("Segoe UI", 9, QFont.Bold if is_active else QFont.Normal))
                if bw >= 30:
                    p.drawText(rect, Qt.AlignCenter, s.pid)
                elif bw >= 16:
                    p.drawText(rect, Qt.AlignCenter, s.pid[:2])
                p.setFont(QFont("Segoe UI", 9))

            # Time ticks
            p.setPen(QColor(colors.TEXT_MUTED))
            tick_font = QFont("Segoe UI", 8)
            p.setFont(tick_font)

            if s.start not in drawn_ticks:
                tx = left + (s.start - origin) * scale
                p.drawText(QRectF(tx - 16, top + bar_h + 8, 32, 14), Qt.AlignCenter, str(s.start))
                # Tick line
                p.setPen(QPen(QColor(colors.TEXT_MUTED), 0.5))
                p.drawLine(int(tx), int(top + bar_h), int(tx), int(top + bar_h + 4))
                drawn_ticks.add(s.start)

            if end == s.end and end not in drawn_ticks:
                tx = left + (end - origin) * scale
                p.setPen(QColor(colors.TEXT_MUTED))
                p.drawText(QRectF(tx - 16, top + bar_h + 8, 32, 14), Qt.AlignCenter, str(end))
                p.setPen(QPen(QColor(colors.TEXT_MUTED), 0.5))
                p.drawLine(int(tx), int(top + bar_h), int(tx), int(top + bar_h + 4))
                drawn_ticks.add(end)

            p.setFont(QFont("Segoe UI", 9))

        # Current time marker — vertical dashed line
        if self._running is not None:
            marker_x = left + (self._current_time - origin) * scale
            pen = QPen(QColor(colors.ACCENT), 1.5, Qt.DashLine)
            p.setPen(pen)
            p.drawLine(int(marker_x), int(top - 4), int(marker_x), int(top + bar_h + 4))

            # Triangle marker on top
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(colors.ACCENT))
            from PySide6.QtCore import QPointF
            from PySide6.QtGui import QPolygonF
            tri = QPolygonF([
                QPointF(marker_x, top - 2),
                QPointF(marker_x - 5, top - 9),
                QPointF(marker_x + 5, top - 9),
            ])
            p.drawPolygon(tri)
