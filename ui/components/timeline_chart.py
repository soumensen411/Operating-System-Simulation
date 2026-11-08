"""Swimlane schedule: a CPU lane on top, one lane per process below.

Solid block = running, dashed line = waiting, ring = arrival. The amber cursor
is "now"; the amber block is what the CPU does from now until the next
decision. Everything right of the reveal edge has not happened yet.
"""
from __future__ import annotations

import math

from PySide6.QtCore import QEasingCurve, QPointF, QRectF, Qt, QVariantAnimation
from PySide6.QtGui import QBrush, QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget

from core.models import CpuResult
from styles import cpu_theme as T


def _waits(arrival: int, completion: int, runs: list[tuple[int, int]]) -> list[tuple[int, int]]:
    out, t = [], arrival
    for s, e in sorted(runs):
        if s > t:
            out.append((t, s))
        t = max(t, e)
    return out


class TimelineChart(QWidget):
    RULER_H, LANE_H, LANE_GAP, GUTTER, PAD_R, PAD_B = 44, 28, 4, 56, 8, 4
    EMPTY_H = 176

    def __init__(self, parent=None):
        super().__init__(parent)
        self._result: CpuResult | None = None
        self._pids: list[str] = []
        self._runs: dict[str, list[tuple[int, int]]] = {}
        self._wait: dict[str, list[tuple[int, int]]] = {}
        self._arrival: dict[str, int] = {}
        self._done: dict[str, int] = {}
        self._origin, self._end = 0, 1
        self._cursor = self._reveal = 0.0
        self._running: str | None = None
        self._from = self._to = (0.0, 0.0)
        self._anim = QVariantAnimation(self)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setDuration(180)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._tween)
        self.setFixedHeight(self.EMPTY_H)

    # ---- data ----
    def set_result(self, result: CpuResult | None) -> None:
        self._anim.stop()
        self._result = result
        if not result or not result.segments:
            self._result = None
            self.setFixedHeight(self.EMPTY_H)
            self.update()
            return
        self._pids = [s.pid for s in result.stats]
        self._arrival = {s.pid: s.completion - s.turnaround for s in result.stats}
        self._done = {s.pid: s.completion for s in result.stats}
        self._runs = {p: [] for p in self._pids}
        for seg in result.segments:
            if seg.pid:
                self._runs[seg.pid].append((seg.start, seg.end))
        self._wait = {p: _waits(self._arrival[p], self._done[p], self._runs[p]) for p in self._pids}
        self._origin = min(0, result.segments[0].start, *self._arrival.values())
        self._end = max(result.segments[-1].end, self._origin + 1)
        lanes = len(self._pids) + 1
        self.setFixedHeight(self.RULER_H + lanes * (self.LANE_H + self.LANE_GAP) + self.PAD_B)
        self.set_step(0, animate=False)

    def set_step(self, index: int, animate: bool = True) -> None:
        if not self._result or not self._result.steps:
            return
        steps = self._result.steps
        step = steps[index]
        target = (float(step.time),
                  float(steps[index + 1].time if index + 1 < len(steps) else self._end))
        self._running = step.running
        self._from, self._to = (self._cursor, self._reveal), target
        if animate:
            self._anim.stop()
            self._anim.start()
        else:
            self._cursor, self._reveal = target
            self.update()

    def _tween(self, v) -> None:
        self._cursor = self._from[0] + (self._to[0] - self._from[0]) * v
        self._reveal = self._from[1] + (self._to[1] - self._from[1]) * v
        self.update()

    # ---- geometry ----
    def _scale(self) -> float:
        return max(1.0, self.width() - self.GUTTER - self.PAD_R) / (self._end - self._origin)

    def _x(self, t: float) -> float:
        return self.GUTTER + (t - self._origin) * self._scale()

    def _y(self, row: int) -> float:
        return self.RULER_H + row * (self.LANE_H + self.LANE_GAP)

    # ---- painting ----
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not self._result:
            p.setPen(QColor(T.TEXT3))
            p.setFont(T.ui_font(13))
            p.drawText(self.rect(), Qt.AlignCenter, "Run a simulation to view the timeline")
            return
        self._draw_grid(p)
        self._draw_lanes(p)
        self._draw_now(p)

    def _draw_grid(self, p: QPainter) -> None:
        span = self._end - self._origin
        tick = 1 if span <= 20 else (2 if span <= 40 else 5 * max(1, math.ceil(span / 100)))
        w, bottom = self.width(), self.height() - self.PAD_B
        p.setFont(T.mono_font(11))
        t = self._origin
        while t <= self._end:
            x = self._x(t)
            is_cursor = abs(t - self._cursor) < 0.25
            is_zero = t == 0
            alpha = 180 if is_zero else 70
            p.setPen(QPen(QColor(T.AMBER if is_cursor else T.LINE), 1))
            p.drawLine(QPointF(x, self.RULER_H - 6), QPointF(x, bottom))
            p.setPen(QColor(T.AMBER if is_cursor else (T.TEXT2 if is_zero else T.TEXT3)))
            p.drawText(QRectF(x - 16, 12, 32, 16), Qt.AlignCenter, f"{t}")
            t += tick

    def _draw_lanes(self, p: QPainter) -> None:
        p.setPen(QColor(T.TEXT3))
        p.setFont(T.mono_font(11))
        p.drawText(QRectF(0, self._y(0), self.GUTTER - 8, self.LANE_H),
                   Qt.AlignRight | Qt.AlignVCenter, "CPU")
        for i, pid in enumerate(self._pids):
            is_active = pid == self._running
            p.setPen(QColor(T.AMBER if is_active else T.TEXT2))
            p.setFont(T.mono_font(12, medium=is_active))
            p.drawText(QRectF(0, self._y(i + 1), self.GUTTER - 8, self.LANE_H),
                       Qt.AlignRight | Qt.AlignVCenter, pid)

        # process lanes: arrival ring, waiting dashed lines, past runs
        for i, pid in enumerate(self._pids):
            y = self._y(i + 1)
            arr = self._arrival[pid]
            if arr <= self._reveal:
                ax = self._x(arr)
                p.setPen(QPen(QColor(T.TEXT2), 1.5))
                p.setBrush(QColor(T.PANEL))
                p.drawEllipse(QPointF(ax, y + self.LANE_H / 2), 4, 4)
            for s, e in self._wait.get(pid, []):
                if s >= self._reveal:
                    continue
                x0, x1 = self._x(s), self._x(min(float(e), self._reveal))
                if x1 > x0:
                    pen = QPen(QColor(T.TEXT3), 1, Qt.DashLine)
                    pen.setDashPattern([3, 3])
                    p.setPen(pen)
                    mid = y + self.LANE_H / 2
                    p.drawLine(QPointF(x0, mid), QPointF(x1, mid))
            for s, e in self._runs.get(pid, []):
                self._draw_run(p, pid, s, e, y)

        # CPU lane: past runs and the active segment
        cpu_y = self._y(0)
        for seg in self._result.segments:
            if seg.pid:
                self._draw_run(p, seg.pid, seg.start, seg.end, cpu_y, label=True)
            elif seg.start < self._reveal:
                x0 = self._x(seg.start)
                x1 = self._x(min(float(seg.end), self._reveal))
                if x1 > x0:
                    rect = QRectF(x0, cpu_y + 4, x1 - x0, self.LANE_H - 8)
                    p.setPen(QPen(QColor(T.LINE), 1))
                    p.setBrush(QColor(T.INSET))
                    p.drawRoundedRect(rect, 4, 4)
                    p.setPen(QColor(T.TEXT3))
                    p.setFont(T.ui_font(11))
                    p.drawText(rect, Qt.AlignCenter, "idle")

    def _draw_run(self, p: QPainter, pid: str, s: int, e: int, y: float,
                  label: bool = False) -> None:
        if s >= self._reveal:
            return
        t_now = self._cursor
        active = (s <= t_now < e) and (pid == self._running)
        c0, c1 = self._x(s), self._x(min(float(e), self._reveal))
        if c1 <= c0:
            return
        rect = QRectF(c0, y + 2, c1 - c0, self.LANE_H - 4)
        p.setPen(Qt.NoPen)
        if active:
            p.setBrush(QColor(T.AMBER))
            p.drawRoundedRect(rect, 6, 6)
            if label or rect.width() >= 24:
                p.setPen(QColor(T.ON_AMBER))
                p.setFont(T.mono_font(12, medium=True))
                p.drawText(rect, Qt.AlignCenter, pid)
        else:
            p.setBrush(QColor(T.BLOCK))
            p.drawRoundedRect(rect, 6, 6)
            if (label or rect.width() >= 24) and s < t_now:
                p.setPen(QColor(T.TEXT))
                p.setFont(T.mono_font(11))
                p.drawText(rect, Qt.AlignCenter, pid)

    def _draw_now(self, p: QPainter) -> None:
        x = self._x(self._cursor)
        top = self.RULER_H - 8
        bottom = self.height() - self.PAD_B
        p.setPen(QPen(QColor(T.AMBER), 2))
        p.drawLine(QPointF(x, top), QPointF(x, bottom))
        p.setBrush(QBrush(QColor(T.AMBER)))
        p.setPen(Qt.NoPen)
        p.drawPolygon([QPointF(x - 5, top - 6), QPointF(x + 5, top - 6), QPointF(x, top)])
