from dataclasses import asdict
import time
from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (QHBoxLayout, QHeaderView, QTableWidgetItem, QVBoxLayout, QWidget)
from qfluentwidgets import (BodyLabel, CardWidget, CheckBox, ComboBox, InfoBar, InfoBarPosition,
                            PrimaryPushButton, PushButton, SubtitleLabel, TableWidget)
from algorithms.cpu_scheduling.engine import ALGORITHMS, simulate
from core.models import CpuResult, Process
from services.history_service import get_history
from services.playback_controller import PlaybackController
from styles import colors
from ui.components.cpu_pipeline import CpuCorePipeline
from ui.components.gantt_chart import GanttChart
from ui.components.matrix_table import TableCellDelegate
from ui.components.scroll_page import make_scrollable
from ui.components.simulation_controls import SimulationControls
from ui.components.spin_box import SpinBox
from ui.components.stat_card import StatCard

SAMPLE = [("P1", 0, 7, 2), ("P2", 2, 4, 1), ("P3", 4, 1, 3), ("P4", 5, 4, 2)]


class CpuSchedulingPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("cpuSchedulingPage")
        self.result: CpuResult | None = None
        self.ctrl = PlaybackController(self)

        root = make_scrollable(self, "cpuScheduling")
        root.addWidget(SubtitleLabel("CPU Scheduling"))

        # --- 1. Process Input & Configuration Card ---
        card = CardWidget()
        cl = QVBoxLayout(card)
        cl.setSpacing(12)
        cl.addWidget(SubtitleLabel("Process Configuration"))

        self.table = TableWidget()
        self.table.setItemDelegate(TableCellDelegate(self.table))
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["PID", "Arrival Time", "Burst Time", "Priority"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().hide()
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(180)
        cl.addWidget(self.table)

        bar = QHBoxLayout()
        self.algo = ComboBox()
        self.algo.addItems(list(ALGORITHMS))

        self.quantum_label = BodyLabel("Quantum:")
        self.quantum = SpinBox()
        self.quantum.setRange(1, 100)
        self.quantum.setValue(2)
        self.quantum.setFixedWidth(115)

        self.preempt = CheckBox("Preemptive")

        add_btn = PushButton("Add process")
        del_btn = PushButton("Remove selected")
        reset_sample_btn = PushButton("Reset sample")
        run_btn = PrimaryPushButton("Run simulation")

        for w in (BodyLabel("Algorithm:"), self.algo, self.quantum_label, self.quantum, self.preempt,
                  add_btn, del_btn, reset_sample_btn):
            bar.addWidget(w)
        bar.addStretch()
        bar.addWidget(run_btn)
        cl.addLayout(bar)
        root.addWidget(card)

        # --- 2. Gantt Chart & Playback Card ---
        vis_card = CardWidget()
        vis_lay = QVBoxLayout(vis_card)
        vis_lay.setSpacing(10)
        vis_lay.addWidget(SubtitleLabel("Execution Timeline & CPU Pipeline"))

        self.gantt = GanttChart()
        vis_lay.addWidget(self.gantt)

        self.pipeline = CpuCorePipeline()
        vis_lay.addWidget(self.pipeline)

        self.queue_label = BodyLabel("Ready queue: -")
        self.queue_label.setStyleSheet(f"font-weight: 500; color: {colors.TEXT};")
        self.status_label = BodyLabel("Press 'Run simulation' to start.")
        self.status_label.setStyleSheet(f"color: {colors.TEXT2};")
        vis_lay.addWidget(self.queue_label)
        vis_lay.addWidget(self.status_label)
        vis_lay.addWidget(SimulationControls(self.ctrl))
        root.addWidget(vis_card)

        # --- 3. Performance Metrics Cards ---
        metric_card = CardWidget()
        metric_lay = QVBoxLayout(metric_card)
        metric_lay.setSpacing(10)
        metric_lay.addWidget(SubtitleLabel("Performance Metrics"))

        stats_row = QHBoxLayout()
        self.stat_wait = StatCard("Avg Waiting Time")
        self.stat_turnaround = StatCard("Avg Turnaround Time")
        self.stat_response = StatCard("Avg Response Time")
        self.stat_util = StatCard("CPU Utilization")
        self.stat_throughput = StatCard("Throughput")

        for sc in (self.stat_wait, self.stat_turnaround, self.stat_response, self.stat_util, self.stat_throughput):
            stats_row.addWidget(sc)
        metric_lay.addLayout(stats_row)
        root.addWidget(metric_card)

        # --- 4. Process Statistics Table Card ---
        res_card = CardWidget()
        res_lay = QVBoxLayout(res_card)
        res_lay.setSpacing(10)
        res_lay.addWidget(SubtitleLabel("Process Execution Details"))

        self.result_table = TableWidget()
        self.result_table.setColumnCount(5)
        self.result_table.setHorizontalHeaderLabels(
            ["PID", "Completion Time", "Turnaround Time", "Waiting Time", "Response Time"])
        self.result_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.result_table.verticalHeader().hide()
        self.result_table.setAlternatingRowColors(True)
        self.result_table.setMinimumHeight(160)
        res_lay.addWidget(self.result_table)
        root.addWidget(res_card)

        root.addStretch()

        # Connect signals
        self.algo.currentTextChanged.connect(self._on_algo_changed)
        add_btn.clicked.connect(self._add_next_process)
        del_btn.clicked.connect(self._remove_selected)
        reset_sample_btn.clicked.connect(self._load_sample_rows)
        run_btn.clicked.connect(self.run)
        self.ctrl.step_changed.connect(self._show_step)

        # Initial state
        self._load_sample_rows()
        self._on_algo_changed(self.algo.currentText())

    # ---- algorithm dynamic controls ----
    def _on_algo_changed(self, algo_name: str) -> None:
        is_rr = (algo_name == "RR")
        is_priority = (algo_name == "Priority")

        self.quantum_label.setVisible(is_rr)
        self.quantum.setVisible(is_rr)
        self.preempt.setVisible(is_priority)

        self._reset_simulation()

    def _reset_simulation(self) -> None:
        self.result = None
        self.ctrl.reset()
        self.gantt.set_result(None)
        self.pipeline.clear()
        self.queue_label.setText("Ready queue: -")
        self.status_label.setText("Press 'Run simulation' to start.")
        self.status_label.setStyleSheet(f"color: {colors.TEXT2};")
        for sc in (self.stat_wait, self.stat_turnaround, self.stat_response, self.stat_util, self.stat_throughput):
            sc.set_value("-")
        self.result_table.setRowCount(0)

    # ---- table helpers ----
    def _load_sample_rows(self) -> None:
        self.table.setRowCount(0)
        for row in SAMPLE:
            self._add_row(*row)
        self._reset_simulation()

    def _add_row(self, pid, arrival, burst, priority):
        r = self.table.rowCount()
        self.table.insertRow(r)
        for c, v in enumerate((pid, arrival, burst, priority)):
            item = QTableWidgetItem(str(v))
            item.setTextAlignment(Qt.AlignCenter)
            item.setForeground(QBrush(QColor(colors.TEXT)))
            self.table.setItem(r, c, item)

    def _add_next_process(self):
        existing_nums = []
        for r in range(self.table.rowCount()):
            item = self.table.item(r, 0)
            t = item.text().strip() if item else ""
            if t.startswith("P") and t[1:].isdigit():
                existing_nums.append(int(t[1:]))
        next_id = max(existing_nums, default=0) + 1
        self._add_row(f"P{next_id}", 0, 1, 0)

    def _remove_selected(self):
        selected_rows = sorted({i.row() for i in self.table.selectedItems()}, reverse=True)
        if not selected_rows:
            # If nothing selected, remove the last row if exists
            if self.table.rowCount() > 0:
                self.table.removeRow(self.table.rowCount() - 1)
        else:
            for r in selected_rows:
                self.table.removeRow(r)
        self._reset_simulation()

    def _read_processes(self) -> list[Process]:
        procs = []
        for r in range(self.table.rowCount()):
            cells = [(self.table.item(r, c).text() if self.table.item(r, c) else "").strip()
                     for c in range(4)]
            try:
                procs.append(Process(cells[0], int(cells[1]), int(cells[2]), int(cells[3] or 0)))
            except (ValueError, IndexError):
                raise ValueError(f"Row {r + 1}: arrival, burst and priority must be whole numbers.")
        return procs

    # ---- run / display ----
    def run(self):
        try:
            procs = self._read_processes()
            t0 = time.perf_counter()
            self.result = simulate(procs, self.algo.currentText(),
                                   quantum=self.quantum.value(),
                                   preemptive=self.preempt.isChecked())
            ms = (time.perf_counter() - t0) * 1000
        except ValueError as e:
            InfoBar.error("Invalid input", str(e), duration=4000,
                          position=InfoBarPosition.TOP, parent=self.window())
            return

        res = self.result
        get_history().record(
            "CPU Scheduling", res.algorithm,
            {"processes": [asdict(p) for p in procs], "quantum": self.quantum.value(),
             "preemptive": self.preempt.isChecked()},
            res.metrics, ms)

        self.gantt.set_result(res)
        self.pipeline.set_colors(self.gantt._colors)
        self.ctrl.load(len(res.steps))
        m = res.metrics

        self.stat_wait.set_value(f"{m['avg_waiting']:.2f}")
        self.stat_turnaround.set_value(f"{m['avg_turnaround']:.2f}")
        self.stat_response.set_value(f"{m['avg_response']:.2f}")
        self.stat_util.set_value(f"{m['cpu_utilization']:.1f}%")
        self.stat_throughput.set_value(f"{m['throughput']:.3f}/u")

        self.result_table.setRowCount(len(res.stats))
        for i, s in enumerate(res.stats):
            for c, v in enumerate((s.pid, s.completion, s.turnaround, s.waiting, s.response)):
                item = QTableWidgetItem(str(v))
                item.setTextAlignment(Qt.AlignCenter)
                item.setForeground(QBrush(QColor(colors.TEXT)))
                self.result_table.setItem(i, c, item)

        self._show_step(0)

    def _show_step(self, i: int):
        if not self.result or not self.result.steps:
            return
        step = self.result.steps[i]
        self.gantt.set_step(i)
        self.pipeline.set_step(step)
        self.queue_label.setText("Ready queue: " + (" → ".join(step.ready_queue) or "(empty)"))
        run = step.running or "CPU idle"
        sw = "  (context switch)" if step.context_switch else ""
        done = ", ".join(step.completed) or "none"
        self.status_label.setText(f"t = {step.time}   Running: {run}{sw}   Completed: {done}")

        # Highlight running process row in result table
        running_pid = step.running
        for r in range(self.result_table.rowCount()):
            item = self.result_table.item(r, 0)
            is_running = (item is not None and item.text() == running_pid)
            brush = QBrush(QColor(139, 92, 246, 160)) if is_running else QBrush()
            for c in range(self.result_table.columnCount()):
                cell = self.result_table.item(r, c)
                if cell:
                    cell.setBackground(brush)
