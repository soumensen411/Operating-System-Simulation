"""Home Page / Dashboard aligned with the graphite + amber timetable board theme.
Features:
- Dispatcher timetable hero banner with amber signal indicator.
- 4 Overview Stat Cards.
- Quick Navigation Grid of ModuleNavCards for all 7 modules.
- Analytics charts with amber signal traces and recent execution history.
"""
from __future__ import annotations

from typing import Callable
import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QTableWidgetItem, QVBoxLayout, QWidget
from qfluentwidgets import BodyLabel, CaptionLabel, CardWidget, FluentIcon as FIF, SubtitleLabel, TableWidget
from services.history_service import get_history
from styles import colors
from styles import cpu_theme as T
from ui.components.module_card import ModuleNavCard
from ui.components.scroll_page import make_scrollable
from ui.components.stat_card import StatCard

MODULE_COUNT = 7


def _plot(title: str) -> pg.PlotWidget:
    w = pg.PlotWidget()
    w.setBackground(T.PANEL)
    w.setTitle(title, color=T.TEXT, size="10pt")
    w.setMinimumHeight(190)
    w.showGrid(y=True, alpha=0.15)
    w.setMouseEnabled(False, False)
    w.hideButtons()
    for ax in ("left", "bottom"):
        w.getAxis(ax).setTextPen(T.TEXT3)
        w.getAxis(ax).setPen(QColor(T.LINE))
    return w


