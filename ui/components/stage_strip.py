"""One-line readout above the timeline: clock, who is on the CPU, the ready queue."""
from __future__ import annotations

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFontMetricsF, QPainter, QPen
from PySide6.QtWidgets import QWidget

from core.models import CpuStep
from styles import cpu_theme as T

TOKEN_W, TOKEN_H, TOKEN_GAP = 40, 28, 8


class StageStrip(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(76)
        self._step: CpuStep | None = None

    @property
    def step(self) -> CpuStep | None:
        return self._step

    def set_step(self, step: CpuStep | None) -> None:
        self._step = step
        self.update()

    def _caption(self, p: QPainter, x: float, text: str,
                 align=Qt.AlignLeft, w: float = 160) -> None:
        p.setPen(QColor(T.TEXT3))
        p.setFont(T.ui_font(12))
        p.drawText(QRectF(x, 12, w, 16), align | Qt.AlignVCenter, text)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(T.LINE), 1))
        p.setBrush(QColor(T.PANEL))
        p.drawRoundedRect(QRectF(0.5, 0.5, self.width() - 1, self.height() - 1), 12, 12)
        s = self._step
        self._caption(p, 16, "Time")
        self._caption(p, 112, "On CPU")
        self._caption(p, 256, "Ready queue")
        right = self.width() - 16
        self._caption(p, right - 120, "Done", Qt.AlignRight, 120)

        if s is None:
            p.setPen(QColor(T.TEXT3))
            p.setFont(T.mono_font(28))
            for x in (16, 112):
                p.drawText(QRectF(x, 32, 90, 32), Qt.AlignLeft | Qt.AlignVCenter, "-")
            return
        p.setPen(QColor(T.TEXT))
        p.setFont(T.mono_font(28))
        p.drawText(QRectF(16, 32, 90, 32), Qt.AlignLeft | Qt.AlignVCenter, f"{s.time}")

        cpu_text = s.running or "idle"
        p.setPen(QColor(T.AMBER if s.running else T.TEXT3))
        p.setFont(T.mono_font(20))
        p.drawText(QRectF(112, 32, 90, 32), Qt.AlignLeft | Qt.AlignVCenter, cpu_text)
        if s.context_switch:
            p.setPen(QColor(T.TEXT3))
            p.setFont(T.ui_font(12))
            adv = QFontMetricsF(T.mono_font(20)).horizontalAdvance(cpu_text)
            p.drawText(QRectF(112 + adv + 8, 38, 110, 20), Qt.AlignLeft | Qt.AlignVCenter,
                       "context switch")

        done = f"{len(s.completed)} of {len(s.remaining)}"
        p.setPen(QColor(T.TEXT))
        p.setFont(T.mono_font(20))
        p.drawText(QRectF(right - 120, 32, 120, 32), Qt.AlignRight | Qt.AlignVCenter, done)

        # ready queue tokens, first one is next to be dispatched
        x, limit = 256.0, right - 140
        queue = list(s.ready_queue)
        if not queue:
            p.setPen(QColor(T.TEXT3))
            p.setFont(T.ui_font(13))
            p.drawText(QRectF(x, 32, 120, 32), Qt.AlignLeft | Qt.AlignVCenter, "empty")
            return
        for i, pid in enumerate(queue):
            if x + TOKEN_W > limit:
                p.setPen(QColor(T.TEXT3))
                p.setFont(T.mono_font(12))
                p.drawText(QRectF(x, 34, 48, TOKEN_H), Qt.AlignLeft | Qt.AlignVCenter,
                           f"+{len(queue) - i}")
                break
            rect = QRectF(x, 34, TOKEN_W, TOKEN_H)
            p.setPen(QPen(QColor(T.TEXT2 if i == 0 else T.LINE), 1))
            p.setBrush(QColor(T.INSET))
            p.drawRoundedRect(rect, 6, 6)
            p.setPen(QColor(T.TEXT))
            p.setFont(T.mono_font(12))
            p.drawText(rect, Qt.AlignCenter, pid)
            x += TOKEN_W + TOKEN_GAP
