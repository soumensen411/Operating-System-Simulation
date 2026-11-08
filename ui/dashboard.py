"""Dashboard: real numbers from the simulation history, plus glassmorphic quick navigation cards."""
from __future__ import annotations

from typing import Callable

import pyqtgraph as pg
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractButton,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from services.history_service import get_history
from styles import colors as C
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

MODULE_META: dict[str, dict[str, str]] = {
    "Task Manager": {
        "icon": "▦",
        "tag": "SYSTEM TELEMETRY",
        "desc": "Real-time process monitor, CPU & RAM telemetry, and thread inspect.",
        "color": "#00E5A3",
    },
    "CPU Scheduling": {
        "icon": "⚡",
        "tag": "CPU CORE",
        "desc": "Simulate FCFS, SJF, SRTF, Round Robin & Priority with interactive Gantt chart.",
        "color": "#38BDF8",
    },
    "Banker's Algorithm": {
        "icon": "🔒",
        "tag": "DEADLOCK & RAG",
        "desc": "Deadlock avoidance, Resource Allocation Graph cycle detection & live matrix walkthrough.",
        "color": "#A78BFA",
    },
    "Memory Management": {
        "icon": "🧠",
        "tag": "VIRTUAL MEMORY",
        "desc": "Paging simulation with FIFO, LRU, Optimal page replacement & frame hit/miss analytics.",
        "color": "#F472B6",
    },
    "Disk Scheduling": {
        "icon": "💿",
        "tag": "STORAGE I/O",
        "desc": "Simulate FCFS, SSTF, SCAN, C-SCAN, LOOK cylinder traversal and track seek graphs.",
        "color": "#FBBF24",
    },
    "Process Synchronization": {
        "icon": "🔄",
        "tag": "CONCURRENCY",
        "desc": "Classic concurrency models: Producer-Consumer, Readers-Writers & Dining Philosophers.",
        "color": "#34D399",
    },
    "Algorithm Comparison": {
        "icon": "📊",
        "tag": "BENCHMARK",
        "desc": "Comparative side-by-side performance benchmarking across scheduling algorithms.",
        "color": "#818CF8",
    },
}


class GlassNavCard(QAbstractButton):
    """An ultra-slick glassmorphic quick navigation card with specular highlights and neon glow."""

    def __init__(self, title: str, meta: str = "", parent=None):
        super().__init__(parent)
        self.setText(title)
        self._meta = meta
        self.setFixedHeight(115)
        self.setMinimumWidth(280)
        self.setCursor(Qt.PointingHandCursor)
        self._info = MODULE_META.get(title, {
            "icon": "❖",
            "tag": "SIMULATION",
            "desc": "Interactive operating system simulation and analysis module.",
            "color": C.NEON,
        })

    def set_meta(self, meta: str) -> None:
        self._meta = meta
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)

        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        is_hovered = self.underMouse() or self.hasFocus()
        color_hex = self._info["color"]
        accent_color = QColor(color_hex)

        # 1. Dark frosted glass background with subtle gradient
        bg_grad = QLinearGradient(0, 0, 0, self.height())
        if is_hovered:
            bg_grad.setColorAt(0, QColor(22, 38, 41, 235))
            bg_grad.setColorAt(1, QColor(13, 23, 25, 245))
        else:
            bg_grad.setColorAt(0, QColor(18, 30, 32, 215))
            bg_grad.setColorAt(1, QColor(10, 17, 19, 230))

        p.setBrush(QBrush(bg_grad))

        # 2. Glass border with neon glow on hover
        if is_hovered:
            p.setPen(QPen(accent_color, 1.5))
        else:
            p.setPen(QPen(QColor(255, 255, 255, 28), 1))
        p.drawRoundedRect(rect, 14, 14)

        # 3. Specular top rim highlight (from GLASSERMORTISIN inspiration)
        top_shine = QLinearGradient(rect.left(), rect.top(), rect.right(), rect.top())
        top_shine.setColorAt(0, QColor(255, 255, 255, 10))
        top_shine.setColorAt(0.3, QColor(255, 255, 255, 80 if is_hovered else 50))
        top_shine.setColorAt(0.7, QColor(255, 255, 255, 80 if is_hovered else 50))
        top_shine.setColorAt(1, QColor(255, 255, 255, 10))
        p.setPen(QPen(QBrush(top_shine), 1))
        p.drawLine(QPointF(rect.left() + 14, rect.top() + 1),
                   QPointF(rect.right() - 14, rect.top() + 1))

        # 4. Icon glass badge (square with rounded corners)
        icon_rect = QRectF(14, 14, 38, 38)
        icon_bg = QColor(accent_color)
        icon_bg.setAlpha(35 if is_hovered else 22)
        p.setBrush(QBrush(icon_bg))
        icon_border = QColor(accent_color)
        icon_border.setAlpha(120 if is_hovered else 65)
        p.setPen(QPen(icon_border, 1))
        p.drawRoundedRect(icon_rect, 10, 10)

        p.setPen(QPen(accent_color if is_hovered else QColor(240, 248, 246)))
        p.setFont(T.ui_font(16, bold=True))
        p.drawText(icon_rect, Qt.AlignCenter, self._info["icon"])

        # 5. Category tag
        p.setFont(T.ui_font(10, bold=True))
        p.setPen(QPen(accent_color))
        p.drawText(QRectF(60, 14, 160, 14), Qt.AlignLeft | Qt.AlignVCenter, self._info["tag"])

        # 6. Title
        p.setFont(T.ui_font(14, bold=True))
        p.setPen(QPen(QColor(255, 255, 255)))
        p.drawText(QRectF(60, 30, self.width() - 180, 22), Qt.AlignLeft | Qt.AlignVCenter, self.text())

        # 7. Status Pill on Top Right
        if self._meta:
            meta_text = self._meta
            meta_w = max(70, len(meta_text) * 7 + 16)
            pill_rect = QRectF(self.width() - meta_w - 14, 14, meta_w, 22)
            pill_bg = QColor(0, 229, 163, 30 if is_hovered else 18)
            p.setBrush(QBrush(pill_bg))
            pill_border = QColor(0, 229, 163, 110 if is_hovered else 60)
            p.setPen(QPen(pill_border, 1))
            p.drawRoundedRect(pill_rect, 11, 11)

            p.setFont(T.ui_font(10, medium=True))
            p.setPen(QPen(QColor(C.NEON)))
            p.drawText(pill_rect, Qt.AlignCenter, meta_text)

        # 8. Description text (2 lines)
        p.setFont(T.ui_font(11))
        p.setPen(QPen(QColor(C.TEXT2)))
        desc_rect = QRectF(60, 56, self.width() - 76, 36)
        p.drawText(desc_rect, Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap, self._info["desc"])

        # 9. Bottom subtle launch link with arrow
        p.setFont(T.ui_font(11, medium=True))
        arrow_color = accent_color if is_hovered else QColor(C.TEXT3)
        p.setPen(QPen(arrow_color))
        link_text = "Launch Simulation  →" if is_hovered else "Open Module  →"
        p.drawText(QRectF(self.width() - 150, self.height() - 24, 136, 16),
                   Qt.AlignRight | Qt.AlignVCenter, link_text)


