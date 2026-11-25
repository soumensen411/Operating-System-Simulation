"""Dashboard: quiet graphite surfaces, one amber accent, and a kernel-style run trace as the
main moment (one lane per module, one tick per simulation, tick height is run time)."""
from __future__ import annotations

import time
from datetime import datetime
from typing import Callable

import pyqtgraph as pg
from PySide6.QtCore import QEasingCurve, QPointF, QRectF, Qt, QTimer, QVariantAnimation
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
)
from PySide6.QtWidgets import (
    QAbstractButton,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import ComboBox

from services.history_service import get_history
from styles import design as T
from styles.theme import add_theme_listener, apply_theme, is_dark_theme, remove_theme_listener
from ui.components.page_shell import PageShell
from ui.components.widgets import (
    ResponsiveGrid,
    fit_table,
    label,
    make_table,
    panel,
    table_item,
)

DAY_FMT_SKIP = 5     # "2026-11-08" -> "11-08"

# ---------------------------------------------------------------------------
# Design tokens (one neutral ramp, three text roles, one accent).
# If you want these shared with the rest of the app, move them into styles/colors.py.
# ---------------------------------------------------------------------------
ACCENT = "#F59E0B"        # the only accent: selection, latest run, top item
SURFACE = "#1B1C1F"       # card surface
SURFACE_HOVER = "#222327"  # one step up
BORDER = "#292B2F"        # hairline
BORDER_HOVER = "#42454B"
TRACK = "#2A2C31"         # empty part of a thin bar
BAR = "#5C6068"           # neutral data ink
TEXT = "#ECEDEF"          # primary
TEXT_2 = "#B0B4BB"        # secondary
TEXT_3 = "#8A8E96"        # muted (5:1 on SURFACE)
OK = "#5FB38A"            # toned-down "ready" status


def _mono(size: int) -> QFont:
    """Monospace font for ids, counts and axis labels (tabular figures)."""
    f = QFont()
    f.setFamilies(["JetBrains Mono", "Cascadia Mono", "Consolas", "Menlo", "Courier New"])
    f.setStyleHint(QFont.Monospace)
    f.setPointSize(size)
    return f


def _mix(a: str, b: str, t: float) -> QColor:
    """Blend two hex colors; t=0 gives a, t=1 gives b."""
    ca, cb = QColor(a), QColor(b)
    return QColor(
        round(ca.red() + (cb.red() - ca.red()) * t),
        round(ca.green() + (cb.green() - ca.green()) * t),
        round(ca.blue() + (cb.blue() - ca.blue()) * t),
    )


# ---------------------------------------------------------------------------
# Module metadata. No per-module colors: the chrome stays neutral.
# ---------------------------------------------------------------------------
MODULE_META: dict[str, dict[str, str]] = {
    "Task Manager": {
        "icon": "activity", "short": "Task Manager",
        "desc": "Live processes, CPU and memory use, and a thread inspector",
    },
    "CPU Scheduling": {
        "icon": "chip", "short": "CPU",
        "desc": "FCFS, SJF, SRTF, Round Robin and Priority with a Gantt timeline",
    },
    "Banker's Algorithm": {
        "icon": "lock", "short": "Banker's",
        "desc": "Deadlock avoidance, resource allocation graphs and cycle detection",
    },
    "Memory Management": {
        "icon": "memory", "short": "Memory",
        "desc": "Paging with FIFO, LRU and Optimal replacement, plus hit and miss counts",
    },
    "Disk Scheduling": {
        "icon": "disk", "short": "Disk",
        "desc": "FCFS, SSTF, SCAN, C-SCAN, LOOK and C-LOOK head movement with seek graphs",
    },
    "Process Synchronization": {
        "icon": "sync", "short": "Sync",
        "desc": "Producer-Consumer, Readers-Writers and Dining Philosophers",
    },
    "File System": {
        "icon": "folder", "short": "File System",
        "desc": "Contiguous, linked and indexed allocation on a block map, plus a directory tree",
    },
    "Protection & Security": {
        "icon": "shield", "short": "Security",
        "desc": "Access matrices, permission bits and umask, and password strength",
    },
    "Algorithm Comparison": {
        "icon": "bars", "short": "Compare",
        "desc": "Rank CPU, paging and disk algorithms on one input and export to CSV",
    },
}
DEFAULT_META = {"icon": "dot", "desc": "Interactive operating system simulation"}


# ---------------------------------------------------------------------------
# Line icons: one set, 16px box, 1.5 stroke, drawn with QPainter (no emoji fonts).
# ---------------------------------------------------------------------------
def _pts(*xy: float) -> QPolygonF:
    return QPolygonF([QPointF(xy[i], xy[i + 1]) for i in range(0, len(xy), 2)])


def _icon_activity(p: QPainter) -> None:
    p.drawPolyline(_pts(1, 8, 4, 8, 6.5, 3, 9.5, 13, 12, 8, 15, 8))


def _icon_chip(p: QPainter) -> None:
    p.drawRoundedRect(QRectF(4, 4, 8, 8), 1.5, 1.5)
    for v in (6.5, 9.5):
        p.drawLine(QPointF(v, 1.5), QPointF(v, 4))
        p.drawLine(QPointF(v, 12), QPointF(v, 14.5))
        p.drawLine(QPointF(1.5, v), QPointF(4, v))
        p.drawLine(QPointF(12, v), QPointF(14.5, v))


def _icon_lock(p: QPainter) -> None:
    p.drawRoundedRect(QRectF(3, 7, 10, 7), 1.5, 1.5)
    path = QPainterPath()
    path.moveTo(5.5, 7)
    path.lineTo(5.5, 5.5)
    path.cubicTo(5.5, 1.5, 10.5, 1.5, 10.5, 5.5)
    path.lineTo(10.5, 7)
    p.drawPath(path)


def _icon_memory(p: QPainter) -> None:
    for x, y in ((2, 2), (9, 2), (2, 9), (9, 9)):
        p.drawRoundedRect(QRectF(x, y, 5, 5), 1, 1)


def _icon_disk(p: QPainter) -> None:
    p.drawEllipse(QRectF(2, 2, 12, 12))
    p.drawEllipse(QRectF(6, 6, 4, 4))


def _icon_sync(p: QPainter) -> None:
    p.drawLine(QPointF(2, 5), QPointF(13, 5))
    p.drawPolyline(_pts(10, 2.5, 13, 5, 10, 7.5))
    p.drawLine(QPointF(14, 11), QPointF(3, 11))
    p.drawPolyline(_pts(6, 8.5, 3, 11, 6, 13.5))


def _icon_bars(p: QPainter) -> None:
    p.drawLine(QPointF(3, 13), QPointF(3, 9))
    p.drawLine(QPointF(8, 13), QPointF(8, 3))
    p.drawLine(QPointF(13, 13), QPointF(13, 6))


def _icon_folder(p: QPainter) -> None:
    p.drawRoundedRect(QRectF(2, 4.5, 12, 8.5), 1.5, 1.5)
    p.drawPolyline(_pts(2, 4.5, 2, 3.5, 6, 3.5, 7.5, 5))


def _icon_shield(p: QPainter) -> None:
    path = QPainterPath()
    path.moveTo(8, 1.8)
    path.lineTo(13, 3.6)
    path.lineTo(13, 7.5)
    path.cubicTo(13, 11, 10.5, 13, 8, 14.2)
    path.cubicTo(5.5, 13, 3, 11, 3, 7.5)
    path.lineTo(3, 3.6)
    path.closeSubpath()
    p.drawPath(path)
    p.drawPolyline(_pts(5.8, 8, 7.4, 9.6, 10.2, 6.2))


def _icon_dot(p: QPainter) -> None:
    p.drawEllipse(QRectF(5, 5, 6, 6))


_ICONS: dict[str, Callable[[QPainter], None]] = {
    "activity": _icon_activity, "chip": _icon_chip, "lock": _icon_lock,
    "memory": _icon_memory, "disk": _icon_disk, "sync": _icon_sync,
    "bars": _icon_bars, "dot": _icon_dot, "folder": _icon_folder, "shield": _icon_shield,
}


def _draw_icon(p: QPainter, name: str, x: float, y: float, color: QColor) -> None:
    p.save()
    p.translate(x, y)
    pen = QPen(color, 1.5)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    _ICONS.get(name, _icon_dot)(p)
    p.restore()


# ---------------------------------------------------------------------------
# Module card
# ---------------------------------------------------------------------------
class ModuleCard(QAbstractButton):
    """Navigation card: icon, title, description, and a footer with a process id and run status.

    Hover is a surface step plus a brighter hairline, faded in over 120 ms.
    Signature details: the footer id (P1, P2, ...) lists modules like a process table, the
    keycap is the real Ctrl+N shortcut, and the thin bar on the bottom edge is this module's
    share of all runs (amber for the busiest module).
    """

    PAD = 20

    def __init__(self, title: str, meta: str = "", parent=None, index: int = 0):
        super().__init__(parent)
        self.setText(title)
        self.setAccessibleName(title)
        self._meta = meta
        self._index = index
        self._info = MODULE_META.get(title, DEFAULT_META)
        self._t = 0.0                 # hover progress 0..1
        self._share = 0.0             # 0..1, runs relative to the busiest module
        self._busiest = False
        self._kb_focus = False        # focus ring only for keyboard focus
        # Height follows the font, so two description lines never clip (rounded to the 4px grid).
        self._desc_h = QFontMetrics(T.ui_font(11)).lineSpacing() * 2
        content = self.PAD + 20 + 8 + self._desc_h + 12 + 16 + self.PAD
        self.setFixedHeight(-(-content // 4) * 4)
        self.setMinimumWidth(280)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(120)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.valueChanged.connect(self._on_anim)

    # -- state -------------------------------------------------------------
    def set_meta(self, meta: str) -> None:
        self._meta = meta
        self.update()

    def set_share(self, share: float, busiest: bool) -> None:
        self._share, self._busiest = max(0.0, min(1.0, share)), busiest
        self.update()

    def _on_anim(self, value) -> None:
        self._t = float(value)
        self.update()

    def _animate_to(self, target: float) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._t)
        self._anim.setEndValue(target)
        self._anim.start()

    def enterEvent(self, event):
        self._animate_to(1.0)
        super().enterEvent(event)

    def leaveEvent(self, event):
        if not self._kb_focus:
            self._animate_to(0.0)
        super().leaveEvent(event)

    def focusInEvent(self, event):
        self._kb_focus = event.reason() in (Qt.TabFocusReason, Qt.BacktabFocusReason,
                                            Qt.ShortcutFocusReason)
        if self._kb_focus:
            self._animate_to(1.0)
        super().focusInEvent(event)

    def focusOutEvent(self, event):
        self._kb_focus = False
        if not self.underMouse():
            self._animate_to(0.0)
        self.update()
        super().focusOutEvent(event)

    # -- painting ----------------------------------------------------------
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)
        w, h, pad, t = self.width(), self.height(), self.PAD, self._t

        # Surface and hairline. Radius 12 for a card.
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setBrush(_mix(SURFACE, SURFACE_HOVER, t))
        p.setPen(QPen(_mix(BORDER, BORDER_HOVER, t), 1))
        p.drawRoundedRect(rect, 12, 12)

        if self._kb_focus:
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(ACCENT), 1.5))
            p.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 11, 11)

        # Row 1: icon + title on the left, the shortcut keycap on the right.
        keycap = f"Ctrl {self._index}" if 0 < self._index < 10 else ""
        kfont = _mono(9)
        kw = QFontMetrics(kfont).horizontalAdvance(keycap) + 14 if keycap else 0
        _draw_icon(p, self._info["icon"], pad, pad + 2, _mix(TEXT_3, TEXT_2, t))
        p.setFont(T.ui_font(13, bold=True))
        p.setPen(QColor(TEXT))
        p.drawText(QRectF(pad + 26, pad, w - 2 * pad - 26 - kw - 8, 20),
                   Qt.AlignLeft | Qt.AlignVCenter, self.text())
        if keycap:
            kr = QRectF(w - pad - kw, pad, kw, 20)
            p.setBrush(_mix(SURFACE, SURFACE_HOVER, 1.0))
            p.setPen(QPen(_mix(BORDER, BORDER_HOVER, t), 1))
            p.drawRoundedRect(kr.adjusted(0.5, 0.5, -0.5, -0.5), 5, 5)
            p.setFont(kfont)
            p.setPen(_mix(TEXT_3, TEXT_2, t))
            p.drawText(kr, Qt.AlignCenter, keycap)

        # Row 2: description, up to two lines.
        p.setFont(T.ui_font(11))
        p.setPen(QColor(TEXT_2))
        p.drawText(QRectF(pad, pad + 28, w - 2 * pad, self._desc_h),
                   Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap, self._info["desc"])

        # Footer: process id on the left, status on the right.
        fy = h - pad - 16
        mono = _mono(10)
        p.setFont(mono)
        p.setPen(QColor(TEXT_3))
        if self._index:
            p.drawText(QRectF(pad, fy, 48, 16), Qt.AlignLeft | Qt.AlignVCenter, f"P{self._index}")

        if self._meta:
            tw = QFontMetrics(mono).horizontalAdvance(self._meta)
            p.drawText(QRectF(w - pad - tw, fy, tw, 16), Qt.AlignRight | Qt.AlignVCenter,
                       self._meta)
            ready = self._meta.lower() != "in progress"
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(OK if ready else BAR))
            p.drawEllipse(QRectF(w - pad - tw - 14, fy + 5, 6, 6))

        # Load bar along the bottom edge, clipped to the card's rounded corners.
        if self._share > 0:
            clip = QPainterPath()
            clip.addRoundedRect(rect, 12, 12)
            p.setClipPath(clip)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(ACCENT if self._busiest else BAR))
            p.drawRect(QRectF(0, h - 3, w * self._share, 3))