class DashboardPage(QWidget):
    def __init__(self, nav_items: list[tuple[str, Callable[[], None]]], parent=None):
        super().__init__(parent)
        self.setObjectName("dashboard")

        # Map nav title to callback
        self.nav_dict = dict(nav_items)

        # Wrap in transparent scrollable area
        root = make_scrollable(self, "dashboard")
        root.setSpacing(16)

        # =========================================================================
        # 1. Hero Dispatcher Banner
        # =========================================================================
        hero_card = CardWidget()
        hero_card.setStyleSheet(f"""
            CardWidget {{
                background-color: {T.PANEL};
                border: 1px solid {T.LINE};
                border-radius: 12px;
            }}
        """)
        hero_lay = QVBoxLayout(hero_card)
        hero_lay.setContentsMargins(20, 18, 20, 18)
        hero_lay.setSpacing(8)

        # Status Pill Badge
        badge_row = QHBoxLayout()
        lbl_badge = QLabel("●  OS DISPATCHER CONSOLE • ALL SYSTEMS NORMAL")
        lbl_badge.setFont(T.mono_font(10, medium=True))
        lbl_badge.setStyleSheet(f"""
            color: {T.AMBER};
            padding: 4px 10px;
            background-color: {T.INSET};
            border: 1px solid {T.LINE};
            border-radius: 6px;
        """)
        badge_row.addWidget(lbl_badge)
        badge_row.addStretch()
        hero_lay.addLayout(badge_row)

        lbl_hero_title = QLabel("Operating System Laboratory Simulator")
        lbl_hero_title.setFont(T.ui_font(22, medium=True))
        lbl_hero_title.setStyleSheet(f"color: {T.TEXT};")
        hero_lay.addWidget(lbl_hero_title)

        lbl_hero_desc = QLabel(
            "Interactive visualization and algorithmic simulation of foundational operating system concepts: "
            "Process Scheduling, Deadlock Avoidance, Real-time Task Management, Virtual Memory, and Concurrency."
        )
        lbl_hero_desc.setWordWrap(True)
        lbl_hero_desc.setFont(T.ui_font(13))
        lbl_hero_desc.setStyleSheet(f"color: {T.TEXT2}; line-height: 1.4;")
        hero_lay.addWidget(lbl_hero_desc)

        root.addWidget(hero_card)

        # =========================================================================
        # 2. Overview Stat Cards
        # =========================================================================
        stat_cards_lay = QHBoxLayout()
        stat_cards_lay.setSpacing(12)

        self.c_modules = StatCard("Simulation Modules", str(MODULE_COUNT))
        self.c_total = StatCard("Simulations Run")
        self.c_avg = StatCard("Avg Execution Time")
        self.c_top = StatCard("Most Used Algorithm")

        for c in (self.c_modules, self.c_total, self.c_avg, self.c_top):
            c.setStyleSheet(f"""
                CardWidget {{
                    background-color: {T.PANEL};
                    border: 1px solid {T.LINE};
                    border-radius: 12px;
                }}
            """)
            stat_cards_lay.addWidget(c)
        root.addLayout(stat_cards_lay)

        # =========================================================================
        # 3. Quick Navigation Grid
        # =========================================================================
        sec_nav = QVBoxLayout()
        sec_nav.setSpacing(2)
        lbl_sec = SubtitleLabel("Simulation Modules")
        lbl_sec.setFont(T.ui_font(16, medium=True))
        lbl_sec.setStyleSheet(f"color: {T.TEXT};")
        lbl_sec_sub = CaptionLabel("Select any policy or module below to launch the interactive simulation.")
        lbl_sec_sub.setStyleSheet(f"color: {T.TEXT3}; font-size: 12px;")
        sec_nav.addWidget(lbl_sec)
        sec_nav.addWidget(lbl_sec_sub)
        root.addLayout(sec_nav)

        grid_nav = QGridLayout()
        grid_nav.setHorizontalSpacing(12)
        grid_nav.setVerticalSpacing(12)

        modules_info = [
            (
                "CPU Scheduling",
                "Core Scheduling",
                "Interactive Gantt timeline simulation for FCFS, SJF, SRTF, Round Robin & Priority algorithms.",
                FIF.SPEED_HIGH,
                T.AMBER,
            ),
            (
                "Task Manager",
                "Live System Monitor",
                "Real-time CPU and Memory usage graphs, live process table, heatmap load & task manager.",
                FIF.TILES,
                T.AMBER,
            ),
            (
                "Banker's Algorithm",
                "Deadlock Avoidance",
                "Safety check step-by-step walkthrough, resource request testing & Single/Multi-Instance RAG.",
                FIF.CERTIFICATE,
                T.AMBER,
            ),
            (
                "Memory Management",
                "Paging & Virtual Memory",
                "Visualizer for FIFO, LRU, LFU, Clock page replacement and memory partition schemes.",
                FIF.APPLICATION,
                "#60A5FA",
            ),
            (
                "Disk Scheduling",
                "Secondary Storage",
                "Track head movement visualizer for FCFS, SSTF, SCAN, C-SCAN, LOOK & C-LOOK.",
                FIF.ALBUM,
                "#34D399",
            ),
            (
                "Process Synchronization",
                "Concurrency & Locks",
                "Classic concurrency problems: Producer-Consumer, Readers-Writers & Semaphores.",
                FIF.SYNC,
                "#A78BFA",
            ),
            (
                "Algorithm Comparison",
                "Benchmarks & Metrics",
                "Side-by-side performance benchmarks, turnaround and waiting time comparative charts.",
                FIF.PIE_SINGLE,
                "#F472B6",
            ),
        ]

        cols = 3
        for idx, (title, cat, desc, icon, acc_col) in enumerate(modules_info):
            row = idx // cols
            col = idx % cols
            cb = self.nav_dict.get(title, lambda: None)
            card = ModuleNavCard(
                title=title,
                category=cat,
                description=desc,
                icon=icon,
                on_click=cb,
                accent_color=acc_col,
            )
            if idx == len(modules_info) - 1 and col != 0:
                grid_nav.addWidget(card, row, col, 1, cols - col)
            else:
                grid_nav.addWidget(card, row, col)

        root.addLayout(grid_nav)

        # =========================================================================
        # 4. Analytics & Execution History
        # =========================================================================
        root.addSpacing(4)
        sec_hist = QVBoxLayout()
        sec_hist.setSpacing(2)
        lbl_hist = SubtitleLabel("Simulation Analytics")
        lbl_hist.setFont(T.ui_font(16, medium=True))
        lbl_hist.setStyleSheet(f"color: {T.TEXT};")
        lbl_hist_sub = CaptionLabel("Execution times and usage statistics across simulation runs.")
        lbl_hist_sub.setStyleSheet(f"color: {T.TEXT3}; font-size: 12px;")
        sec_hist.addWidget(lbl_hist)
        sec_hist.addWidget(lbl_hist_sub)
        root.addLayout(sec_hist)

        self.empty = BodyLabel("No simulations run yet. Run one from CPU Scheduling to view statistics here.")
        self.empty.setStyleSheet(f"color:{T.AMBER};")
        root.addWidget(self.empty)

        # Charts row
        charts = QHBoxLayout()
        charts.setSpacing(12)
        self.p_usage = _plot("Algorithm Usage")
        self.p_daily = _plot("Simulations per Day")
        self.p_perf = _plot("Execution Time (ms), Recent Runs")
        for p in (self.p_usage, self.p_daily, self.p_perf):
            charts.addWidget(p)
        root.addLayout(charts)

        self.modules_label = BodyLabel("")
        self.modules_label.setStyleSheet(f"color:{T.TEXT3}; font-size: 12px;")
        root.addWidget(self.modules_label)

        # Recent runs table
        self.table = TableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Time", "Module", "Algorithm", "Exec (ms)"])
        self.table.verticalHeader().hide()
        self.table.setMinimumHeight(160)
        root.addWidget(self.table)

        root.addStretch()

    def showEvent(self, event):
        self.refresh()
        super().showEvent(event)

    @staticmethod
    def _bars(plot: pg.PlotWidget, labels: list[str], values: list[float], color: str) -> None:
        plot.clear()
        if not values:
            return
        plot.addItem(pg.BarGraphItem(x=list(range(len(values))), height=values,
                                     width=0.6, brush=color))
        plot.getAxis("bottom").setTicks([list(enumerate(labels))])
        plot.setXRange(-0.7, len(values) - 0.3)

    def refresh(self) -> None:
        h = get_history()
        total, usage = h.total(), h.algorithm_usage()
        self.c_total.set_value(str(total))
        self.c_avg.set_value(f"{h.avg_exec_ms():.2f} ms" if total else "-")
        self.c_top.set_value(usage[0][0] if usage else "-")
        self.empty.setVisible(total == 0)

        self._bars(self.p_usage, [a for a, _ in usage], [c for _, c in usage], T.AMBER)
        daily = h.daily_counts()
        self._bars(self.p_daily, [d[5:] for d, _ in daily], [c for _, c in daily], T.BLOCK)

        self.p_perf.clear()
        times = h.exec_times()
        if times:
            self.p_perf.plot(
                list(range(1, len(times) + 1)),
                times,
                pen=pg.mkPen(T.AMBER, width=2),
                symbol="o",
                symbolBrush=T.AMBER,
                symbolSize=6,
            )

        mods = h.module_usage()
        self.modules_label.setText("Module usage: " + ("   ".join(f"{m}: {c}" for m, c in mods) or "-"))
        rows = h.recent()
        self.table.setRowCount(len(rows))
        for i, (ts, module, algo, ms) in enumerate(rows):
            for c, v in enumerate((ts, module, algo, f"{ms:.2f}")):
                self.table.setItem(i, c, QTableWidgetItem(v))