# Backwards compatibility alias
_ModuleRow = GlassNavCard


def _plot() -> pg.PlotWidget:
    w = pg.PlotWidget()
    w.setBackground(QColor("#0B1315"))
    w.setMinimumHeight(180)
    w.showGrid(y=True, alpha=0.15)
    w.setMouseEnabled(False, False)
    w.hideButtons()
    w.setMenuEnabled(False)
    for ax in ("left", "bottom"):
        axis = w.getAxis(ax)
        axis.setTextPen(C.TEXT3)
        axis.setPen(QColor(C.LINE))
        axis.setStyle(tickFont=QFont("Segoe UI", 8))
    return w


class HeroBanner(QFrame):
    """Frosted glass hero banner featuring status chips and studio tagline."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("panel")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(16)

        left = QVBoxLayout()
        left.setSpacing(4)
        t_row = QHBoxLayout()
        t_row.setSpacing(10)
        title = QLabel("Operating System Simulation Studio")
        title.setFont(T.ui_font(18, bold=True))
        title.setStyleSheet("color: #FFFFFF;")
        t_row.addWidget(title)

        chip = QLabel("● SYSTEM ENGINE ONLINE")
        chip.setFont(T.ui_font(10, bold=True))
        chip.setStyleSheet(f"""
            background: rgba(0, 229, 163, 0.14);
            color: {C.NEON};
            border: 1px solid rgba(0, 229, 163, 0.4);
            border-radius: 10px;
            padding: 3px 10px;
        """)
        t_row.addWidget(chip)
        t_row.addStretch()

        sub = QLabel("Interactive telemetry, CPU scheduling, deadlock avoidance, and memory simulation engine.")
        sub.setFont(T.ui_font(12))
        sub.setStyleSheet(f"color: {C.TEXT2};")

        left.addLayout(t_row)
        left.addWidget(sub)
        lay.addLayout(left)
        lay.addStretch()


class DashboardPage(PageShell):
    def __init__(self, nav_items: list[tuple[str, Callable[[], None]]],
                 ready: set[str] | None = None, parent=None):
        super().__init__("dashboard", "System Dashboard",
                         "Real-time overview of simulation runs, telemetry, and quick launch modules",
                         parent=parent)
        self._ready = set(ready) if ready is not None else {t for t, _ in nav_items}
        self._total_modules = len(nav_items)

        # 1. Hero glass banner
        self.content.addWidget(HeroBanner())

        # 2. Key Metrics Row
        figs, fl = panel(margins=16, spacing=12)
        self.fig = {k: Figure(t) for k, t in (
            ("total", "Total Simulations"),
            ("avg", "Avg Execution Time"),
            ("top", "Top Algorithm"),
            ("modules", "Modules Operational"),
        )}
        fl.addWidget(FigureGrid(list(self.fig.values())))
        self.content.addWidget(figs)

        # 3. Quick Navigation Cards Grid
        nav_panel, nl = panel(margins=18, spacing=14)
        n_head = QHBoxLayout()
        n_head.setSpacing(8)
        n_head.addWidget(label("Quick Launch Modules", "sectionTitle"))
        n_tag = QLabel(f"{len(nav_items)} Available")
        n_tag.setStyleSheet(f"color: {C.TEXT3}; font-size: 11px;")
        n_head.addWidget(n_tag)
        n_head.addStretch()
        nl.addLayout(n_head)

        self._rows: dict[str, GlassNavCard] = {}
        cards = []
        for title, go in nav_items:
            card = GlassNavCard(title, "")
            # QAbstractButton.clicked emits bool (checked state) as first arg —
            # wrap with a lambda that swallows it so `go()` is called cleanly.
            card.clicked.connect(lambda _checked=False, f=go: f())
            self._rows[title] = card
            cards.append(card)

        nl.addWidget(ResponsiveGrid(cards, min_item_width=320, spacing=14))
        self.content.addWidget(nav_panel)

        # 4. Recent Runs Table
        recent, rl = panel(margins=18, spacing=12)
        rl.addWidget(label("Recent Simulation Runs", "sectionTitle"))
        self.table = make_table(["When", "Module", "Algorithm", "Run Time"],
                                [Qt.AlignLeft, Qt.AlignLeft, Qt.AlignLeft, Qt.AlignRight])
        modes = (QHeaderView.ResizeToContents, QHeaderView.Stretch,
                 QHeaderView.ResizeToContents, QHeaderView.ResizeToContents)
        for c, mode in enumerate(modes):
            self.table.horizontalHeader().setSectionResizeMode(c, mode)
        self.empty = label("No simulations recorded yet. Launch an algorithm from the modules above.", "caption")
        rl.addWidget(self.empty)
        rl.addWidget(self.table)
        self.content.addWidget(recent)

        # 5. Activity Analytics Charts
        self.charts_panel, cl = panel(margins=18, spacing=12)
        cl.addWidget(label("Activity & Performance Telemetry", "sectionTitle"))
        self.p_usage, self.p_daily, self.p_perf = _plot(), _plot(), _plot()
        boxes = []
        for caption, plot in (("Algorithm Usage Frequency", self.p_usage),
                              ("Simulations Per Day", self.p_daily),
                              ("Execution Time in ms (Recent Runs)", self.p_perf)):
            box = QWidget()
            bl = QVBoxLayout(box)
            bl.setContentsMargins(0, 0, 0, 0)
            bl.setSpacing(6)
            bl.addWidget(label(caption, "caption"))
            bl.addWidget(plot)
            boxes.append(box)
        cl.addWidget(ResponsiveGrid(boxes, min_item_width=260, spacing=14))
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
        brushes = [C.NEON if i == highlight else C.BLOCK for i in range(len(values))]
        plot.addItem(pg.BarGraphItem(x=list(range(len(values))), height=values, width=0.6,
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
                row.set_meta("Ready ✓" if title in self._ready else "In Progress")

        self._bars(self.p_usage, [a for a, _ in usage], [c for _, c in usage], 0)
        daily = h.daily_counts()
        self._bars(self.p_daily, [d[DAY_FMT_SKIP:] for d, _ in daily], [c for _, c in daily],
                   len(daily) - 1)
        self.p_perf.clear()
        times = h.exec_times()
        if times:
            xs = list(range(1, len(times) + 1))
            self.p_perf.plot(xs, times, pen=pg.mkPen("#38BDF8", width=2))
            self.p_perf.plot(xs[-1:], times[-1:], pen=None, symbol="o", symbolSize=8,
                             symbolBrush=C.NEON, symbolPen=pg.mkPen(None))

        rows = h.recent()
        self.table.setRowCount(len(rows))
        for i, (ts, module, algo, ms) in enumerate(rows):
            for c, v in enumerate((ts[5:16], module, algo, f"{ms:.2f} ms")):
                self.table.setItem(i, c, table_item(v, Qt.AlignRight if c == 3 else Qt.AlignLeft,
                                                    mono=c in (0, 3)))
        fit_table(self.table)
