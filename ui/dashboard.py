"""Dashboard: quiet graphite surfaces, one amber accent, and the run-time chart as the main moment."""
from __future__ import annotations

from typing import Callable

import pyqtgraph as pg
from PySide6.QtCore import QEasingCurve, QPointF, QRectF, Qt, QVariantAnimation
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

from services.history_service import get_history
from styles import design as T
from ui.components.page_shell import PageShell
from ui.components.widgets import (
    Figure,
    FigureGrid,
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
        "icon": "activity",
        "desc": "Live processes, CPU and memory use, and a thread inspector",
    },
    "CPU Scheduling": {
        "icon": "chip",
        "desc": "FCFS, SJF, SRTF, Round Robin and Priority with a Gantt timeline",
    },
    "Banker's Algorithm": {
        "icon": "lock",
        "desc": "Deadlock avoidance, resource allocation graphs and cycle detection",
    },
    "Memory Management": {
        "icon": "memory",
        "desc": "Paging with FIFO, LRU and Optimal replacement, plus hit and miss counts",
    },
    "Disk Scheduling": {
        "icon": "disk",
        "desc": "FCFS, SSTF, SCAN, C-SCAN and LOOK head movement with seek graphs",
    },
    "Process Synchronization": {
        "icon": "sync",
        "desc": "Producer-Consumer, Readers-Writers and Dining Philosophers",
    },
    "File System": {
        "icon": "folder",
        "desc": "Contiguous, linked and indexed allocation with cluster map",
    },
    "Protection & Security": {
        "icon": "shield",
        "desc": "Access matrix, ACL, capability lists and RBAC policy audit",
    },
    "Algorithm Comparison": {
        "icon": "bars",
        "desc": "Side-by-side benchmarks across the scheduling algorithms",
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
    path = QPainterPath()
    path.moveTo(2, 4.5)
    path.lineTo(6, 4.5)
    path.lineTo(7.5, 6.5)
    path.lineTo(14, 6.5)
    path.lineTo(14, 13)
    path.lineTo(2, 13)
    path.closeSubpath()
    p.drawPath(path)


def _icon_shield(p: QPainter) -> None:
    path = QPainterPath()
    path.moveTo(8, 2.5)
    path.lineTo(13.5, 4.5)
    path.lineTo(13.5, 8.5)
    path.cubicTo(13.5, 12, 8, 14.5, 8, 14.5)
    path.cubicTo(8, 14.5, 2.5, 12, 2.5, 8.5)
    path.lineTo(2.5, 4.5)
    path.closeSubpath()
    p.drawPath(path)


def _icon_dot(p: QPainter) -> None:
    p.drawEllipse(QRectF(5, 5, 6, 6))


_ICONS: dict[str, Callable[[QPainter], None]] = {
    "activity": _icon_activity, "chip": _icon_chip, "lock": _icon_lock,
    "memory": _icon_memory, "disk": _icon_disk, "sync": _icon_sync,
    "bars": _icon_bars, "folder": _icon_folder, "shield": _icon_shield, "dot": _icon_dot,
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
    The footer id (P1, P2, ...) is the one signature detail: modules listed like a process table.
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

        # Row 1: icon + title, arrow appears on hover (fixed position, text never changes).
        _draw_icon(p, self._info["icon"], pad, pad + 2, _mix(TEXT_3, TEXT_2, t))
        p.setFont(T.ui_font(13, medium=True))
        p.setPen(QColor(TEXT))
        p.drawText(QRectF(pad + 26, pad, w - 2 * pad - 26 - 24, 20),
                   Qt.AlignLeft | Qt.AlignVCenter, self.text())

        p.save()
        p.setOpacity(t)
        arrow = QPen(QColor(TEXT_2), 1.5)
        arrow.setCapStyle(Qt.RoundCap)
        arrow.setJoinStyle(Qt.RoundJoin)
        p.setPen(arrow)
        ax, ay = w - pad - 14, pad + 10
        p.drawLine(QPointF(ax, ay), QPointF(ax + 12, ay))
        p.drawPolyline(_pts(ax + 8, ay - 4, ax + 12, ay, ax + 8, ay + 4))
        p.restore()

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
            p.drawText(QRectF(w - pad - tw, fy, tw, 16), Qt.AlignRight | Qt.AlignVCenter, self._meta)
            ready = self._meta.lower() != "in progress"
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(OK if ready else BAR))
            p.drawEllipse(QRectF(w - pad - tw - 14, fy + 5, 6, 6))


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
            p.drawText(QRectF(w - count_w, y, count_w, 16), Qt.AlignRight | Qt.AlignVCenter, str(count))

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


class HeroBanner(QFrame):
    """Plain context header: product name and what it does. No status claims, no gradient."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("heroBanner")
        self.setStyleSheet(f"""
            #heroBanner {{
                background: {SURFACE};
                border: 1px solid {BORDER};
                border-radius: 16px;
            }}
        """)
        # lay = QVBoxLayout(self)
        # lay.setContentsMargins(24, 20, 24, 20)
        # lay.setSpacing(4)

        # # title = QLabel("Operating System Simulation Studio")
        # title.setFont(T.ui_font(18, medium=True))
        # title.setStyleSheet(f"color: {TEXT};")

        # sub = QLabel("Run scheduling, deadlock, paging and disk simulations, then compare the results")
        # sub.setFont(T.ui_font(11))
        # sub.setStyleSheet(f"color: {TEXT_2};")

        # lay.addWidget(title)
        # lay.addWidget(sub)


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------
class DashboardPage(PageShell):
    def __init__(self, nav_items: list[tuple[str, Callable[[], None]]],
                 ready: set[str] | None = None, parent=None):
        super().__init__("dashboard", "System Dashboard",
                         "Simulation runs, run times and quick launch for every module",
                         parent=parent)
        self._ready = set(ready) if ready is not None else {t for t, _ in nav_items}
        self._total_modules = len(nav_items)

        # 1. Header
        self.content.addWidget(HeroBanner())

        # 2. Key metrics
        figs, fl = panel(margins=20, spacing=16)
        self.fig = {k: Figure(t) for k, t in (
            ("total", "Total simulations"),
            ("avg", "Avg run time"),
            ("top", "Most used algorithm"),
            ("modules", "Modules ready"),
        )}
        fl.addWidget(FigureGrid(list(self.fig.values())))
        self.content.addWidget(figs)

        # 3. Module cards
        nav_panel, nl = panel(margins=20, spacing=16)
        nl.addLayout(_section_head("Modules", f"{len(nav_items)} total"))

        self._rows: dict[str, ModuleCard] = {}
        cards = []
        for i, (title, go) in enumerate(nav_items, start=1):
            card = ModuleCard(title, "", index=i)
            # QAbstractButton.clicked emits bool (checked state) as first arg,
            # so wrap with a lambda that swallows it and calls go() cleanly.
            card.clicked.connect(lambda _checked=False, f=go: f())
            self._rows[title] = card
            cards.append(card)

        nl.addWidget(ResponsiveGrid(cards, min_item_width=320, spacing=16))
        self.content.addWidget(nav_panel)

        # 4. Recent runs
        recent, rl = panel(margins=20, spacing=16)
        rl.addLayout(_section_head("Recent runs"))
        self.table = make_table(["When", "Module", "Algorithm", "Run time"],
                                [Qt.AlignLeft, Qt.AlignLeft, Qt.AlignLeft, Qt.AlignRight])
        modes = (QHeaderView.ResizeToContents, QHeaderView.Stretch,
                 QHeaderView.ResizeToContents, QHeaderView.ResizeToContents)
        for c, mode in enumerate(modes):
            self.table.horizontalHeader().setSectionResizeMode(c, mode)
        self.empty = label("No runs yet. Open a module above to run a simulation", "caption")
        rl.addWidget(self.empty)
        rl.addWidget(self.table)
        self.content.addWidget(recent)

        # 5. Activity: one main chart, plus smaller views of a different kind
        self.charts_panel, cl = panel(margins=20, spacing=16)
        cl.addLayout(_section_head("Activity"))

        self.p_perf = _plot(min_height=280)
        self.p_daily = _plot(min_height=120)
        self.usage_list = RankedList()

        side = QWidget()
        sl = QVBoxLayout(side)
        sl.setContentsMargins(0, 0, 0, 0)
        sl.setSpacing(20)
        sl.addWidget(_chart_box("Algorithm usage", self.usage_list))
        sl.addWidget(_chart_box("Simulations per day", self.p_daily))
        sl.addStretch()

        body = QHBoxLayout()
        body.setSpacing(24)
        body.addWidget(_chart_box("Run time per simulation, in ms (dashed line is the average)",
                                  self.p_perf), 5)
        body.addWidget(side, 3)
        cl.addLayout(body)
        self.content.addWidget(self.charts_panel)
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
        self.fig["total"].set(str(total))
        self.fig["avg"].set(f"{h.avg_exec_ms():.2f}" if total else "-", "ms" if total else "")
        self.fig["top"].set(usage[0][0] if usage else "-")
        self.fig["modules"].set(f"{len(self._ready & set(self._rows))} of {self._total_modules}")
        self.empty.setVisible(total == 0)
        self.table.setVisible(total > 0)
        self.charts_panel.setVisible(total > 0)

        counts = dict(h.module_usage())
        for title, row in self._rows.items():
            if title in counts:
                n = counts[title]
                row.set_meta(f"{n} run{'s' if n != 1 else ''}")
            else:
                row.set_meta("Ready" if title in self._ready else "In progress")

        self.usage_list.set_data(usage)
        daily = h.daily_counts()
        self._bars(self.p_daily, [d[DAY_FMT_SKIP:] for d, _ in daily], [c for _, c in daily],
                   len(daily) - 1)

        self.p_perf.clear()
        times = h.exec_times()
        if times:
            xs = list(range(1, len(times) + 1))
            mean = sum(times) / len(times)
            self.p_perf.addItem(pg.InfiniteLine(
                pos=mean, angle=0, pen=pg.mkPen(TEXT_3, width=1, style=Qt.DashLine)))
            self.p_perf.plot(xs, times, pen=pg.mkPen(ACCENT, width=2))
            self.p_perf.plot(xs[-1:], times[-1:], pen=None, symbol="o", symbolSize=8,
                             symbolBrush=ACCENT, symbolPen=pg.mkPen(SURFACE, width=2))

        rows = h.recent()
        self.table.setRowCount(len(rows))
        for i, (ts, module, algo, ms) in enumerate(rows):
            for c, v in enumerate((ts[5:16], module, algo, f"{ms:.2f} ms")):
                self.table.setItem(i, c, table_item(v, Qt.AlignRight if c == 3 else Qt.AlignLeft,
                                                    mono=c in (0, 3)))
        fit_table(self.table)