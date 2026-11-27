"""Task Manager page, laid out like the Windows 11 Task Manager.

Left rail: Processes, Performance.
Processes: live CPU and memory per process, search, sort, run and end tasks.
Performance: CPU and Memory list on the left, a large live graph and the
figures that matter on the right.
"""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from services import hardware_stats as hw
from services.system_monitor import SystemMonitor
from styles import design as T
from styles.stylesheet import page_qss
from styles.theme import theme_signals
from ui.components.page_shell import PageShell
from ui.components.performance_card import PerformanceSidebarCard
from ui.components.process_table import ProcessTable
from ui.components.spin_box import SpinBox
from ui.components.widgets import button, label, text_input
from visualization.performance_graph import PerformanceGraph

# 4px scale
S1, S2, S3, S4, S5, S6 = 4, 8, 12, 16, 20, 24
NAV_W = 200
LIST_W = 248
ACCENT = T.NEON  # selection bar in the left rail; swap for any accent token

TAB_TITLES = ["Processes", "Performance"]


# -------------------------------------------------------------
# Small building blocks
# -------------------------------------------------------------
def _muted(text: str) -> QLabel:
    lbl = label(text, "caption")
    lbl.setStyleSheet("background: transparent;")
    return lbl


def _text(text: str, px: int, medium: bool = False) -> QLabel:
    lbl = QLabel(text)
    lbl.setFont(T.ui_font(px, medium=medium))
    lbl.setStyleSheet("background: transparent;")
    return lbl


def _figure(initial: str, px: int = 24) -> QLabel:
    lbl = QLabel(initial)
    lbl.setFont(T.mono_font(px, medium=False))
    lbl.setStyleSheet("background: transparent;")
    return lbl


def _stat(caption: str, initial: str, px: int = 24) -> tuple[QVBoxLayout, QLabel]:
    """Muted caption over one mono figure, like the Windows stat blocks."""
    col = QVBoxLayout()
    col.setSpacing(0)
    col.addWidget(_muted(caption))
    fig = _figure(initial, px)
    col.addWidget(fig)
    return col, fig


def _kv_grid(rows: list[tuple[str, str]]) -> QGridLayout:
    """Caption left, value in its own column, both left aligned."""
    grid = QGridLayout()
    grid.setHorizontalSpacing(S6)
    grid.setVerticalSpacing(S1)
    for r, (caption, value) in enumerate(rows):
        grid.addWidget(_muted(caption), r, 0)
        grid.addWidget(_text(value, 13), r, 1)
    grid.setColumnStretch(2, 1)
    return grid