# Backwards-compatible aliases for older imports
GlassNavCard = ModuleCard
_ModuleRow = ModuleCard


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------
def _plot(min_height: int) -> pg.PlotWidget:
    w = pg.PlotWidget()
    w.setBackground(None)                 # transparent: the panel surface shows through
    w.viewport().setAutoFillBackground(False)
    w.setStyleSheet("background: transparent;")
    w.setFrameShape(QFrame.NoFrame)
    w.setMinimumHeight(min_height)
    w.showGrid(y=True, alpha=0.08)
    w.setMouseEnabled(False, False)
    w.hideButtons()
    w.setMenuEnabled(False)
    for ax in ("left", "bottom"):
        axis = w.getAxis(ax)
        axis.setTextPen(QColor(TEXT_3))
        axis.setPen(QColor(BORDER))
        axis.setStyle(tickFont=_mono(9))
    return w


class RankedList(QWidget):
    """Algorithm usage as a ranked list with thin bars. The leader gets the accent."""

    ROW = 32
    MAX_ROWS = 6

    def __init__(self, parent=None):
        super().__init__(parent)
        self._items: list[tuple[str, int]] = []
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setFixedHeight(self.ROW)

    def set_data(self, items: list[tuple[str, int]]) -> None:
        self._items = list(items)[: self.MAX_ROWS]
        self.setFixedHeight(max(1, len(self._items)) * self.ROW)
        self.update()

    def paintEvent(self, _):
        if not self._items:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)
        w = self.width()
        top = max(c for _, c in self._items) or 1
        name_font, count_font = T.ui_font(11), _mono(10)
        fm = QFontMetrics(name_font)
        count_w = 40
        for i, (name, count) in enumerate(self._items):
            y = i * self.ROW
            p.setFont(name_font)
            p.setPen(QColor(TEXT_2))
            p.drawText(QRectF(0, y, w - count_w - 8, 16), Qt.AlignLeft | Qt.AlignVCenter,
                       fm.elidedText(name, Qt.ElideRight, w - count_w - 8))
            p.setFont(count_font)
            p.setPen(QColor(TEXT_3))
            p.drawText(QRectF(w - count_w, y, count_w, 16), Qt.AlignRight | Qt.AlignVCenter,
                       str(count))

            p.setPen(Qt.NoPen)
            p.setBrush(QColor(TRACK))
            p.drawRoundedRect(QRectF(0, y + 20, w, 4), 2, 2)
            p.setBrush(QColor(ACCENT if i == 0 else BAR))
            p.drawRoundedRect(QRectF(0, y + 20, max(4.0, w * count / top), 4), 2, 2)


