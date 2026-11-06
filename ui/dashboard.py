from typing import Callable
import pyqtgraph as pg
from PySide6.QtWidgets import QHBoxLayout, QTableWidgetItem, QVBoxLayout, QWidget
from qfluentwidgets import BodyLabel, PushButton, SubtitleLabel, TableWidget
from services.history_service import get_history
from styles import colors
from ui.components.stat_card import StatCard

MODULE_COUNT = 7   # Task Manager, CPU, Banker's, Memory, Disk, Synchronization, Comparison


def _plot(title: str) -> pg.PlotWidget:
    w = pg.PlotWidget()
    w.setBackground(colors.CARD)
    w.setTitle(title, color=colors.TEXT, size="11pt")
    w.setMinimumHeight(190)
    w.showGrid(y=True, alpha=0.2)
    w.setMouseEnabled(False, False)
    w.hideButtons()
    for ax in ("left", "bottom"):
        w.getAxis(ax).setTextPen(colors.TEXT2)
        w.getAxis(ax).setPen(colors.TEXT2)
    return w


class DashboardPage(QWidget):
    def __init__(self, nav_items: list[tuple[str, Callable[[], None]]], parent=None):
        super().__init__(parent)
        self.setObjectName("dashboard")
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 16, 24, 16)
        root.setSpacing(12)
        root.addWidget(SubtitleLabel("Dashboard"))

        cards = QHBoxLayout()
        self.c_modules = StatCard("Simulation modules", str(MODULE_COUNT))
        self.c_total = StatCard("Simulations run")
        self.c_avg = StatCard("Avg execution time")
        self.c_top = StatCard("Most used algorithm")
        for c in (self.c_modules, self.c_total, self.c_avg, self.c_top):
            cards.addWidget(c)
        root.addLayout(cards)

        nav = QHBoxLayout()
        nav.addWidget(BodyLabel("Quick navigation:"))
        for title, go in nav_items:
            b = PushButton(title)
            b.clicked.connect(go)
            nav.addWidget(b)
        nav.addStretch()
        root.addLayout(nav)

        self.empty = BodyLabel("No simulations yet. Run one from CPU Scheduling and it will appear here.")
        self.empty.setStyleSheet(f"color:{colors.WARNING};")
        root.addWidget(self.empty)

        charts = QHBoxLayout()
        self.p_usage = _plot("Algorithm usage")
        self.p_daily = _plot("Simulations per day")
        self.p_perf = _plot("Execution time (ms), recent runs")
        for p in (self.p_usage, self.p_daily, self.p_perf):
            charts.addWidget(p)
        root.addLayout(charts)

        self.modules_label = BodyLabel("")
        self.modules_label.setStyleSheet(f"color:{colors.TEXT2};")
        root.addWidget(self.modules_label)

        self.table = TableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Time", "Module", "Algorithm", "Exec (ms)"])
        self.table.verticalHeader().hide()
        root.addWidget(self.table, 1)

    def showEvent(self, event):
        self.refresh()          # always show current data when the page is opened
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

        self._bars(self.p_usage, [a for a, _ in usage], [c for _, c in usage], colors.ACCENT)
        daily = h.daily_counts()
        self._bars(self.p_daily, [d[5:] for d, _ in daily], [c for _, c in daily], colors.ACCENT2)
        self.p_perf.clear()
        times = h.exec_times()
        if times:
            self.p_perf.plot(list(range(1, len(times) + 1)), times,
                             pen=pg.mkPen(colors.SUCCESS, width=2),
                             symbol="o", symbolBrush=colors.SUCCESS, symbolSize=6)

        mods = h.module_usage()
        self.modules_label.setText("Module usage: " + ("   ".join(f"{m}: {c}" for m, c in mods) or "-"))
        rows = h.recent()
        self.table.setRowCount(len(rows))
        for i, (ts, module, algo, ms) in enumerate(rows):
            for c, v in enumerate((ts, module, algo, f"{ms:.2f}")):
                self.table.setItem(i, c, QTableWidgetItem(v))