class LiveDot(QFrame):
    """Signature detail: a quiet dot that says whether the numbers are moving."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(8, 8)
        self._live = True
        self.set_live(True)
        theme_signals.changed.connect(self._on_theme)    # bound method: Qt disconnects it on delete

    def _on_theme(self, _dark: bool) -> None:
        self.set_live(self._live)

    def set_live(self, live: bool) -> None:
        self._live = live
        color = T.SUCCESS if live else T.TEXT3
        self.setStyleSheet(f"background: {color}; border: none; border-radius: 4px;")


class NavItem(QFrame):
    """Left rail entry: label with a short accent bar when selected."""

    clicked = Signal()

    def __init__(self, text: str, parent=None):
        super().__init__(parent)
        self.setObjectName("navitem")
        self.setFixedHeight(40)
        self.setCursor(Qt.PointingHandCursor)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(S1, 0, S3, 0)
        lay.setSpacing(S3)

        self.bar = QFrame()
        self.bar.setFixedSize(3, 16)
        lay.addWidget(self.bar, alignment=Qt.AlignVCenter)
        lay.addWidget(_text(text, 14))
        lay.addStretch()

        self._active = False
        self.set_active(False)
        theme_signals.changed.connect(self._on_theme)    # bound method: Qt disconnects it on delete

    def _on_theme(self, _dark: bool) -> None:
        self.set_active(self._active)

    def set_active(self, active: bool) -> None:
        self._active = active
        if active:
            self.setStyleSheet(
                f"QFrame#navitem {{ background: {T.PANEL}; border-radius: 8px; }}")
            self.bar.setStyleSheet(f"background: {T.NEON}; border-radius: 1px;")
        else:
            self.setStyleSheet(
                "QFrame#navitem { background: transparent; border-radius: 8px; }"
                f"QFrame#navitem:hover {{ background: {T.INSET}; }}")
            self.bar.setStyleSheet("background: transparent;")

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


# -------------------------------------------------------------
# New task dialog
# -------------------------------------------------------------
class NewTaskDialog(QDialog):
    """Spawn a new process in the simulation."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Run new task")
        self.setFixedWidth(360)
        self.setStyleSheet(page_qss())

        layout = QVBoxLayout(self)
        layout.setSpacing(S4)
        layout.setContentsMargins(S6, S6, S6, S6)

        layout.addWidget(label("New process", "sectionTitle"))

        self.name_edit = text_input()
        self.name_edit.setPlaceholderText("ChromeWorker.exe")
        self.name_edit.setText("SimulatorWorker.exe")
        layout.addLayout(self._field("Name", self.name_edit))

        self.cpu_spin = SpinBox()
        self.cpu_spin.setRange(0, 100)
        self.cpu_spin.setValue(12)
        layout.addLayout(self._field("CPU usage (%)", self.cpu_spin))

        self.mem_spin = SpinBox()
        self.mem_spin.setRange(1, 4096)
        self.mem_spin.setValue(180)
        layout.addLayout(self._field("Memory (MB)", self.mem_spin))

        btn_row = QHBoxLayout()
        btn_row.setSpacing(S2)
        btn_row.addStretch()
        cancel_btn = button("Cancel")
        cancel_btn.clicked.connect(self.reject)
        ok_btn = button("Run", "primary", 36)
        ok_btn.clicked.connect(self.accept)
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(ok_btn)
        layout.addSpacing(S2)
        layout.addLayout(btn_row)

    @staticmethod
    def _field(caption: str, widget: QWidget) -> QVBoxLayout:
        box = QVBoxLayout()
        box.setSpacing(S2)
        box.addWidget(_muted(caption))
        box.addWidget(widget)
        return box

    def get_data(self) -> tuple[str, float, float]:
        name = self.name_edit.text().strip() or "Process.exe"
        return name, float(self.cpu_spin.value()), float(self.mem_spin.value())


