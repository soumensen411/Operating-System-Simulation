"""Algorithm Comparison Page:
Side-by-side benchmarking of CPU scheduling, Page replacement,
and Disk scheduling algorithms with comparative metrics and visual bar charts.
"""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import (
    BodyLabel,
    CardWidget,
    ComboBox,
    InfoBar,
    InfoBarPosition,
    LineEdit,
    Pivot,
    PrimaryPushButton,
    PushButton,
    SubtitleLabel,
    TableWidget,
)

from algorithms.cpu_scheduling.engine import simulate as simulate_cpu
from algorithms.disk import ALGORITHMS as DISK_ALGOS, simulate_disk
from algorithms.memory.page_replacement import ALGORITHMS as PAGE_ALGOS, simulate_pages
from core.models import Process
from styles import colors
from ui.components.spin_box import SpinBox
from ui.components.stat_card import StatCard


class ComparisonBarChart(QWidget):
    """Custom high-contrast bar chart rendered with solid styling."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(240)
        self.data: list[tuple[str, float, str]] = []  # (label, value, color)
        self.metric_name: str = "Metric"

    def set_data(self, data: list[tuple[str, float, str]], metric_name: str):
        self.data = data
        self.metric_name = metric_name
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        w, h = self.width(), self.height()
        p.fillRect(self.rect(), QColor(colors.PANEL))

        if not self.data:
            p.setPen(QColor(colors.TEXT3))
            p.setFont(QFont("Segoe UI", 11))
            p.drawText(self.rect(), Qt.AlignCenter, "No comparison data available.")
            return

        pad_left, pad_right = 60, 30
        pad_top, pad_bottom = 35, 45
        chart_w = w - pad_left - pad_right
        chart_h = h - pad_top - pad_bottom

        # Chart Title
        p.setPen(QColor(colors.TEXT2))
        p.setFont(QFont("Segoe UI", 10, QFont.Bold))
        p.drawText(pad_left, 22, f"Comparative Benchmark: {self.metric_name} (Lower is better)")

        # Find max value for scaling
        max_val = max(v for _, v, _ in self.data)
        if max_val <= 0:
            max_val = 1.0

        n = len(self.data)
        bar_gap = 14
        bar_w = min(60.0, (chart_w - (n - 1) * bar_gap) / n)
        total_bars_w = n * bar_w + (n - 1) * bar_gap
        start_x = pad_left + (chart_w - total_bars_w) / 2

        # Draw baseline
        p.setPen(QPen(QColor(colors.LINE), 1.5))
        p.drawLine(pad_left - 10, h - pad_bottom, w - pad_right + 10, h - pad_bottom)

        font_label = QFont("Segoe UI", 9)
        font_val = QFont("Cascadia Mono", 9, QFont.Bold)

        for i, (label, val, bar_color) in enumerate(self.data):
            bx = start_x + i * (bar_w + bar_gap)
            bh = (val / max_val) * (chart_h - 20)
            by = (h - pad_bottom) - bh

            # Bar fill
            bar_rect = QRectF(bx, by, bar_w, bh)
            p.setPen(QPen(QColor(bar_color).lighter(120), 1))
            p.setBrush(QColor(bar_color))
            p.drawRoundedRect(bar_rect, 4, 4)

            # Value text on top
            p.setPen(QColor(colors.TEXT))
            p.setFont(font_val)
            val_str = f"{val:.1f}" if isinstance(val, float) else str(val)
            p.drawText(QRectF(bx - 10, by - 20, bar_w + 20, 18), Qt.AlignCenter, val_str)

            # Label under baseline
            p.setPen(QColor(colors.TEXT2))
            p.setFont(font_label)
            p.drawText(QRectF(bx - 15, h - pad_bottom + 6, bar_w + 30, 24), Qt.AlignCenter, label)


class AlgorithmComparisonPage(QWidget):
    """Complete OS Algorithm Comparison & Benchmarking Interface."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("algorithm_comparison")
        self._init_ui()
        self._run_cpu_comparison()

    def _init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 24)
        root.setSpacing(16)

        # Header
        header = QVBoxLayout()
        header.setSpacing(4)
        title = SubtitleLabel("Algorithm Performance Comparison")
        title.setStyleSheet(f"font-size: 20px; font-weight: bold; color: {colors.TEXT};")
        subtitle = BodyLabel(
            "Benchmark and compare OS algorithms side-by-side under identical workloads "
            "with quantitative metrics, best-performer analysis, and visual charts."
        )
        subtitle.setStyleSheet(f"color: {colors.TEXT2};")
        header.addWidget(title)
        header.addWidget(subtitle)
        root.addLayout(header)

        # Mode Pivot selector
        self.pivot = Pivot(self)
        self.pivot.addItem("cpu", "CPU Scheduling Benchmark", lambda: self._switch_benchmark(0))
        self.pivot.addItem("page", "Page Replacement Benchmark", lambda: self._switch_benchmark(1))
        self.pivot.addItem("disk", "Disk Scheduling Benchmark", lambda: self._switch_benchmark(2))
        self.pivot.setCurrentItem("cpu")
        root.addWidget(self.pivot)

        # KPI highlight cards
        self.stats_lay = QHBoxLayout()
        self.stats_lay.setSpacing(12)
        self.stat_best = StatCard("TOP PERFORMER", "-", "Lowest waiting time", color=colors.GOLDEN)
        self.stat_min_val = StatCard("OPTIMAL SCORE", "-", "Average Waiting", color=colors.SUCCESS)
        self.stat_spread = StatCard("LATENCY SPREAD", "-", "Max - Min gap", color=colors.TEXT2)
        self.stats_lay.addWidget(self.stat_best)
        self.stats_lay.addWidget(self.stat_min_val)
        self.stats_lay.addWidget(self.stat_spread)
        root.addLayout(self.stats_lay)

        # Workload Input Card
        self.input_card = CardWidget()
        self.input_card.setStyleSheet(f"background: {colors.PANEL}; border: 1px solid {colors.LINE}; border-radius: 8px;")
        self.input_lay = QHBoxLayout(self.input_card)
        self.input_lay.setContentsMargins(16, 12, 16, 12)
        self.input_lay.setSpacing(12)

        self.lbl_workload = BodyLabel("Workload Input:")
        self.lbl_workload.setStyleSheet(f"color: {colors.TEXT};")
        self.input_workload = LineEdit()
        self.input_workload.setStyleSheet(f"background: {colors.INSET}; color: {colors.TEXT}; font-family: 'Cascadia Mono';")
        self.input_workload.setText("P1:0:8:3, P2:1:4:1, P3:2:9:4, P4:3:5:2")
        self.input_workload.setPlaceholderText("Format: PID:Arrival:Burst:Priority, ...")

        self.btn_run = PrimaryPushButton("Run Benchmark")
        self.btn_run.clicked.connect(self._on_run_clicked)

        self.btn_sample = PushButton("Load Sample")
        self.btn_sample.clicked.connect(self._load_sample_workload)

        self.input_lay.addWidget(self.lbl_workload)
        self.input_lay.addWidget(self.input_workload, 1)
        self.input_lay.addWidget(self.btn_run)
        self.input_lay.addWidget(self.btn_sample)
        root.addWidget(self.input_card)

        # Main Comparison Visualizer Card (Bar chart)
        chart_card = CardWidget()
        chart_card.setStyleSheet(f"background: {colors.PANEL}; border: 1px solid {colors.LINE}; border-radius: 8px;")
        chart_lay = QVBoxLayout(chart_card)
        chart_lay.setContentsMargins(16, 14, 16, 16)
        chart_lay.setSpacing(10)

        self.chart = ComparisonBarChart()
        chart_lay.addWidget(self.chart)
        root.addWidget(chart_card)

        # Detailed Metrics Comparison Table
        table_card = CardWidget()
        table_card.setStyleSheet(f"background: {colors.PANEL}; border: 1px solid {colors.LINE}; border-radius: 8px;")
        t_lay = QVBoxLayout(table_card)
        t_lay.setContentsMargins(16, 14, 16, 16)
        t_lay.setSpacing(10)

        tbl_title = BodyLabel("Comprehensive Side-by-Side Evaluation Matrix")
        tbl_title.setStyleSheet(f"font-size: 13px; font-weight: bold; color: {colors.TEXT};")
        t_lay.addWidget(tbl_title)

        self.table = TableWidget()
        self.table.setStyleSheet(
            f"QTableWidget {{ background: {colors.INSET}; gridline-color: {colors.LINE}; border: none; font-family: 'Cascadia Mono'; font-size: 12px; }}"
            f"QHeaderView::section {{ background: {colors.PANEL}; color: {colors.TEXT2}; font-weight: bold; padding: 6px; border: 1px solid {colors.LINE}; }}"
        )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        t_lay.addWidget(self.table)
        root.addWidget(table_card)

        self._current_mode = 0  # 0: CPU, 1: Page, 2: Disk

    def _switch_benchmark(self, mode: int):
        self._current_mode = mode
        if mode == 0:
            self.lbl_workload.setText("Processes (PID:Arrival:Burst:Priority):")
            self.input_workload.setText("P1:0:8:3, P2:1:4:1, P3:2:9:4, P4:3:5:2")
            self._run_cpu_comparison()
        elif mode == 1:
            self.lbl_workload.setText("Page Reference String (Frames=3):")
            self.input_workload.setText("7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1")
            self._run_page_comparison()
        else:
            self.lbl_workload.setText("Disk Request Tracks (Head=53):")
            self.input_workload.setText("98, 183, 37, 122, 14, 124, 65, 67")
            self._run_disk_comparison()

    def _load_sample_workload(self):
        if self._current_mode == 0:
            self.input_workload.setText("P1:0:5:2, P2:1:3:1, P3:2:8:4, P4:3:6:3")
            self._run_cpu_comparison()
        elif self._current_mode == 1:
            self.input_workload.setText("1, 2, 3, 4, 2, 1, 5, 6, 2, 1, 2, 3, 7, 6, 3, 2, 1, 2, 3, 6")
            self._run_page_comparison()
        else:
            self.input_workload.setText("82, 170, 43, 140, 24, 16, 190")
            self._run_disk_comparison()

    def _on_run_clicked(self):
        if self._current_mode == 0:
            self._run_cpu_comparison()
        elif self._current_mode == 1:
            self._run_page_comparison()
        else:
            self._run_disk_comparison()

    def _run_cpu_comparison(self):
        raw = self.input_workload.text().strip()
        procs: list[Process] = []
        try:
            for item in raw.split(","):
                parts = [p.strip() for p in item.split(":")]
                if len(parts) >= 3:
                    pid = parts[0]
                    arr = int(parts[1])
                    bst = int(parts[2])
                    prio = int(parts[3]) if len(parts) > 3 else 0
                    procs.append(Process(pid, arr, bst, prio))
            if not procs:
                raise ValueError("No valid processes specified.")
        except Exception as e:
            InfoBar.error("Input Parse Error", str(e), parent=self, position=InfoBarPosition.TOP)
            return

        algos = ["FCFS", "SJF", "SRTF", "RR", "Priority"]
        results = []
        chart_bars = []
        palette = [colors.GOLDEN, colors.SUCCESS, "#4A90E2", "#9B51E0", "#E2574A"]

        for i, algo in enumerate(algos):
            try:
                res = simulate_cpu(procs, algo, quantum=2)
                results.append((algo, res))
                chart_bars.append((algo, res.metrics["avg_waiting"], palette[i % len(palette)]))
            except Exception:
                pass

        if not results:
            return

        # Update stats
        best_algo, best_res = min(results, key=lambda x: x[1].metrics["avg_waiting"])
        worst_algo, worst_res = max(results, key=lambda x: x[1].metrics["avg_waiting"])
        min_wt = best_res.metrics["avg_waiting"]
        spread = worst_res.metrics["avg_waiting"] - min_wt

        self.stat_best.set_value(best_algo)
        self.stat_best.set_subtext("Lowest waiting time")
        self.stat_min_val.set_value(f"{min_wt:.2f} ms")
        self.stat_min_val.set_subtext("Average Waiting Time")
        self.stat_spread.set_value(f"{spread:.2f} ms")
        self.stat_spread.set_subtext("Worst vs Best delta")

        self.chart.set_data(chart_bars, "Average Waiting Time (ms)")

        # Populate table
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "Algorithm", "Avg Waiting", "Avg Turnaround", "Avg Response", "Context Switches", "CPU Util %"
        ])
        self.table.setRowCount(len(results))
        for r, (algo, res) in enumerate(results):
            m = res.metrics
            is_best = (algo == best_algo)

            item_algo = QTableWidgetItem(f"★ {algo}" if is_best else algo)
            item_algo.setForeground(QColor(colors.GOLDEN if is_best else colors.TEXT))
            self.table.setItem(r, 0, item_algo)

            item_wt = QTableWidgetItem(f"{m['avg_waiting']:.2f} ms")
            if is_best:
                item_wt.setForeground(QColor(colors.SUCCESS))
            self.table.setItem(r, 1, item_wt)

            self.table.setItem(r, 2, QTableWidgetItem(f"{m['avg_turnaround']:.2f} ms"))
            self.table.setItem(r, 3, QTableWidgetItem(f"{m['avg_response']:.2f} ms"))
            self.table.setItem(r, 4, QTableWidgetItem(str(len(res.steps))))
            self.table.setItem(r, 5, QTableWidgetItem(f"{m['cpu_utilization']:.1f}%"))

    def _run_page_comparison(self):
        raw = self.input_workload.text().strip()
        try:
            refs = [int(x.strip()) for x in raw.split(",") if x.strip()]
            if not refs:
                raise ValueError("Empty reference string.")
        except Exception as e:
            InfoBar.error("Input Parse Error", str(e), parent=self, position=InfoBarPosition.TOP)
            return

        algos = ["FIFO", "LRU", "Optimal"]
        results = []
        chart_bars = []
        palette = [colors.GOLDEN, colors.SUCCESS, "#4A90E2"]

        for i, algo in enumerate(algos):
            try:
                res = simulate_pages(refs, frames=3, algo=algo)
                results.append((algo, res))
                chart_bars.append((algo, float(res.faults), palette[i % len(palette)]))
            except Exception:
                pass

        if not results:
            return

        best_algo, best_res = min(results, key=lambda x: x[1].faults)
        worst_algo, worst_res = max(results, key=lambda x: x[1].faults)
        spread = worst_res.faults - best_res.faults

        self.stat_best.set_value(best_algo)
        self.stat_best.set_subtext("Fewest page faults")
        self.stat_min_val.set_value(f"{best_res.faults} Faults")
        self.stat_min_val.set_subtext(f"{best_res.hit_ratio:.1f}% Hit Ratio")
        self.stat_spread.set_value(f"{spread} Faults")
        self.stat_spread.set_subtext("Fault reduction spread")

        self.chart.set_data(chart_bars, "Total Page Faults")

        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels([
            "Algorithm", "Page Faults", "Page Hits", "Hit Ratio %", "Fault Ratio %"
        ])
        self.table.setRowCount(len(results))
        for r, (algo, res) in enumerate(results):
            is_best = (algo == best_algo)
            item_algo = QTableWidgetItem(f"★ {algo}" if is_best else algo)
            item_algo.setForeground(QColor(colors.GOLDEN if is_best else colors.TEXT))
            self.table.setItem(r, 0, item_algo)

            item_f = QTableWidgetItem(str(res.faults))
            if is_best:
                item_f.setForeground(QColor(colors.SUCCESS))
            self.table.setItem(r, 1, item_f)

            self.table.setItem(r, 2, QTableWidgetItem(str(res.hits)))
            self.table.setItem(r, 3, QTableWidgetItem(f"{res.hit_ratio:.1f}%"))
            self.table.setItem(r, 4, QTableWidgetItem(f"{res.fault_ratio:.1f}%"))

    def _run_disk_comparison(self):
        raw = self.input_workload.text().strip()
        try:
            reqs = [int(x.strip()) for x in raw.split(",") if x.strip()]
            if not reqs:
                raise ValueError("Empty disk requests.")
        except Exception as e:
            InfoBar.error("Input Parse Error", str(e), parent=self, position=InfoBarPosition.TOP)
            return

        algos = list(DISK_ALGOS)
        results = []
        chart_bars = []
        palette = [colors.GOLDEN, colors.SUCCESS, "#4A90E2", "#9B51E0", "#E2574A"]

        for i, algo in enumerate(algos):
            try:
                res = simulate_disk(reqs, head=53, algorithm=algo, disk_size=200)
                results.append((algo, res))
                chart_bars.append((algo, float(res.total_seek), palette[i % len(palette)]))
            except Exception:
                pass

        if not results:
            return

        best_algo, best_res = min(results, key=lambda x: x[1].total_seek)
        worst_algo, worst_res = max(results, key=lambda x: x[1].total_seek)
        spread = worst_res.total_seek - best_res.total_seek

        self.stat_best.set_value(best_algo)
        self.stat_best.set_subtext("Lowest seek distance")
        self.stat_min_val.set_value(f"{best_res.total_seek} Tracks")
        self.stat_min_val.set_subtext(f"Avg: {best_res.avg_seek:.1f} cyl")
        self.stat_spread.set_value(f"{spread} Tracks")
        self.stat_spread.set_subtext("Head travel saved")

        self.chart.set_data(chart_bars, "Total Head Seek Distance (Tracks)")

        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels([
            "Algorithm", "Total Seek Distance", "Avg Seek / Request", "Head Traversal Path"
        ])
        self.table.setRowCount(len(results))
        for r, (algo, res) in enumerate(results):
            is_best = (algo == best_algo)
            item_algo = QTableWidgetItem(f"★ {algo}" if is_best else algo)
            item_algo.setForeground(QColor(colors.GOLDEN if is_best else colors.TEXT))
            self.table.setItem(r, 0, item_algo)

            item_s = QTableWidgetItem(f"{res.total_seek} cyl")
            if is_best:
                item_s.setForeground(QColor(colors.SUCCESS))
            self.table.setItem(r, 1, item_s)

            self.table.setItem(r, 2, QTableWidgetItem(f"{res.avg_seek:.1f} cyl"))
            seq_str = " -> ".join(map(str, res.sequence[:8])) + ("..." if len(res.sequence) > 8 else "")
            self.table.setItem(r, 3, QTableWidgetItem(seq_str))
