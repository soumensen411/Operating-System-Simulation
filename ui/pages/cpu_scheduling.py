"""CPU scheduling page: process rail on the left, schedule stage on the right."""
from __future__ import annotations

import time
from dataclasses import asdict

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QVBoxLayout, QWidget
from qfluentwidgets import InfoBar, InfoBarPosition

from algorithms.cpu_scheduling.engine import ALGORITHMS, simulate
from core.models import CpuResult, Process
from services.history_service import get_history
from services.playback_controller import PlaybackController
from ui.components.algorithm_list import AlgorithmList
from ui.components.page_shell import PageShell
from ui.components.spin_field import SpinField
from ui.components.stage_strip import StageStrip
from ui.components.timeline_chart import TimelineChart
from ui.components.transport_bar import TransportBar
from ui.components.widgets import (
    Figure,
    FigureGrid,
    button,
    divider,
    fit_table,
    label,
    make_table,
    panel,
    table_item,
)

SAMPLE = [("P1", 0, 7, 2), ("P2", 2, 4, 1), ("P3", 4, 1, 3), ("P4", 5, 4, 2)]
MAX_INPUT_ROWS = 8
RAIL_W = 288


class CpuSchedulingPage(PageShell):
    def __init__(self, parent=None):
        super().__init__("cpuSchedulingPage", "CPU scheduling",
                         "Compare how each policy orders the same processes", parent=parent)
        self.result: CpuResult | None = None
        self.ctrl = PlaybackController(self)

        body = QHBoxLayout()
        body.setSpacing(16)
        body.addWidget(self._build_rail(), 0, Qt.AlignTop)
        body.addLayout(self._build_stage(), 1)
        self.content.addLayout(body)
        self.content.addStretch()

        self.algo.currentTextChanged.connect(self._on_algo_changed)
        self.add_btn.clicked.connect(self._add_next_process)
        self.del_btn.clicked.connect(self._remove_selected)
        self.reset_btn.clicked.connect(self._load_sample_rows)
        self.run_btn.clicked.connect(self.run)
        self.ctrl.step_changed.connect(self._show_step)

        self._load_sample_rows()
        self._on_algo_changed(self.algo.currentText())

    # ---- layout ----
    def _build_rail(self):
        rail, lay = panel()
        rail.setFixedWidth(RAIL_W)
        lay.setSpacing(8)

        lay.addWidget(label("Algorithm", "sectionTitle"))
        self.algo = AlgorithmList(ALGORITHMS)
        lay.addWidget(self.algo)

        lay.addSpacing(8)
        self.quantum_row = QWidget()
        qrow = QHBoxLayout(self.quantum_row)
        qrow.setContentsMargins(0, 0, 0, 0)
        qrow.addWidget(label("Time quantum", "caption"))
        qrow.addStretch()
        self.quantum = SpinField(1, 100, 2)
        qrow.addWidget(self.quantum)
        lay.addWidget(self.quantum_row)
        self.preempt = QCheckBox("Preemptive")
        lay.addWidget(self.preempt)

        lay.addSpacing(8)
        lay.addWidget(label("Processes", "sectionTitle"))
        self.table = make_table(["PID", "Arrival", "Burst", "Priority"],
                                [Qt.AlignCenter] * 4, editable=True)
        lay.addWidget(self.table)
        btns = QHBoxLayout()
        btns.setSpacing(8)
        self.add_btn, self.del_btn = button("Add"), button("Remove")
        self.reset_btn = button("Reset")
        for b in (self.add_btn, self.del_btn, self.reset_btn):
            btns.addWidget(b)
        lay.addLayout(btns)

        lay.addSpacing(8)
        self.run_btn = button("Run simulation", "primary", 40)
        lay.addWidget(self.run_btn)
        return rail

    def _build_stage(self) -> QVBoxLayout:
        stage = QVBoxLayout()
        stage.setSpacing(16)

        self.strip = StageStrip()
        stage.addWidget(self.strip)

        tl, tl_lay = panel()
        tl_lay.addWidget(label("Schedule", "sectionTitle"))
        self.timeline = TimelineChart()
        tl_lay.addWidget(self.timeline)
        tl_lay.addWidget(label("Solid blocks run on the CPU, dashed lines wait in the queue, "
                               "rings mark arrival", "caption"))
        tl_lay.addWidget(divider())
        self.transport = TransportBar(self.ctrl)
        tl_lay.addWidget(self.transport)
        stage.addWidget(tl)

        fig_panel, fig_lay = panel()
        self.fig = {k: Figure(text) for k, text in (
            ("avg_waiting", "Average waiting"), ("avg_turnaround", "Average turnaround"),
            ("avg_response", "Average response"), ("cpu_utilization", "CPU utilization"),
            ("throughput", "Throughput"))}
        fig_lay.addWidget(FigureGrid(list(self.fig.values())))
        stage.addWidget(fig_panel)

        res_panel, res_lay = panel()
        res_lay.addWidget(label("Per-process results", "sectionTitle"))
        self.result_table = make_table(
            ["Process", "Completion", "Turnaround", "Waiting", "Response"],
            [Qt.AlignLeft] + [Qt.AlignRight] * 4)
        res_lay.addWidget(self.result_table)
        stage.addWidget(res_panel)
        return stage

    # ---- algorithm dynamic controls ----
    def _on_algo_changed(self, algo_name: str) -> None:
        is_rr, is_priority = algo_name == "RR", algo_name == "Priority"
        self.quantum_row.setVisible(is_rr)
        self.quantum.setVisible(is_rr)
        self.preempt.setVisible(is_priority)
        self._reset_simulation()

    def _reset_simulation(self) -> None:
        self.result = None
        self.ctrl.reset()
        self.timeline.set_result(None)
        self.strip.set_step(None)
        self.transport.set_total(0)
        for f in self.fig.values():
            f.set("-")
        self.result_table.setRowCount(0)
        fit_table(self.result_table)

    # ---- table helpers ----
    def _load_sample_rows(self) -> None:
        self.table.setRowCount(0)
        for row in SAMPLE:
            self._add_row(*row)
        self._reset_simulation()

    def _add_row(self, pid, arrival, burst, priority) -> None:
        r = self.table.rowCount()
        self.table.insertRow(r)
        for c, v in enumerate((pid, arrival, burst, priority)):
            self.table.setItem(r, c, table_item(v, Qt.AlignCenter))
        fit_table(self.table, MAX_INPUT_ROWS)

    def _add_next_process(self) -> None:
        nums = []
        for r in range(self.table.rowCount()):
            item = self.table.item(r, 0)
            t = item.text().strip() if item else ""
            if t.startswith("P") and t[1:].isdigit():
                nums.append(int(t[1:]))
        self._add_row(f"P{max(nums, default=0) + 1}", 0, 1, 0)
        self.table.scrollToBottom()

    def _remove_selected(self) -> None:
        rows = sorted({i.row() for i in self.table.selectedItems()}, reverse=True)
        if not rows and self.table.rowCount() > 0:
            rows = [self.table.rowCount() - 1]
        for r in rows:
            self.table.removeRow(r)
        fit_table(self.table, MAX_INPUT_ROWS)
        self._reset_simulation()

    def _read_processes(self) -> list[Process]:
        procs = []
        for r in range(self.table.rowCount()):
            cells = [(self.table.item(r, c).text() if self.table.item(r, c) else "").strip()
                     for c in range(4)]
            try:
                procs.append(Process(cells[0], int(cells[1]), int(cells[2]), int(cells[3] or 0)))
            except (ValueError, IndexError):
                raise ValueError(
                    f"Row {r + 1}: arrival, burst and priority must be whole numbers")
        return procs

    # ---- run / display ----
    def run(self) -> None:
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
             "preemptive": self.preempt.isChecked()}, res.metrics, ms)

        self.timeline.set_result(res)
        self.transport.set_total(len(res.steps))
        self.ctrl.load(len(res.steps))
        m = res.metrics
        self.fig["avg_waiting"].set(f"{m['avg_waiting']:.2f}", "units")
        self.fig["avg_turnaround"].set(f"{m['avg_turnaround']:.2f}", "units")
        self.fig["avg_response"].set(f"{m['avg_response']:.2f}", "units")
        self.fig["cpu_utilization"].set(f"{m['cpu_utilization']:.1f}", "%")
        self.fig["throughput"].set(f"{m['throughput']:.3f}", "per unit")

        self.result_table.setRowCount(len(res.stats))
        for i, s in enumerate(res.stats):
            for c, v in enumerate((s.pid, s.completion, s.turnaround, s.waiting, s.response)):
                align = Qt.AlignLeft if c == 0 else Qt.AlignRight
                self.result_table.setItem(i, c, table_item(v, align))
        fit_table(self.result_table)
        self._show_step(0)

    def _show_step(self, i: int) -> None:
        if not self.result or not self.result.steps:
            return
        step = self.result.steps[i]
        self.timeline.set_step(i)
        self.strip.set_step(step)
        tint = QBrush(QColor(242, 163, 58, 36))
        for r in range(self.result_table.rowCount()):
            item = self.result_table.item(r, 0)
            running = item is not None and item.text() == step.running
            for c in range(self.result_table.columnCount()):
                cell = self.result_table.item(r, c)
                if cell:
                    cell.setBackground(tint if running else QBrush())

