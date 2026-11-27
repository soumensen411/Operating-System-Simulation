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
from styles import design as T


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

    def set_step_interval(self, ms: int) -> None:
        from services.playback_controller import fit_animation_ms
        self._anim.setDuration(fit_animation_ms(ms, 180))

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

    def _lane_y(self, lane: int) -> float:
        return self.RULER_H + lane * (self.LANE_H + self.LANE_GAP)

    # ---- painting ----
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not self._result:
            p.setPen(QColor(T.TEXT3))
            p.setFont(T.ui_font(13))
            p.drawText(self.rect(), Qt.AlignCenter, "Run a simulation to draw the schedule")
            return
        self._paint_ruler_and_grid(p)
        self._paint_cpu_lane(p)
        for i, pid in enumerate(self._pids, start=1):
            self._paint_process_lane(p, i, pid)
        self._paint_cursor(p)

    def _paint_ruler_and_grid(self, p: QPainter) -> None:
        scale = self._scale()
        steps = (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000)
        unit = next((u for u in steps if u * scale >= 28), 1000)
        bottom = self.height() - self.PAD_B
        t = math.ceil(self._origin / unit) * unit
        p.setFont(T.mono_font(11, medium=False))
        while t <= self._end:
            x = self._x(t)
            p.setPen(QPen(QColor(T.LINE), 1))
            p.drawLine(QPointF(x, self.RULER_H - 4), QPointF(x, bottom))
            p.setPen(QColor(T.TEXT3))
            p.drawText(QRectF(x - 20, 26, 40, 14), Qt.AlignCenter, str(t))
            t += unit

    def _block(self, p, lane: int, s: float, e: float, current: bool, label: str | None) -> None:
        if e <= s:
            return
        x0, x1 = self._x(s), self._x(e)
        rect = QRectF(x0, self._lane_y(lane) + 2, max(2.0, x1 - x0), self.LANE_H - 4)
        p.setPen(QPen(QColor(T.PANEL), 1))
        p.setBrush(QColor(T.AMBER if current else T.BLOCK))
        p.drawRoundedRect(rect, 4, 4)
        if label and rect.width() >= 26:
            p.setPen(QColor(T.ON_AMBER if current else T.TEXT))
            p.setFont(T.mono_font(11))
            p.drawText(rect, Qt.AlignCenter, label)

    def _draw_runs(self, p, lane: int, pid: str, runs: list[tuple[int, int]]) -> None:
        for s, e in runs:
            if s >= self._reveal:
                break
            e_vis = min(e, self._reveal)
            if pid == self._running and s <= self._cursor < e:
                self._block(p, lane, s, self._cursor, False, pid)
                self._block(p, lane, self._cursor, e_vis, True, pid)
            else:
                self._block(p, lane, s, e_vis, False, pid)

    def _lane_label(self, p, lane: int, text: str, color: str) -> None:
        p.setPen(QColor(color))
        p.setFont(T.mono_font(12))
        p.drawText(QRectF(0, self._lane_y(lane), self.GUTTER - 8, self.LANE_H),
                   Qt.AlignVCenter | Qt.AlignLeft, text)

    def _paint_cpu_lane(self, p: QPainter) -> None:
        self._lane_label(p, 0, "CPU", T.TEXT2)
        for seg in self._result.segments:
            if seg.start >= self._reveal:
                break
            if seg.pid is None:                      # idle: hatched, quiet
                x0, x1 = self._x(seg.start), self._x(min(seg.end, self._reveal))
                rect = QRectF(x0, self._lane_y(0) + 2, max(2.0, x1 - x0), self.LANE_H - 4)
                p.setPen(QPen(QColor(T.LINE), 1))
                p.setBrush(QBrush(QColor(T.LINE), Qt.BDiagPattern))
                p.drawRoundedRect(rect, 4, 4)
            else:
                self._draw_runs(p, 0, seg.pid, [(seg.start, seg.end)])

    def _paint_process_lane(self, p: QPainter, lane: int, pid: str) -> None:
        cur = self._cursor
        if pid == self._running:
            color = T.AMBER
        elif cur >= self._done[pid] or cur < self._arrival[pid]:
            color = T.TEXT3
        else:
            color = T.TEXT2
        self._lane_label(p, lane, pid, color)
        cy = self._lane_y(lane) + self.LANE_H / 2
        pen = QPen(QColor(T.TEXT3), 1.25)
        pen.setDashPattern([3, 3])
        for s, e in self._wait[pid]:
            if s >= self._reveal:
                break
            p.setPen(pen)
            p.drawLine(QPointF(self._x(s), cy), QPointF(self._x(min(e, self._reveal)), cy))
        self._draw_runs(p, lane, pid, self._runs[pid])
        if self._arrival[pid] <= self._reveal:      # arrival ring
            p.setPen(QPen(QColor(T.TEXT2), 1.5))
            p.setBrush(QColor(T.PANEL))
            p.drawEllipse(QPointF(self._x(self._arrival[pid]), cy), 3.5, 3.5)

    def _paint_cursor(self, p: QPainter) -> None:
        x = self._x(self._cursor)
        p.setPen(QPen(QColor(T.AMBER), 1.5))
        p.drawLine(QPointF(x, 22), QPointF(x, self.height() - self.PAD_B))
        text = f"t = {round(self._cursor)}"
        p.setFont(T.mono_font(11))
        w = p.fontMetrics().horizontalAdvance(text) + 16
        px = min(max(x - w / 2, self.GUTTER - 8), self.width() - w - 2)
        pill = QRectF(px, 2, w, 20)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(T.AMBER))
        p.drawRoundedRect(pill, 6, 6)
        p.setPen(QColor(T.ON_AMBER))
        p.drawText(pill, Qt.AlignCenter, text)