# ---------------------------------------------------------------------------
# Small layout helpers
# ---------------------------------------------------------------------------
def _section_head(title: str, meta: str = "") -> QHBoxLayout:
    row = QHBoxLayout()
    row.setSpacing(12)
    row.addWidget(label(title, "sectionTitle"))
    row.addStretch()
    if meta:
        m = QLabel(meta)
        m.setFont(_mono(10))
        m.setStyleSheet(f"color: {TEXT_3};")
        row.addWidget(m)
    return row


def _chart_box(caption: str, body: QWidget) -> QWidget:
    box = QWidget()
    bl = QVBoxLayout(box)
    bl.setContentsMargins(0, 0, 0, 0)
    bl.setSpacing(8)
    bl.addWidget(label(caption, "caption"))
    bl.addWidget(body)
    return box


class SessionClock(QLabel):
    """Live session timer. A static status dot, no pulsing; the digits are the live part."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFont(_mono(10))
        self.setStyleSheet(f"color: {TEXT_3};")
        self._t0 = time.monotonic()
        self._last = ""
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._tick)

    def set_last_run(self, ts: str | None) -> None:
        self._last = ts or ""
        self._tick()

    def _ago(self) -> str:
        if not self._last:
            return "no runs yet"
        try:
            secs = max(0, int((datetime.now() - datetime.strptime(
                self._last, "%Y-%m-%d %H:%M:%S")).total_seconds()))
        except ValueError:
            return ""
        if secs < 60:
            return f"{secs}s ago"
        if secs < 3600:
            return f"{secs // 60}m ago"
        if secs < 86400:
            return f"{secs // 3600}h ago"
        return f"{secs // 86400}d ago"

    def _tick(self) -> None:
        up = int(time.monotonic() - self._t0)
        h, rem = divmod(up, 3600)
        m, sec = divmod(rem, 60)
        last = f"last run {self._ago()}" if self._last else "no runs yet"
        self.setText(f"session {h:02d}:{m:02d}:{sec:02d}   {last}")

    def showEvent(self, e):
        self._tick()
        self._timer.start()
        super().showEvent(e)

    def hideEvent(self, e):
        self._timer.stop()
        super().hideEvent(e)


class MetricStrip(QFrame):
    """Four headline numbers, each with one line of context underneath."""

    KEYS = (("total", "Total simulations"), ("avg", "Avg run time"),
            ("top", "Most used algorithm"), ("modules", "Modules ready"))

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("metricStrip")
        self.setStyleSheet(f"#metricStrip {{ background: {SURFACE}; border: 1px solid {BORDER};"
                           f" border-radius: 16px; }}")
        row = QHBoxLayout(self)
        row.setContentsMargins(24, 18, 24, 18)
        row.setSpacing(0)
        self._value: dict[str, QLabel] = {}
        self._unit: dict[str, QLabel] = {}
        self._note: dict[str, QLabel] = {}
        for i, (key, caption) in enumerate(self.KEYS):
            if i:
                bar = QFrame()
                bar.setFixedWidth(1)
                bar.setStyleSheet(f"background: {BORDER};")
                row.addSpacing(24)
                row.addWidget(bar)
                row.addSpacing(24)
            col = QVBoxLayout()
            col.setSpacing(4)
            cap = QLabel(caption)
            cap.setFont(T.ui_font(11))
            cap.setStyleSheet(f"color: {TEXT_3};")
            val_row = QHBoxLayout()
            val_row.setSpacing(6)
            val = QLabel("-")
            val.setFont(_mono(20))
            val.setStyleSheet(f"color: {ACCENT if key == 'total' else TEXT}; font-weight: 600;")
            unit = QLabel("")
            unit.setFont(T.ui_font(11))
            unit.setStyleSheet(f"color: {TEXT_3};")
            val_row.addWidget(val)
            val_row.addWidget(unit, 0, Qt.AlignBottom)
            val_row.addStretch()
            note = QLabel("")
            note.setFont(_mono(9))
            note.setStyleSheet(f"color: {TEXT_3};")
            col.addWidget(cap)
            col.addLayout(val_row)
            col.addWidget(note)
            row.addLayout(col, 1)
            self._value[key], self._unit[key], self._note[key] = val, unit, note

    def text(self, key: str) -> str:
        return self._value[key].text()

    def note(self, key: str) -> str:
        return self._note[key].text()

    def set(self, key: str, value: str, unit: str = "", note: str = "") -> None:
        self._value[key].setText(value)
        self._unit[key].setText(unit)
        self._note[key].setText(note)


class RunTrace(QWidget):
    """One lane per module and one tick per simulation, oldest on the left. Tick height is run
    time, the newest run is amber. Hover a column to read that run."""

    LANE, TOP, BOTTOM, GUTTER = 28, 26, 6, 118

    def __init__(self, parent=None):
        super().__init__(parent)
        self._lanes: list[str] = []
        self._runs: list[tuple[str, str, float, str]] = []
        self._cols = 60
        self._hover = -1
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setFixedHeight(self.TOP + self.BOTTOM + self.LANE)

    def set_data(self, lanes: list[str], runs: list[tuple[str, str, float, str]],
                 cols: int = 60) -> None:
        self._lanes, self._runs, self._cols = lanes, runs, cols
        self._hover = -1
        self.setFixedHeight(self.TOP + self.BOTTOM + self.LANE * max(1, len(lanes)))
        self.update()

    def _geom(self) -> tuple[float, float]:
        plot_w = max(60.0, self.width() - self.GUTTER - 4)
        return plot_w, plot_w / self._cols

    def _col_at(self, x: float) -> int:
        _, cw = self._geom()
        slot = int((x - self.GUTTER) // cw)
        offset = self._cols - len(self._runs)         # runs are right-aligned
        i = slot - offset
        return i if 0 <= i < len(self._runs) else -1

    def mouseMoveEvent(self, e):
        i = self._col_at(e.position().x())
        if i != self._hover:
            self._hover = i
            self.update()

    def leaveEvent(self, e):
        self._hover = -1
        self.update()
        super().leaveEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)
        w = self.width()
        plot_w, cw = self._geom()
        offset = self._cols - len(self._runs)
        lane_of = {name: i for i, name in enumerate(self._lanes)}
        busy = {r[0] for r in self._runs}

        # Readout line: the hovered run, or the latest one.
        shown = self._hover if self._hover >= 0 else len(self._runs) - 1
        p.setFont(_mono(9))
        if self._runs and shown >= 0:
            mod, algo, ms, ts = self._runs[shown]
            tag = "latest" if shown == len(self._runs) - 1 and self._hover < 0 else "run"
            p.setPen(QColor(ACCENT if tag == "latest" else TEXT_2))
            p.drawText(QRectF(self.GUTTER, 0, plot_w, self.TOP - 4),
                       Qt.AlignRight | Qt.AlignVCenter,
                       f"{tag}  {mod}  {algo}  {ms:.2f} ms  {ts[5:16]}")

        for i, name in enumerate(self._lanes):
            y = self.TOP + i * self.LANE
            info = MODULE_META.get(name, DEFAULT_META)
            p.setFont(_mono(9))
            p.setPen(QColor(TEXT_3))
            p.drawText(QRectF(0, y, 24, self.LANE), Qt.AlignLeft | Qt.AlignVCenter, f"P{i + 1}")
            p.setFont(T.ui_font(11))
            p.setPen(QColor(TEXT_2 if name in busy else TEXT_3))
            p.drawText(QRectF(26, y, self.GUTTER - 30, self.LANE), Qt.AlignLeft | Qt.AlignVCenter,
                       info.get("short", name))
            base = y + self.LANE - 4
            p.setPen(QPen(QColor(BORDER), 1))
            p.drawLine(QPointF(self.GUTTER, base + 0.5), QPointF(w, base + 0.5))

        if not self._runs:
            p.setFont(T.ui_font(11))
            p.setPen(QColor(TEXT_3))
            p.drawText(QRectF(self.GUTTER, self.TOP, plot_w, self.LANE * len(self._lanes)),
                       Qt.AlignCenter, "Idle. Every simulation you run lands here as a tick")
            return

        # Scale to the 90th percentile so one slow outlier does not flatten every other tick.
        ordered = sorted(r[2] for r in self._runs)
        top_ms = ordered[min(len(ordered) - 1, int(len(ordered) * 0.9))] or ordered[-1] or 1.0
        tick_w = max(2.0, min(6.0, cw * 0.5))
        last = len(self._runs) - 1
        if self._hover >= 0:                      # column guide behind the ticks
            gx = self.GUTTER + (offset + self._hover + 0.5) * cw
            p.setPen(QPen(QColor(BORDER_HOVER), 1))
            p.drawLine(QPointF(gx, self.TOP - 2), QPointF(gx, self.height() - self.BOTTOM))
        p.setPen(Qt.NoPen)
        for i, (mod, _a, ms, _t) in enumerate(self._runs):
            lane = lane_of.get(mod)
            if lane is None:
                continue
            y = self.TOP + lane * self.LANE
            height = 4 + min(ms / top_ms, 1.0) * (self.LANE - 10)
            x = self.GUTTER + (offset + i + 0.5) * cw - tick_w / 2
            colour = ACCENT if i == last else TEXT if i == self._hover else TEXT_3
            p.setBrush(QColor(colour))
            p.drawRoundedRect(QRectF(x, y + self.LANE - 4 - height, tick_w, height), 1.5, 1.5)


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------
class DashboardPage(PageShell):
    TRACE_RUNS = 60

    def __init__(self, nav_items: list[tuple[str, Callable[[], None]]],
                 ready: set[str] | None = None, parent=None):
        super().__init__("dashboard", "System Dashboard",
                         "Simulation runs, run times and quick launch for every module",
                         parent=parent)
        self._ready = set(ready) if ready is not None else {t for t, _ in nav_items}
        self._total_modules = len(nav_items)
        self._lanes = [t for t, _ in nav_items]

        # 1. Header: live session readout on the right
        self.theme_selector = ComboBox()
        self.theme_selector.addItems(["Dark", "Light"])
        self.theme_selector.setCurrentText("Dark" if is_dark_theme() else "Light")
        self.theme_selector.setFixedWidth(112)
        self.theme_selector.setToolTip("Choose the application color theme")
        self.theme_selector.setAccessibleName("Color theme")
        self.theme_selector.currentTextChanged.connect(
            lambda theme: apply_theme(dark=theme == "Dark")
        )
        add_theme_listener(self._on_theme_changed)
        self.header_row.addWidget(self.theme_selector, 0, Qt.AlignBottom)

        self.clock = SessionClock()
        self.header_row.addWidget(self.clock, 0, Qt.AlignBottom)

        # 2. Key metrics, each with a line of context
        self.metrics = MetricStrip()
        self.content.addWidget(self.metrics)

        # 3. Run trace: the main moment
        trace_panel, tl = panel(margins=20, spacing=12)
        self.trace_meta = f"last {self.TRACE_RUNS} runs, tick height is run time"
        tl.addLayout(_section_head("Run trace", self.trace_meta))
        self.trace = RunTrace()
        tl.addWidget(self.trace)
        self.content.addWidget(trace_panel)

        # 4. Module cards
        nav_panel, nl = panel(margins=20, spacing=16)
        nl.addLayout(_section_head("Modules", f"{len(nav_items)} total"))
        self._rows: dict[str, ModuleCard] = {}
        cards = []
        for i, (title, go) in enumerate(nav_items, start=1):
            card = ModuleCard(title, "", index=i)
            card.clicked.connect(lambda _checked=False, f=go: f())
            self._rows[title] = card
            cards.append(card)
        nl.addWidget(ResponsiveGrid(cards, min_item_width=320, spacing=16))
        self.content.addWidget(nav_panel)

        # 5. Recent runs next to usage charts
        recent, rl = panel(margins=20, spacing=16)
        rl.addLayout(_section_head("Recent runs"))
        self.table = make_table(["When", "Module", "Algorithm", "Run time"],
                                [Qt.AlignLeft, Qt.AlignLeft, Qt.AlignLeft, Qt.AlignRight])
        modes = (QHeaderView.ResizeToContents, QHeaderView.Stretch,
                 QHeaderView.ResizeToContents, QHeaderView.ResizeToContents)
        for c, mode in enumerate(modes):
            self.table.horizontalHeader().setSectionResizeMode(c, mode)
        rl.addWidget(self.table)
        rl.addStretch()

        side, sl = panel(margins=20, spacing=20)
        self.usage_list = RankedList()
        self.p_daily = _plot(min_height=120)
        sl.addWidget(_chart_box("Algorithm usage", self.usage_list))
        sl.addWidget(_chart_box("Simulations per day", self.p_daily))
        sl.addStretch()

        self.lower = ResponsiveGrid([recent, side], min_item_width=420, align_top=True)
        self.content.addWidget(self.lower)
        self.content.addStretch()

    def showEvent(self, event):
        self.refresh()
        super().showEvent(event)

    @staticmethod
    def _bars(plot: pg.PlotWidget, labels: list[str], values: list[float], highlight: int) -> None:
        plot.clear()
        if not values:
            return
        brushes = [ACCENT if i == highlight else BAR for i in range(len(values))]
        plot.addItem(pg.BarGraphItem(x=list(range(len(values))), height=values, width=0.5,
                                     brushes=brushes, pens=[pg.mkPen(None)] * len(values)))
        plot.getAxis("bottom").setTicks([list(enumerate(labels))])
        plot.setXRange(-0.7, max(len(values), 4) - 0.3)

    def refresh(self) -> None:
        h = get_history()
        total, usage = h.total(), h.algorithm_usage()
        counts = dict(h.module_usage())

        m = self.metrics
        m.set("total", str(total), note=f"{h.today_count()} today")
        m.set("avg", f"{h.avg_exec_ms():.2f}" if total else "-", "ms" if total else "",
              f"fastest {h.min_exec_ms():.2f} ms" if total else "")
        m.set("top", usage[0][0] if usage else "-",
              note=f"{100 * usage[0][1] / total:.0f}% of runs" if usage else "")
        n_ready = len(self._ready & set(self._rows))
        m.set("modules", f"{n_ready} of {self._total_modules}",
              note="all ready" if n_ready == self._total_modules
              else f"{self._total_modules - n_ready} in progress")

        runs = h.recent_runs(self.TRACE_RUNS)
        self.trace.set_data(self._lanes, runs, self.TRACE_RUNS)
        self.clock.set_last_run(runs[-1][3] if runs else None)

        top = max(counts.values(), default=0)
        for title, row in self._rows.items():
            if title in counts:
                n = counts[title]
                row.set_meta(f"{n} run{'s' if n != 1 else ''}")
                row.set_share(n / top if top else 0, n == top)
            else:
                row.set_meta("Ready" if title in self._ready else "In progress")
                row.set_share(0, False)

        self.lower.setVisible(total > 0)
        self.usage_list.set_data(usage)
        daily = h.daily_counts()
        self._bars(self.p_daily, [d[DAY_FMT_SKIP:] for d, _ in daily], [c for _, c in daily],
                   len(daily) - 1)

        rows = h.recent()
        self.table.setRowCount(len(rows))
        for i, (ts, module, algo, ms) in enumerate(rows):
            for c, v in enumerate((ts[5:16], module, algo, f"{ms:.2f} ms")):
                self.table.setItem(i, c, table_item(v, Qt.AlignRight if c == 3 else Qt.AlignLeft,
                                                    mono=c in (0, 3)))

    def _on_theme_changed(self, dark: bool) -> None:
        self.theme_selector.blockSignals(True)
        self.theme_selector.setCurrentText("Dark" if dark else "Light")
        self.theme_selector.blockSignals(False)
        self.update()

    def closeEvent(self, event):
        remove_theme_listener(self._on_theme_changed)
        super().closeEvent(event)

        fit_table(self.table)