# -------------------------------------------------------------
# Page
# -------------------------------------------------------------
class TaskManagerPage(PageShell):
    def __init__(self, parent=None):
        super().__init__("task_manager", "Task manager",
                         "Live processes and performance of this computer",
                         scroll=False, parent=parent)

        self.monitor = SystemMonitor(self)

        # Left rail + main column
        shell = QHBoxLayout()
        shell.setSpacing(S5)
        self.content.addLayout(shell, 1)

        shell.addWidget(self._build_nav(), 0)

        main = QVBoxLayout()
        main.setSpacing(S3)
        shell.addLayout(main, 1)

        main.addLayout(self._build_header())

        self.tab_stack = QStackedWidget()
        self.page_processes = self._build_processes_tab()
        self.page_performance = self._build_performance_tab()
        self.tab_stack.addWidget(self.page_processes)
        self.tab_stack.addWidget(self.page_performance)
        main.addWidget(self.tab_stack, 1)

        self._select_tab(0)

        self.monitor.updated.connect(self._on_monitor_update)
        self.monitor.start()
        self._on_monitor_update()

    @property
    def pivot(self):
        class _PivotShim:
            def __init__(self, page):
                self._page = page

            def setCurrentIndex(self, idx: int):
                self._page._select_tab(idx)

        return _PivotShim(self)

    # ---------------------------------------------------------
    # Shell: left rail and header
    # ---------------------------------------------------------
    def _build_nav(self) -> QWidget:
        rail = QWidget()
        rail.setFixedWidth(NAV_W)
        lay = QVBoxLayout(rail)
        lay.setContentsMargins(0, S2, 0, 0)
        lay.setSpacing(S1)

        self.nav_items: list[NavItem] = []
        for i, title in enumerate(TAB_TITLES):
            item = NavItem(title)
            item.clicked.connect(lambda i=i: self._select_tab(i))
            lay.addWidget(item)
            self.nav_items.append(item)
        lay.addStretch()
        return rail

    def _build_header(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(S2)

        self.section_title = _text(TAB_TITLES[0], 20, medium=True)
        row.addWidget(self.section_title)
        row.addStretch()

        self.live_dot = LiveDot()
        self.live_text = _muted("Live")
        row.addWidget(self.live_dot, alignment=Qt.AlignVCenter)
        row.addWidget(self.live_text)
        row.addSpacing(S2)

        self.pause_btn = button("Pause")
        self.pause_btn.setCheckable(True)
        self.pause_btn.clicked.connect(self._on_pause_toggled)
        row.addWidget(self.pause_btn)

        new_task_btn = button("Run new task")
        new_task_btn.clicked.connect(self._on_new_task_clicked)
        row.addWidget(new_task_btn)
        return row

    def _select_tab(self, index: int) -> None:
        self.tab_stack.setCurrentIndex(index)
        self.section_title.setText(TAB_TITLES[index])
        for i, item in enumerate(self.nav_items):
            item.set_active(i == index)

    # ---------------------------------------------------------
    # Processes
    # ---------------------------------------------------------
    def _build_processes_tab(self) -> QWidget:
        container = QWidget()
        lay = QVBoxLayout(container)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(S3)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(S2)

        self.search_edit = text_input()
        self.search_edit.setPlaceholderText("Search name or PID")
        self.search_edit.setFixedWidth(280)
        self.search_edit.textChanged.connect(self._on_search_changed)
        toolbar.addWidget(self.search_edit)
        toolbar.addSpacing(S2)

        self.end_task_btn = button("End task")
        self.end_task_btn.setEnabled(False)
        self.end_task_btn.clicked.connect(self._on_end_task_clicked)
        toolbar.addWidget(self.end_task_btn)

        self.eff_btn = button("Efficiency mode")
        self.eff_btn.setEnabled(False)
        self.eff_btn.clicked.connect(self._on_efficiency_clicked)
        toolbar.addWidget(self.eff_btn)

        toolbar.addStretch()
        lay.addLayout(toolbar)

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
            self.pause_btn.setText("Resume")
        else:
            self.monitor.start()
            self.pause_btn.setText("Pause")
        self.live_dot.set_live(not checked)
        self.live_text.setText("Paused" if checked else "Live")

    # ---------------------------------------------------------
    # Performance
    # ---------------------------------------------------------
    def _build_performance_tab(self) -> QWidget:
        container = QWidget()
        lay = QHBoxLayout(container)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(S5)

        side = QWidget()
        side.setFixedWidth(LIST_W)
        left_col = QVBoxLayout(side)
        left_col.setContentsMargins(0, 0, 0, 0)
        left_col.setSpacing(S2)

        self.card_cpu = PerformanceSidebarCard(mode="cpu", title="CPU")
        self.card_mem = PerformanceSidebarCard(mode="memory", title="Memory")
        self.card_disk = PerformanceSidebarCard(mode="disk", title="Disk 0")
        self.card_net = PerformanceSidebarCard(mode="network", title="Wi-Fi")
        self.card_gpu = PerformanceSidebarCard(mode="gpu", title="GPU 0")
        self.perf_cards = [self.card_cpu, self.card_mem, self.card_disk, self.card_net,
                           self.card_gpu]
        for i, card in enumerate(self.perf_cards):
            card.clicked.connect(lambda i=i: self._select_perf_view(i))
            left_col.addWidget(card)

        left_col.addStretch()
        lay.addWidget(side, 0)

        self.perf_stack = QStackedWidget()
        self.view_cpu = self._build_cpu_view()
        self.view_mem = self._build_memory_view()
        self.view_disk = self._build_disk_view()
        self.view_net = self._build_network_view()
        self.view_gpu = self._build_gpu_view()
        for view in (self.view_cpu, self.view_mem, self.view_disk, self.view_net,
                     self.view_gpu):
            self.perf_stack.addWidget(view)
        lay.addWidget(self.perf_stack, 1)

        self._select_perf_view(0)
        return container

    def _select_perf_view(self, index: int) -> None:
        self.perf_stack.setCurrentIndex(index)
        for i, card in enumerate(self.perf_cards):
            card.set_active(i == index)

    @staticmethod
    def _title_row(title: str, right: str) -> tuple[QHBoxLayout, QLabel]:
        row = QHBoxLayout()
        row.addWidget(_text(title, 32), alignment=Qt.AlignVCenter)
        row.addStretch()
        meta = _text(right, 16)
        row.addWidget(meta, alignment=Qt.AlignRight | Qt.AlignBottom)
        return row, meta

    def _graph_block(self, graph: PerformanceGraph, axis_title: str
                     ) -> tuple[QVBoxLayout, QLabel]:
        """Axis captions above and below the graph, like Windows."""
        box = QVBoxLayout()
        box.setSpacing(S1)

        top = QHBoxLayout()
        top.addWidget(_muted(axis_title))
        top.addStretch()
        max_lbl = _muted("")
        top.addWidget(max_lbl)
        box.addLayout(top)

        box.addWidget(graph, 1)

        bottom = QHBoxLayout()
        bottom.addWidget(_muted("60 seconds"))
        bottom.addStretch()
        bottom.addWidget(_muted("0"))
        box.addLayout(bottom)
        return box, max_lbl

    # --- CPU ---
    def _build_cpu_view(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(S3)

        head, self.lbl_cpu_model = self._title_row("CPU", self.monitor.cpu_model)
        lay.addLayout(head)

        self.graph_cpu = PerformanceGraph(mode="cpu")
        graph_box, self.cpu_max_lbl = self._graph_block(self.graph_cpu, "% Utilization")
        lay.addLayout(graph_box, 1)

        # Stats: figures on the left, hardware list on the right
        stats = QHBoxLayout()
        stats.setSpacing(S6 + S6)

        figs = QGridLayout()
        figs.setHorizontalSpacing(S6)
        figs.setVerticalSpacing(S3)
        util, self.val_cpu_util = _stat("Utilization", "0%")
        speed, self.val_cpu_speed = _stat("Speed", "0.00 GHz")
        procs, self.val_cpu_procs = _stat("Processes", "-")
        threads, self.val_cpu_threads = _stat("Threads", "-")
        handles, self.val_cpu_handles = _stat("Handles", "-")
        uptime, self.val_cpu_uptime = _stat("Up time", "-")
        figs.addLayout(util, 0, 0)
        figs.addLayout(speed, 0, 1)
        figs.addLayout(procs, 1, 0)
        figs.addLayout(threads, 1, 1)
        figs.addLayout(handles, 1, 2)
        figs.addLayout(uptime, 2, 0, 1, 3)
        stats.addLayout(figs)

        stats.addLayout(_kv_grid([
            ("Base speed:", f"{self.monitor.base_mhz / 1000.0:.2f} GHz"),
            ("Cores:", str(self.monitor.physical_cores)),
            ("Logical processors:", str(self.monitor.logical_cpus)),
        ]), 1)
        lay.addLayout(stats)
        return w

    # --- Memory ---
    def _build_memory_view(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(S3)

        total_gb = self.monitor.total_memory_bytes / (1024 ** 3)
        head, self.lbl_mem_spec = self._title_row("Memory", f"{total_gb:.1f} GB")
        lay.addLayout(head)

        self.graph_mem = PerformanceGraph(mode="memory")
        graph_box, self.mem_max_lbl = self._graph_block(self.graph_mem, "Memory usage")
        lay.addLayout(graph_box, 1)

        stats = QHBoxLayout()
        stats.setSpacing(S6 + S6)

        figs = QGridLayout()
        figs.setHorizontalSpacing(S6)
        figs.setVerticalSpacing(S3)
        inuse, self.val_mem_inuse = _stat("In use", "0.0 GB")
        avail, self.val_mem_avail = _stat("Available", "0.0 GB")
        figs.addLayout(inuse, 0, 0)
        figs.addLayout(avail, 0, 1)
        stats.addLayout(figs)

        self.val_mem_total_text = f"{total_gb:.1f} GB"
        kv = _kv_grid([
            ("Total:", self.val_mem_total_text),
            ("Load:", "0%"),
        ])
        # keep a handle on the live "Load" value
        self.val_mem_load = kv.itemAtPosition(1, 1).widget()
        stats.addLayout(kv, 1)
        lay.addLayout(stats)
        return w

    # --- Disk, Wi-Fi and GPU share one layout: graphs, headline figures, details ---
    def _build_hw_view(self, title: str, graphs: list[tuple[PerformanceGraph, str]],
                       figures: list[str], details: list[str]) -> tuple[QWidget, dict]:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(S3)

        head, meta = self._title_row(title, "")
        title_lbl = head.itemAt(0).widget()
        lay.addLayout(head)

        max_labels = []
        for graph, axis in graphs:
            box, max_lbl = self._graph_block(graph, axis)
            lay.addLayout(box, 1)
            max_labels.append(max_lbl)

        stats = QHBoxLayout()
        stats.setSpacing(S6 + S6)
        figs = QGridLayout()
        figs.setHorizontalSpacing(S6)
        figs.setVerticalSpacing(S3)
        fig_labels = []
        for i, caption in enumerate(figures):
            col, fig = _stat(caption, "-", 22)
            figs.addLayout(col, i // 2, i % 2)
            fig_labels.append(fig)
        stats.addLayout(figs)
        stats.setAlignment(figs, Qt.AlignTop)          # don't stretch with a taller details column

        kv = _kv_grid([(f"{caption}:", "-") for caption in details])
        detail_labels = [kv.itemAtPosition(i, 1).widget() for i in range(len(details))]
        stats.addLayout(kv, 1)
        lay.addLayout(stats)
        return w, {"title": title_lbl, "meta": meta, "max": max_labels,
                   "figs": fig_labels, "details": detail_labels}

    def _build_disk_view(self) -> QWidget:
        self.graph_disk_active = PerformanceGraph(mode="disk", min_height=110)
        self.graph_disk_io = PerformanceGraph(mode="disk", min_height=110)
        view, self.hw_disk = self._build_hw_view(
            "Disk 0",
            [(self.graph_disk_active, "Active time"),
             (self.graph_disk_io, "Disk transfer rate (read solid, write dashed)")],
            ["Active time", "Average response time", "Read speed", "Write speed"],
            ["Capacity", "Used", "Drive", "Data source"])
        return view

    def _build_network_view(self) -> QWidget:
        self.graph_net = PerformanceGraph(mode="network", min_height=220)
        view, self.hw_net = self._build_hw_view(
            "Wi-Fi",
            [(self.graph_net, "Throughput (receive solid, send dashed)")],
            ["Send", "Receive"],
            ["Adapter name", "SSID", "Connection type", "IPv4 address", "IPv6 address",
             "Signal strength", "Link speed", "Data source"])
        return view

    def _build_gpu_view(self) -> QWidget:
        self.graph_gpu_util = PerformanceGraph(mode="gpu", min_height=110)
        self.graph_gpu_mem = PerformanceGraph(mode="gpu", min_height=110)
        view, self.hw_gpu = self._build_hw_view(
            "GPU 0",
            [(self.graph_gpu_util, "Utilization (busiest engine)"),
             (self.graph_gpu_mem, "Dedicated GPU memory usage")],
            ["Utilization", "GPU memory", "Shared GPU memory", "Busiest engine"],
            ["Dedicated memory", "Driver version", "Driver date", "Data source"])
        return view

    # ---------------------------------------------------------
    # Live updates
    # ---------------------------------------------------------
    def _on_monitor_update(self) -> None:
        cpu_pct = self.monitor.current_cpu_percent
        cpu_speed = self.monitor.current_cpu_speed_ghz
        mem_pct = self.monitor.memory_load_percent
        total_gb = self.monitor.total_memory_bytes / (1024 ** 3)
        used_gb = self.monitor.used_memory_bytes / (1024 ** 3)
        avail_gb = self.monitor.available_memory_bytes / (1024 ** 3)

        # Processes
        self.table.update_header_totals(cpu_pct, mem_pct)
        self.table.update_data(self.monitor.get_processes())

        # List cards
        self.card_cpu.set_data(
            self.monitor.cpu_history, 100.0, f"{cpu_pct:.0f}% {cpu_speed:.2f} GHz"
        )
        self.card_mem.set_data(
            self.monitor.memory_history, 100.0,
            f"{used_gb:.1f}/{total_gb:.1f} GB ({mem_pct:.0f}%)"
        )

        # CPU view
        self.graph_cpu.set_data(self.monitor.cpu_history, 100.0, "")
        self.cpu_max_lbl.setText("100%")
        self.val_cpu_util.setText(f"{cpu_pct:.0f}%")
        self.val_cpu_speed.setText(f"{cpu_speed:.2f} GHz")
        self.val_cpu_procs.setText(str(self.monitor.process_count))
        self.val_cpu_threads.setText(str(self.monitor.threads_count))
        self.val_cpu_handles.setText(str(self.monitor.handles_count))
        self.val_cpu_uptime.setText(self.monitor.get_uptime_string())

        # Memory view
        mem_gb_history = [(pct / 100.0) * total_gb for pct in self.monitor.memory_history]
        self.graph_mem.set_data(mem_gb_history, total_gb, "")
        self.mem_max_lbl.setText(f"{total_gb:.1f} GB")
        self.val_mem_inuse.setText(f"{used_gb:.1f} GB")
        self.val_mem_avail.setText(f"{avail_gb:.1f} GB")
        self.val_mem_load.setText(f"{mem_pct:.0f}%")

        self._update_hardware_views()

    # --- Disk, Wi-Fi and GPU live updates ---
    @staticmethod
    def _source_text(source: str, hint: str = "") -> str:
        if source == hw.LIVE:
            return "Live"
        if source == hw.SIMULATED:
            return "Simulated (not running on Windows)"
        return f"Unavailable{': ' + hint if hint else ''}"

    def _update_hardware_views(self) -> None:
        m = self.monitor
        self._update_disk(m)
        self._update_network(m)
        self._update_gpu(m)

    def _update_disk(self, m: SystemMonitor) -> None:
        d, v = m.disk_stats, self.hw_disk
        shown = d.source != hw.UNAVAILABLE
        title = f"Disk 0 ({d.label})"
        peak = max(max(m.disk_read_history), max(m.disk_write_history))
        io_top = hw.nice_ceiling(peak, 1024 ** 2)               # never below 1 MB/s
        self.card_disk.set_title(title)
        self.card_disk.set_data(m.disk_active_history, 100.0,
                                f"{d.active_percent:.0f}%" if shown else "-",
                                subtitle="Local disk")
        v["title"].setText(title)
        v["meta"].setText("Local disk")
        self.graph_disk_active.set_data(m.disk_active_history, 100.0)
        self.graph_disk_io.set_data(m.disk_read_history, io_top)
        self.graph_disk_io.set_secondary(m.disk_write_history)
        v["max"][0].setText("100%")
        v["max"][1].setText(hw.format_bytes_rate(io_top))
        f = v["figs"]
        f[0].setText(f"{d.active_percent:.0f}%" if shown else "-")
        f[1].setText(f"{d.response_ms:.1f} ms" if shown else "-")
        f[2].setText(hw.format_bytes_rate(d.read_bps) if shown else "-")
        f[3].setText(hw.format_bytes_rate(d.write_bps) if shown else "-")
        t = v["details"]
        t[0].setText(hw.format_size(d.capacity_bytes) if d.capacity_bytes else "-")
        t[1].setText(hw.format_size(d.used_bytes) if d.capacity_bytes else "-")
        t[2].setText(d.label)
        t[3].setText(self._source_text(
            d.source, "install psutil (pip install psutil)" if hw.psutil is None else ""))

    def _update_network(self, m: SystemMonitor) -> None:
        n, v = m.network_stats, self.hw_net
        shown = n.source != hw.UNAVAILABLE and bool(n.adapter)
        kind = n.kind if n.adapter else "Network"
        peak = max(max(m.net_recv_history), max(m.net_send_history))
        top = hw.nice_ceiling(peak, 100_000)                    # never below 100 Kbps
        self.card_net.set_title(kind)
        self.card_net.set_data(
            m.net_recv_history, top,
            hw.format_bits_pair(n.send_bps, n.recv_bps) if shown else "-",
            secondary=m.net_send_history, subtitle=n.adapter)
        v["title"].setText(kind)
        v["meta"].setText(n.description or n.adapter)
        self.graph_net.set_data(m.net_recv_history, top)
        self.graph_net.set_secondary(m.net_send_history)
        v["max"][0].setText(hw.format_bits(top))
        v["figs"][0].setText(hw.format_bits(n.send_bps) if shown else "-")
        v["figs"][1].setText(hw.format_bits(n.recv_bps) if shown else "-")
        t = v["details"]
        t[0].setText(n.adapter or "-")
        t[1].setText(n.ssid or "-")
        t[2].setText(n.radio or (n.kind if n.adapter else "-"))
        t[3].setText(n.ipv4 or "-")
        t[4].setText(n.ipv6 or "-")
        t[5].setText(f"{n.signal_percent}%" if n.signal_percent is not None else "-")
        t[6].setText(f"{n.link_mbps:.0f} Mbps" if n.link_mbps else "-")
        t[7].setText(self._source_text(
            n.source, "install psutil (pip install psutil)" if hw.psutil is None else ""))

    def _update_gpu(self, m: SystemMonitor) -> None:
        g, v = m.gpu_stats, self.hw_gpu
        shown = g.source != hw.UNAVAILABLE
        mem_top = g.dedicated_total or hw.nice_ceiling(max(m.gpu_memory_history), 256 * 1024 ** 2)
        self.card_gpu.set_data(m.gpu_util_history, 100.0,
                               f"{g.utilization:.0f}%" if shown else "-", subtitle=g.name)
        v["meta"].setText(g.name)
        self.graph_gpu_util.set_data(m.gpu_util_history, 100.0)
        self.graph_gpu_mem.set_data(m.gpu_memory_history, mem_top)
        v["max"][0].setText("100%")
        v["max"][1].setText(hw.format_size(mem_top))
        f = v["figs"]
        f[0].setText(f"{g.utilization:.0f}%" if shown else "-")
        used = hw.format_size(g.dedicated_used)
        f[1].setText((f"{used} / {hw.format_size(g.dedicated_total)}" if g.dedicated_total
                      else used) if shown else "-")
        f[2].setText(f"{hw.format_size(g.shared_used)} / {hw.format_size(g.shared_total)}"
                     if shown and g.shared_total else "-")
        f[3].setText(g.busiest_engine or "-")
        t = v["details"]
        t[0].setText(hw.format_size(g.dedicated_total) if g.dedicated_total else "-")
        t[1].setText(g.driver_version or "-")
        t[2].setText(g.driver_date or "-")
        t[3].setText(self._source_text(g.source, "Windows GPU counters could not be read"))