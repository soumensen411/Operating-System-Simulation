import time
from dataclasses import asdict

from PySide6.QtCore import QEasingCurve, QTimer, QVariantAnimation
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import (
    BodyLabel,
    CaptionLabel,
    CardWidget,
    CheckBox,
    ComboBox,
    InfoBar,
    InfoBarPosition,
    PrimaryPushButton,
    PushButton,
    SpinBox,
    SubtitleLabel,
    TableWidget,
)

from algorithms.cpu_scheduling.engine import simulate
from core.models import CpuResult, Process
from services.history_service import get_history
from services.playback_controller import PlaybackController
from styles import colors
from ui.components.gantt_chart import GanttChart
from ui.components.scroll_page import make_scrollable
from ui.components.simulation_controls import SimulationControls
from ui.components.stat_card import StatCard

SAMPLE = [("P1", 0, 7, 2), ("P2", 2, 4, 1), ("P3", 4, 1, 3), ("P4", 5, 4, 2)]


class CpuSchedulingPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("cpuSchedulingPage")
        self.result: CpuResult | None = None
        self.ctrl = PlaybackController(self)
        self._metric_targets: list[tuple[StatCard, float, str]] = []
        self._metric_animation = QVariantAnimation(self)
        self._metric_animation.setDuration(420)
        self._metric_animation.setStartValue(0.0)
        self._metric_animation.setEndValue(1.0)
        self._metric_animation.setEasingCurve(QEasingCurve.OutCubic)
        self._metric_animation.valueChanged.connect(self._update_animated_metrics)
        self._transition_timer = QTimer(self)
        self._transition_timer.setSingleShot(True)
        self._transition_timer.timeout.connect(self._clear_transition_cue)

        root = make_scrollable(self, "cpuSchedulingPage")
        root.addWidget(SubtitleLabel("CPU Scheduling"))

        input_card = CardWidget()
        input_layout = QVBoxLayout(input_card)
        self.table = TableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(
            ["PID", "Arrival (t)", "Burst (t)", "Priority"])
        self.table.verticalHeader().hide()
        self.table.setMinimumHeight(145)
        self.table.setMaximumHeight(210)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        for row in SAMPLE:
            self._add_row(*row)
        input_layout.addWidget(self.table)

        controls = QHBoxLayout()
        self.algo = ComboBox()
        self.algo.addItems(["FCFS", "SJF", "SRTF", "Priority", "RR"])
        self.quantum_label = BodyLabel("Quantum")
        self.quantum = SpinBox()
        self.quantum.setRange(1, 100)
        self.quantum.setValue(2)
        self.preempt = CheckBox("Preemptive")
        add_btn = PushButton("Add process")
        del_btn = PushButton("Remove selected")
        run_btn = PrimaryPushButton("Run simulation")
        for widget in (BodyLabel("Algorithm"), self.algo, self.quantum_label, self.quantum,
                       self.preempt, add_btn, del_btn):
            controls.addWidget(widget)
        controls.addStretch()
        controls.addWidget(run_btn)
        input_layout.addLayout(controls)
        hint = CaptionLabel("Lower priority number runs first. Time values use the same unit.")
        hint.setStyleSheet(f"color: {colors.TEXT2};")
        input_layout.addWidget(hint)
        root.addWidget(input_card)

        timeline_header = QHBoxLayout()
        timeline_header.addWidget(SubtitleLabel("Execution timeline"))
        timeline_header.addStretch()
        self.reduce_motion = CheckBox("Reduce motion")
        timeline_header.addWidget(self.reduce_motion)
        root.addLayout(timeline_header)

        self.gantt = GanttChart()
        root.addWidget(self.gantt)
        self.legend_widget = QWidget()
        self.legend_layout = QHBoxLayout(self.legend_widget)
        self.legend_layout.setContentsMargins(2, 0, 2, 0)
        root.addWidget(self.legend_widget)

        root.addWidget(SimulationControls(self.ctrl))
        self.state_card = CardWidget()
        state_grid = QGridLayout(self.state_card)
        state_grid.setContentsMargins(16, 10, 16, 10)
        state_grid.setHorizontalSpacing(20)
        self.time_value = self._add_state_value(state_grid, 0, 0, "SIMULATION TIME")
        self.cpu_value = self._add_state_value(state_grid, 0, 1, "CPU")
        self.queue_value = self._add_state_value(state_grid, 1, 0, "READY QUEUE")
        self.done_value = self._add_state_value(state_grid, 1, 1, "COMPLETED")
        root.addWidget(self.state_card)

        metrics_layout = QHBoxLayout()
        self.metric_cards = [
            StatCard("Avg. waiting time"),
            StatCard("Avg. turnaround"),
            StatCard("Avg. response"),
            StatCard("CPU utilization"),
            StatCard("Throughput"),
        ]
        for card in self.metric_cards:
            metrics_layout.addWidget(card)
        root.addLayout(metrics_layout)
        self.result_table = TableWidget()
        self.result_table.setColumnCount(5)
        self.result_table.setHorizontalHeaderLabels(
            ["PID", "Completion", "Turnaround", "Waiting", "Response"])
        self.result_table.verticalHeader().hide()
        self.result_table.setMinimumHeight(190)
        root.addWidget(self.result_table, 1)

        add_btn.clicked.connect(self._add_process)
        del_btn.clicked.connect(self._remove_selected)
        run_btn.clicked.connect(self.run)
        self.algo.currentTextChanged.connect(self._update_algorithm_controls)
        self.reduce_motion.toggled.connect(self._set_reduced_motion)
        self.ctrl.step_changed.connect(self._show_step)
        self._update_algorithm_controls(self.algo.currentText())
        self._set_reduced_motion(self.reduce_motion.isChecked())

    @staticmethod
    def _add_state_value(grid: QGridLayout, row: int, column: int, title: str) -> BodyLabel:
        box = QVBoxLayout()
        caption = CaptionLabel(title)
        caption.setStyleSheet(f"color: {colors.TEXT2};")
        value = BodyLabel("-")
        value.setWordWrap(True)
        box.addWidget(caption)
        box.addWidget(value)
        grid.addLayout(box, row, column)
        return value

    def _update_algorithm_controls(self, algorithm: str) -> None:
        is_rr = algorithm == "RR"
        self.quantum_label.setVisible(is_rr)
        self.quantum.setVisible(is_rr)
        self.preempt.setVisible(algorithm == "Priority")

    def _add_process(self) -> None:
        used = {
            self.table.item(row, 0).text().strip()
            for row in range(self.table.rowCount())
            if self.table.item(row, 0)
        }
        index = 1
        while f"P{index}" in used:
            index += 1
        self._add_row(f"P{index}", 0, 1, 0)

    def _add_row(self, pid: str, arrival: int, burst: int, priority: int) -> None:
        row = self.table.rowCount()
        self.table.insertRow(row)
        for column, value in enumerate((pid, arrival, burst, priority)):
            self.table.setItem(row, column, QTableWidgetItem(str(value)))

    def _remove_selected(self) -> None:
        for row in sorted({item.row() for item in self.table.selectedItems()}, reverse=True):
            self.table.removeRow(row)

    def _clear_input_errors(self) -> None:
        for row in range(self.table.rowCount()):
            for column in range(self.table.columnCount()):
                item = self.table.item(row, column)
                if item:
                    item.setBackground(QBrush())
                    item.setToolTip("")

    def _mark_invalid(self, row: int, column: int, message: str) -> None:
        item = self.table.item(row, column)
        if item is None:
            item = QTableWidgetItem("")
            self.table.setItem(row, column, item)
        item.setBackground(QColor(colors.ERROR))
        item.setToolTip(message)

    def _read_processes(self) -> list[Process]:
        self._clear_input_errors()
        procs: list[Process] = []
        seen: dict[str, int] = {}
        for row in range(self.table.rowCount()):
            cells = [
                (self.table.item(row, column).text()
                 if self.table.item(row, column) else "").strip()
                for column in range(4)
            ]
            pid = cells[0]
            if not pid:
                message = f"Row {row + 1}: process ID cannot be empty."
                self._mark_invalid(row, 0, message)
                raise ValueError(message)
            if pid in seen:
                message = f"Row {row + 1}: process ID {pid!r} is duplicated."
                self._mark_invalid(row, 0, message)
                self._mark_invalid(seen[pid], 0, message)
                raise ValueError(message)
            seen[pid] = row

            values: list[int] = []
            fields = ((1, "arrival", 0), (2, "burst", 1), (3, "priority", None))
            for column, field, minimum in fields:
                try:
                    value = int(cells[column])
                except ValueError:
                    message = f"Row {row + 1}: {field} must be a whole number."
                    self._mark_invalid(row, column, message)
                    raise ValueError(message) from None
                if minimum is not None and value < minimum:
                    condition = ">= 0" if minimum == 0 else "> 0"
                    message = f"Row {row + 1}: {field} must be {condition}."
                    self._mark_invalid(row, column, message)
                    raise ValueError(message)
                values.append(value)
            procs.append(Process(pid, values[0], values[1], values[2]))
        return procs

    def _show_error(self, message: str) -> None:
        InfoBar.error("Invalid input", message, duration=4000,
                      position=InfoBarPosition.TOP, parent=self.window())

    def run(self) -> None:
        try:
            procs = self._read_processes()
            started = time.perf_counter()
            self.result = simulate(
                procs,
                self.algo.currentText(),
                quantum=self.quantum.value(),
                preemptive=self.preempt.isChecked(),
            )
            elapsed_ms = (time.perf_counter() - started) * 1000
        except ValueError as error:
            self._show_error(str(error))
            return

        result = self.result
        get_history().record(
            "CPU Scheduling",
            result.algorithm,
            {"processes": [asdict(process) for process in procs],
             "quantum": self.quantum.value(), "preemptive": self.preempt.isChecked()},
            result.metrics,
            elapsed_ms,
        )

        self.gantt.set_result(result)
        self._update_legend(procs)
        self.result_table.setRowCount(len(result.stats))
        for row, stat in enumerate(result.stats):
            for column, value in enumerate(
                    (stat.pid, stat.completion, stat.turnaround, stat.waiting, stat.response)):
                self.result_table.setItem(row, column, QTableWidgetItem(str(value)))

        self._set_metric_targets(result.metrics)
        self.ctrl.load(len(result.steps))

    def _update_legend(self, procs: list[Process]) -> None:
        while self.legend_layout.count():
            item = self.legend_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for index, pid in enumerate(sorted(process.pid for process in procs)):
            entry_widget = QWidget()
            entry = QHBoxLayout(entry_widget)
            entry.setContentsMargins(0, 0, 0, 0)
            marker = BodyLabel("●")
            marker.setStyleSheet(f"color: {colors.color_for(index)};")
            label = BodyLabel(pid)
            entry.addWidget(marker)
            entry.addWidget(label)
            self.legend_layout.addWidget(entry_widget)
        self.legend_layout.addStretch()

    def _set_metric_targets(self, metrics: dict[str, float]) -> None:
        self._metric_targets = [
            (self.metric_cards[0], metrics["avg_waiting"], "{:.2f}"),
            (self.metric_cards[1], metrics["avg_turnaround"], "{:.2f}"),
            (self.metric_cards[2], metrics["avg_response"], "{:.2f}"),
            (self.metric_cards[3], metrics["cpu_utilization"], "{:.1f}%"),
            (self.metric_cards[4], metrics["throughput"], "{:.3f}/unit"),
        ]
        self._metric_animation.stop()
        if self.reduce_motion.isChecked():
            self._update_animated_metrics(1.0)
        else:
            self._update_animated_metrics(0.0)
            self._metric_animation.start()

    def _update_animated_metrics(self, progress: float) -> None:
        for card, target, formatter in self._metric_targets:
            card.set_value(formatter.format(target * float(progress)))

    def _set_reduced_motion(self, enabled: bool) -> None:
        self.gantt.set_animations_enabled(not enabled)
        if enabled:
            self._metric_animation.stop()
            self._update_animated_metrics(1.0)
            self._transition_timer.stop()
            self._clear_transition_cue()

    def _clear_transition_cue(self) -> None:
        self.cpu_value.setStyleSheet("")
        self.queue_value.setStyleSheet("")

    def _show_step(self, index: int) -> None:
        if not self.result:
            return
        step = self.result.steps[index]
        self.gantt.set_step(index, animate=not self.reduce_motion.isChecked())
        self.time_value.setText(f"t = {step.time}")
        running = step.running or "CPU idle"
        if step.context_switch:
            running += " · context switch"
        self.cpu_value.setText(running)
        self.queue_value.setText(" → ".join(step.ready_queue) if step.ready_queue else "(empty)")
        self.done_value.setText(", ".join(step.completed) if step.completed else "(none)")

        if not self.reduce_motion.isChecked():
            self._transition_timer.stop()
            if step.context_switch:
                self.cpu_value.setStyleSheet(f"color: {colors.ACCENT}; font-weight: 600;")
            if index > 0 and self.result.steps[index - 1].ready_queue != step.ready_queue:
                self.queue_value.setStyleSheet(f"color: {colors.ACCENT2}; font-weight: 600;")
            self._transition_timer.start(220)
