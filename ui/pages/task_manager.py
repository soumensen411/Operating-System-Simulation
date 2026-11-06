"""Task Manager Page matching Windows 11 Task Manager.
Provides:
1. 'Processes' view with live CPU % and Memory MB usage per process, heatmap tinting,
   column sorting, search filtering, and task creation/termination.
2. 'Performance' view with live rolling 60-second graphs for CPU and Memory,
   mini sidebar sparkline cards, and detailed hardware statistics.
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QDialog, QGridLayout, QHBoxLayout, QLabel, QStackedWidget,
    QVBoxLayout, QWidget
)
from qfluentwidgets import (
    BodyLabel, CaptionLabel, CardWidget, LineEdit, Pivot,
    PrimaryPushButton, PushButton, SearchLineEdit,
    SubtitleLabel
)
from services.system_monitor import SystemMonitor
from styles import colors
from ui.components.performance_card import PerformanceSidebarCard
from ui.components.process_table import ProcessTable
from ui.components.spin_box import SpinBox
from visualization.performance_graph import PerformanceGraph


class NewTaskDialog(QDialog):
    """Dialog to spawn a new process in the simulation."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Create new task")
        self.setFixedWidth(360)
        self.setStyleSheet(f"background-color: {colors.CARD}; color: {colors.TEXT};")

        layout = QVBoxLayout(self)
        layout.setSpacing(14)
        layout.setContentsMargins(20, 20, 20, 20)

        layout.addWidget(SubtitleLabel("Create new process"))

        layout.addWidget(BodyLabel("Process Name:"))
        self.name_edit = LineEdit()
        self.name_edit.setPlaceholderText("e.g. ChromeWorker.exe")
        self.name_edit.setText("SimulatorWorker.exe")
        layout.addWidget(self.name_edit)

        layout.addWidget(BodyLabel("Initial CPU Usage (%):"))
        self.cpu_spin = SpinBox()
        self.cpu_spin.setRange(0, 100)
        self.cpu_spin.setValue(12)
        layout.addWidget(self.cpu_spin)

        layout.addWidget(BodyLabel("Initial Memory (MB):"))
        self.mem_spin = SpinBox()
        self.mem_spin.setRange(1, 4096)
        self.mem_spin.setValue(180)
        layout.addWidget(self.mem_spin)

        btn_box = QHBoxLayout()
        btn_box.addStretch()
        cancel_btn = PushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        ok_btn = PrimaryPushButton("Create")
        ok_btn.clicked.connect(self.accept)
        btn_box.addWidget(cancel_btn)
        btn_box.addWidget(ok_btn)

        layout.addLayout(btn_box)

    def get_data(self) -> tuple[str, float, float]:
        name = self.name_edit.text().strip() or "Process.exe"
        return name, float(self.cpu_spin.value()), float(self.mem_spin.value())


class TaskManagerPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("task_manager")

        self.monitor = SystemMonitor(self)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 16, 24, 16)
        root.setSpacing(12)

        # --- Top Header & Pivot Navigation ---
        header_bar = QHBoxLayout()
        self.title_lbl = SubtitleLabel("Task Manager")
        header_bar.addWidget(self.title_lbl)
        header_bar.addSpacing(24)

        self.pivot = Pivot()
        self.pivot.addItem(routeKey="processes", text="Processes", onClick=lambda: self.tab_stack.setCurrentIndex(0))
        self.pivot.addItem(routeKey="performance", text="Performance", onClick=lambda: self.tab_stack.setCurrentIndex(1))
        header_bar.addWidget(self.pivot)
        header_bar.addStretch()

        root.addLayout(header_bar)

        # --- Main Tab Stack (Processes vs Performance) ---
        self.tab_stack = QStackedWidget()
        root.addWidget(self.tab_stack, 1)

        # Tab 0: Processes
        self.page_processes = self._build_processes_tab()
        self.tab_stack.addWidget(self.page_processes)

        # Tab 1: Performance
        self.page_performance = self._build_performance_tab()
        self.tab_stack.addWidget(self.page_performance)

        # Connect monitor updates
        self.monitor.updated.connect(self._on_monitor_update)
        self.monitor.start()

        # Initial UI populate
        self._on_monitor_update()

    # -------------------------------------------------------------
    # 1. Processes Tab
    # -------------------------------------------------------------
    def _build_processes_tab(self) -> QWidget:
        container = QWidget()
        lay = QVBoxLayout(container)
        lay.setContentsMargins(0, 4, 0, 0)
        lay.setSpacing(10)

        # Toolbar
        toolbar = QHBoxLayout()
        toolbar.setSpacing(10)

        self.search_edit = SearchLineEdit()
        self.search_edit.setPlaceholderText("Type a name or PID to search...")
        self.search_edit.setFixedWidth(280)
        self.search_edit.textChanged.connect(self._on_search_changed)
        toolbar.addWidget(self.search_edit)

        new_task_btn = PushButton("Run new task")
        new_task_btn.clicked.connect(self._on_new_task_clicked)
        toolbar.addWidget(new_task_btn)

        self.end_task_btn = PushButton("End task")
        self.end_task_btn.setEnabled(False)
        self.end_task_btn.clicked.connect(self._on_end_task_clicked)
        toolbar.addWidget(self.end_task_btn)

        self.eff_btn = PushButton("Efficiency mode")
        self.eff_btn.setEnabled(False)
        self.eff_btn.clicked.connect(self._on_efficiency_clicked)
        toolbar.addWidget(self.eff_btn)

        toolbar.addStretch()

        self.pause_btn = PushButton("Pause updates")
        self.pause_btn.setCheckable(True)
        self.pause_btn.clicked.connect(self._on_pause_toggled)
        toolbar.addWidget(self.pause_btn)

        lay.addLayout(toolbar)

        # Table
        self.table = ProcessTable()
        self.table.process_selected.connect(self._on_process_selected)
        lay.addWidget(self.table, 1)

        return container

    def _on_search_changed(self, text: str) -> None:
        self.table.set_filter(text)

    def _on_new_task_clicked(self) -> None:
        dlg = NewTaskDialog(self)
        if dlg.exec():
            name, cpu, mem = dlg.get_data()
            self.monitor.add_process(name, cpu, mem)

    def _on_end_task_clicked(self) -> None:
        pid = self.table.get_selected_pid()
        if pid is not None:
            self.monitor.terminate_process(pid)
            self.end_task_btn.setEnabled(False)
            self.eff_btn.setEnabled(False)

    def _on_efficiency_clicked(self) -> None:
        pid = self.table.get_selected_pid()
        if pid is not None:
            self.monitor.toggle_efficiency_mode(pid)

    def _on_process_selected(self, pid: int) -> None:
        self.end_task_btn.setEnabled(True)
        self.eff_btn.setEnabled(True)

    def _on_pause_toggled(self, checked: bool) -> None:
        if checked:
            self.monitor.stop()
            self.pause_btn.setText("Resume updates")
        else:
            self.monitor.start()
            self.pause_btn.setText("Pause updates")

    # -------------------------------------------------------------
    # 2. Performance Tab
    # -------------------------------------------------------------
    def _build_performance_tab(self) -> QWidget:
        container = QWidget()
        lay = QHBoxLayout(container)
        lay.setContentsMargins(0, 4, 0, 0)
        lay.setSpacing(14)

        # Left Column: Navigation Cards (CPU & Memory only)
        left_col = QVBoxLayout()
        left_col.setSpacing(10)

        self.card_cpu = PerformanceSidebarCard(mode="cpu", title="CPU")
        self.card_cpu.clicked.connect(lambda: self._select_perf_view(0))
        left_col.addWidget(self.card_cpu)

        self.card_mem = PerformanceSidebarCard(mode="memory", title="Memory")
        self.card_mem.clicked.connect(lambda: self._select_perf_view(1))
        left_col.addWidget(self.card_mem)

        left_col.addStretch()
        lay.addLayout(left_col, 0)

        # Right Column: Stacked Views (CPU & Memory)
        self.perf_stack = QStackedWidget()
        self.view_cpu = self._build_cpu_view()
        self.view_mem = self._build_memory_view()
        self.perf_stack.addWidget(self.view_cpu)
        self.perf_stack.addWidget(self.view_mem)
        lay.addWidget(self.perf_stack, 1)

        self._select_perf_view(0)
        return container

    def _select_perf_view(self, index: int) -> None:
        self.perf_stack.setCurrentIndex(index)
        self.card_cpu.set_active(index == 0)
        self.card_mem.set_active(index == 1)

    # --- CPU Detail View ---
    def _build_cpu_view(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(4, 0, 0, 0)
        lay.setSpacing(10)

        # Top Title row
        title_row = QHBoxLayout()
        v_title = QVBoxLayout()
        lbl_main = QLabel("CPU")
        lbl_main.setStyleSheet(f"font-size: 26px; font-weight: bold; color: {colors.TEXT};")
        lbl_sub = QLabel("% Utilization")
        lbl_sub.setStyleSheet(f"font-size: 11px; color: {colors.TEXT2};")
        v_title.addWidget(lbl_main)
        v_title.addWidget(lbl_sub)
        title_row.addLayout(v_title)

        title_row.addStretch()

        self.lbl_cpu_model = QLabel(self.monitor.cpu_model)
        self.lbl_cpu_model.setStyleSheet(f"font-size: 13px; font-weight: bold; color: {colors.TEXT};")
        title_row.addWidget(self.lbl_cpu_model, alignment=Qt.AlignRight | Qt.AlignTop)

        lay.addLayout(title_row)

        # Performance Graph
        self.graph_cpu = PerformanceGraph(mode="cpu")
        lay.addWidget(self.graph_cpu)

        # Bottom Stats Card
        stats_card = CardWidget()
        stats_card.setStyleSheet(f"CardWidget {{ background-color: {colors.CARD}; border-radius: 8px; }}")
        sc_lay = QGridLayout(stats_card)
        sc_lay.setContentsMargins(16, 14, 16, 14)
        sc_lay.setHorizontalSpacing(36)
        sc_lay.setVerticalSpacing(8)

        # Column 0: Big Utilization & Speed
        c0 = QVBoxLayout()
        c0.addWidget(CaptionLabel("Utilization"))
        self.val_cpu_util = QLabel("0%")
        self.val_cpu_util.setStyleSheet(f"font-size: 24px; font-weight: bold; color: {colors.TEXT};")
        c0.addWidget(self.val_cpu_util)
        c0.addSpacing(6)
        c0.addWidget(CaptionLabel("Speed"))
        self.val_cpu_speed = QLabel("0.00 GHz")
        self.val_cpu_speed.setStyleSheet(f"font-size: 24px; font-weight: bold; color: {colors.TEXT};")
        c0.addWidget(self.val_cpu_speed)
        c0.addStretch()
        sc_lay.addLayout(c0, 0, 0, 4, 1)

        # Column 1: Processes, Threads, Handles, Up time
        sc_lay.addWidget(CaptionLabel("Processes"), 0, 1)
        self.val_cpu_procs = BodyLabel("-")
        sc_lay.addWidget(self.val_cpu_procs, 0, 2)

        sc_lay.addWidget(CaptionLabel("Threads"), 1, 1)
        self.val_cpu_threads = BodyLabel("-")
        sc_lay.addWidget(self.val_cpu_threads, 1, 2)

        sc_lay.addWidget(CaptionLabel("Handles"), 2, 1)
        self.val_cpu_handles = BodyLabel("-")
        sc_lay.addWidget(self.val_cpu_handles, 2, 2)

        sc_lay.addWidget(CaptionLabel("Up time"), 3, 1)
        self.val_cpu_uptime = BodyLabel("-")
        sc_lay.addWidget(self.val_cpu_uptime, 3, 2)

        # Column 2: Hardware specs
        sc_lay.addWidget(CaptionLabel("Base speed:"), 0, 3)
        sc_lay.addWidget(BodyLabel(f"{self.monitor.base_mhz / 1000.0:.2f} GHz"), 0, 4)

        sc_lay.addWidget(CaptionLabel("Sockets:"), 1, 3)
        sc_lay.addWidget(BodyLabel("1"), 1, 4)

        sc_lay.addWidget(CaptionLabel("Cores:"), 2, 3)
        sc_lay.addWidget(BodyLabel(str(self.monitor.physical_cores)), 2, 4)

        sc_lay.addWidget(CaptionLabel("Logical processors:"), 3, 3)
        sc_lay.addWidget(BodyLabel(str(self.monitor.logical_cpus)), 3, 4)

        lay.addWidget(stats_card)
        return w

    # --- Memory Detail View ---
    def _build_memory_view(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(4, 0, 0, 0)
        lay.setSpacing(10)

        # Top Title row
        title_row = QHBoxLayout()
        v_title = QVBoxLayout()
        lbl_main = QLabel("Memory")
        lbl_main.setStyleSheet(f"font-size: 26px; font-weight: bold; color: {colors.TEXT};")
        lbl_sub = QLabel("Memory usage")
        lbl_sub.setStyleSheet(f"font-size: 11px; color: {colors.TEXT2};")
        v_title.addWidget(lbl_main)
        v_title.addWidget(lbl_sub)
        title_row.addLayout(v_title)

        title_row.addStretch()

        total_gb = self.monitor.total_memory_bytes / (1024 ** 3)
        self.lbl_mem_spec = QLabel(f"{total_gb:.1f} GB DDR4")
        self.lbl_mem_spec.setStyleSheet(f"font-size: 13px; font-weight: bold; color: {colors.TEXT};")
        title_row.addWidget(self.lbl_mem_spec, alignment=Qt.AlignRight | Qt.AlignTop)

        lay.addLayout(title_row)

        # Performance Graph
        self.graph_mem = PerformanceGraph(mode="memory")
        lay.addWidget(self.graph_mem)

        # Bottom Stats Card
        stats_card = CardWidget()
        stats_card.setStyleSheet(f"CardWidget {{ background-color: {colors.CARD}; border-radius: 8px; }}")
        sc_lay = QGridLayout(stats_card)
        sc_lay.setContentsMargins(16, 14, 16, 14)
        sc_lay.setHorizontalSpacing(36)
        sc_lay.setVerticalSpacing(8)

        # Column 0: In use & Available
        c0 = QVBoxLayout()
        c0.addWidget(CaptionLabel("In use (Compressed)"))
        self.val_mem_inuse = QLabel("0.0 GB")
        self.val_mem_inuse.setStyleSheet(f"font-size: 24px; font-weight: bold; color: {colors.TEXT};")
        c0.addWidget(self.val_mem_inuse)
        c0.addSpacing(6)
        c0.addWidget(CaptionLabel("Available"))
        self.val_mem_avail = QLabel("0.0 GB")
        self.val_mem_avail.setStyleSheet(f"font-size: 24px; font-weight: bold; color: {colors.TEXT};")
        c0.addWidget(self.val_mem_avail)
        c0.addStretch()
        sc_lay.addLayout(c0, 0, 0, 4, 1)

        # Column 1: Committed, Cached, Paged, Non-paged
        sc_lay.addWidget(CaptionLabel("Committed"), 0, 1)
        self.val_mem_committed = BodyLabel("-")
        sc_lay.addWidget(self.val_mem_committed, 0, 2)

        sc_lay.addWidget(CaptionLabel("Cached"), 1, 1)
        self.val_mem_cached = BodyLabel("-")
        sc_lay.addWidget(self.val_mem_cached, 1, 2)

        sc_lay.addWidget(CaptionLabel("Paged pool"), 2, 1)
        self.val_mem_paged = BodyLabel("480 MB")
        sc_lay.addWidget(self.val_mem_paged, 2, 2)

        sc_lay.addWidget(CaptionLabel("Non-paged pool"), 3, 1)
        self.val_mem_nonpaged = BodyLabel("290 MB")
        sc_lay.addWidget(self.val_mem_nonpaged, 3, 2)

        # Column 2: Hardware specs
        sc_lay.addWidget(CaptionLabel("Speed:"), 0, 3)
        sc_lay.addWidget(BodyLabel("5500 MT/s"), 0, 4)

        sc_lay.addWidget(CaptionLabel("Slots used:"), 1, 3)
        sc_lay.addWidget(BodyLabel("2 of 2"), 1, 4)

        sc_lay.addWidget(CaptionLabel("Form factor:"), 2, 3)
        sc_lay.addWidget(BodyLabel("SODIMM"), 2, 4)

        sc_lay.addWidget(CaptionLabel("Hardware reserved:"), 3, 3)
        sc_lay.addWidget(BodyLabel("260 MB"), 3, 4)

        lay.addWidget(stats_card)
        return w

    # -------------------------------------------------------------
    # 3. Live Update Handler
    # -------------------------------------------------------------
    def _on_monitor_update(self) -> None:
        cpu_pct = self.monitor.current_cpu_percent
        cpu_speed = self.monitor.current_cpu_speed_ghz
        mem_pct = self.monitor.memory_load_percent
        total_gb = self.monitor.total_memory_bytes / (1024 ** 3)
        used_gb = self.monitor.used_memory_bytes / (1024 ** 3)
        avail_gb = self.monitor.available_memory_bytes / (1024 ** 3)

        # 1. Update Processes Table
        self.table.update_header_totals(cpu_pct, mem_pct)
        self.table.update_data(self.monitor.get_processes())

        # 2. Update Performance Sidebar Cards
        self.card_cpu.set_data(
            self.monitor.cpu_history, 100.0, f"{cpu_pct:.0f}% {cpu_speed:.2f} GHz"
        )
        self.card_mem.set_data(
            self.monitor.memory_history, 100.0, f"{used_gb:.1f}/{total_gb:.1f} GB ({mem_pct:.0f}%)"
        )

        # 3. Update Full CPU View
        self.graph_cpu.set_data(self.monitor.cpu_history, 100.0, "100%")
        self.val_cpu_util.setText(f"{cpu_pct:.0f}%")
        self.val_cpu_speed.setText(f"{cpu_speed:.2f} GHz")
        self.val_cpu_procs.setText(str(self.monitor.process_count))
        self.val_cpu_threads.setText(str(self.monitor.threads_count))
        self.val_cpu_handles.setText(str(self.monitor.handles_count))
        self.val_cpu_uptime.setText(self.monitor.get_uptime_string())

        # 4. Update Full Memory View
        mem_gb_history = [
            (pct / 100.0) * total_gb for pct in self.monitor.memory_history
        ]
        self.graph_mem.set_data(mem_gb_history, total_gb, f"{total_gb:.1f} GB")
        self.val_mem_inuse.setText(f"{used_gb:.1f} GB")
        self.val_mem_avail.setText(f"{avail_gb:.1f} GB")
        self.val_mem_committed.setText(f"{used_gb + 0.8:.1f}/{total_gb + 2.0:.1f} GB")
        self.val_mem_cached.setText(f"{max(0.5, avail_gb * 0.6):.1f} GB")
