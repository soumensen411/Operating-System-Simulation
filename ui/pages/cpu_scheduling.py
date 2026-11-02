from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QHBoxLayout, QTableWidgetItem, QVBoxLayout, QWidget)
from qfluentwidgets import (BodyLabel, CardWidget, ComboBox, InfoBar, InfoBarPosition,
                            PrimaryPushButton, PushButton, SpinBox, SubtitleLabel, TableWidget,
                            CheckBox)
from algorithms.cpu_scheduling.engine import ALGORITHMS, simulate
from core.models import CpuResult, Process
from services.playback_controller import PlaybackController
from styles import colors
from ui.components.gantt_chart import GanttChart
from ui.components.simulation_controls import SimulationControls
import time
from dataclasses import asdict
from services.history_service import get_history

SAMPLE = [("P1", 0, 7, 2), ("P2", 2, 4, 1), ("P3", 4, 1, 3), ("P4", 5, 4, 2)]


class CpuSchedulingPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("cpuSchedulingPage")
        self.result: CpuResult | None = None
        self.ctrl = PlaybackController(self)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 16, 24, 16)
        root.setSpacing(12)
        root.addWidget(SubtitleLabel("CPU Scheduling"))

        # --- input card ---
        card = CardWidget()
        cl = QVBoxLayout(card)
        self.table = TableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["PID", "Arrival", "Burst", "Priority"])
        self.table.verticalHeader().hide()
        self.table.setMinimumHeight(170)
        for row in SAMPLE:
            self._add_row(*row)
        cl.addWidget(self.table)

        bar = QHBoxLayout()
        self.algo = ComboBox()
        self.algo.addItems(["FCFS", "SJF", "SRTF", "Priority", "RR"])
        self.quantum = SpinBox()
        self.quantum.setRange(1, 100)
        self.quantum.setValue(2)
        self.preempt = CheckBox("Preemptive (Priority)")
        add_btn, del_btn = PushButton("Add process"), PushButton("Remove selected")
        run_btn = PrimaryPushButton("Run simulation")
        for w in (self.algo, BodyLabel("Quantum"), self.quantum, self.preempt, add_btn, del_btn):
            bar.addWidget(w)
        bar.addStretch()
        bar.addWidget(run_btn)
        cl.addLayout(bar)
        root.addWidget(card)

        # --- visualization ---
        self.gantt = GanttChart()
        root.addWidget(self.gantt)
        self.queue_label = BodyLabel("Ready queue: -")
        self.status_label = BodyLabel("")
        root.addWidget(self.queue_label)
        root.addWidget(self.status_label)
        root.addWidget(SimulationControls(self.ctrl))
        self.metrics_label = BodyLabel("")
        self.metrics_label.setStyleSheet(f"color:{colors.TEXT2};")
        root.addWidget(self.metrics_label)
        self.result_table = TableWidget()
        self.result_table.setColumnCount(5)
        self.result_table.setHorizontalHeaderLabels(
            ["PID", "Completion", "Turnaround", "Waiting", "Response"])
        self.result_table.verticalHeader().hide()
        root.addWidget(self.result_table, 1)

        add_btn.clicked.connect(lambda: self._add_row(f"P{self.table.rowCount() + 1}", 0, 1, 0))
        del_btn.clicked.connect(self._remove_selected)
        run_btn.clicked.connect(self.run)
        self.ctrl.step_changed.connect(self._show_step)

    # ---- table helpers ----
    def _add_row(self, pid, arrival, burst, priority):
        r = self.table.rowCount()
        self.table.insertRow(r)
        for c, v in enumerate((pid, arrival, burst, priority)):
            self.table.setItem(r, c, QTableWidgetItem(str(v)))

    def _remove_selected(self):
        for r in sorted({i.row() for i in self.table.selectedItems()}, reverse=True):
            self.table.removeRow(r)

    def _read_processes(self) -> list[Process]:
        procs = []
        for r in range(self.table.rowCount()):
            cells = [(self.table.item(r, c).text() if self.table.item(r, c) else "").strip()
                     for c in range(4)]
            try:
                procs.append(Process(cells[0], int(cells[1]), int(cells[2]), int(cells[3] or 0)))
            except ValueError:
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
        self.ctrl.load(len(res.steps))
        m = res.metrics
        self.metrics_label.setText(
            f"Avg waiting {m['avg_waiting']:.2f}   Avg turnaround {m['avg_turnaround']:.2f}   "
            f"Avg response {m['avg_response']:.2f}   CPU utilization {m['cpu_utilization']:.1f}%   "
            f"Throughput {m['throughput']:.3f}/unit")
        self.result_table.setRowCount(len(res.stats))
        for i, s in enumerate(res.stats):
            for c, v in enumerate((s.pid, s.completion, s.turnaround, s.waiting, s.response)):
                self.result_table.setItem(i, c, QTableWidgetItem(str(v)))
        self._show_step(0)
    def _show_step(self, i: int):
        if not self.result:
            return
        step = self.result.steps[i]
        self.gantt.set_step(i)
        self.queue_label.setText("Ready queue: " + (" → ".join(step.ready_queue) or "(empty)"))
        run = step.running or "CPU idle"
        sw = "  (context switch)" if step.context_switch else ""
        done = ", ".join(step.completed) or "none"
        self.status_label.setText(f"t = {step.time}   Running: {run}{sw}   Completed: {done}")