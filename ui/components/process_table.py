"""Windows 11 Task Manager style process table.
Displays process Name, Status, CPU %, and Memory MB with live heatmap tinting,
column sorting, and search filtering.
"""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import QAbstractItemView, QFrame, QHeaderView, QTableWidget, QTableWidgetItem

from services.system_monitor import ProcessInfo
from styles import design as T


class NumericTableWidgetItem(QTableWidgetItem):
    """Table item that sorts by numeric value instead of lexicographical string."""
    def __init__(self, text: str, sort_val: float):
        super().__init__(text)
        self.sort_val = sort_val

    def __lt__(self, other):
        if isinstance(other, NumericTableWidgetItem):
            return self.sort_val < other.sort_val
        return super().__lt__(other)


class ProcessTable(QTableWidget):
    process_selected = Signal(int)   # emits PID

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setColumnCount(4)
        self.setHorizontalHeaderLabels(["Name", "Status", "0% CPU", "0% Memory"])
        for c, align in enumerate((Qt.AlignLeft, Qt.AlignLeft, Qt.AlignRight, Qt.AlignRight)):
            self.horizontalHeaderItem(c).setTextAlignment(align | Qt.AlignVCenter)
        self.verticalHeader().hide()
        self.setFrameShape(QFrame.NoFrame)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.verticalHeader().setDefaultSectionSize(32)
        self.horizontalHeader().setFixedHeight(32)
        self.setShowGrid(False)
        self.setSortingEnabled(True)

        header = self.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)       # Name takes available space
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents) # Status
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents) # CPU
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents) # Memory

        self.itemSelectionChanged.connect(self._on_selection_changed)
        self._filter_query = ""
        self._current_processes: list[ProcessInfo] = []

        # Default sort by Memory descending (Column 3) like Task Manager
        self.sortItems(3, Qt.DescendingOrder)

    def set_filter(self, query: str) -> None:
        self._filter_query = query.strip().lower()
        self.update_data(self._current_processes)

    def get_selected_pid(self) -> int | None:
        row = self.currentRow()
        if row >= 0:
            item = self.item(row, 0)
            if item:
                return item.data(Qt.UserRole)
        return None

    def _on_selection_changed(self) -> None:
        pid = self.get_selected_pid()
        if pid is not None:
            self.process_selected.emit(pid)

    def update_header_totals(self, total_cpu: float, total_mem_pct: float) -> None:
        self.horizontalHeaderItem(2).setText(f"{total_cpu:.0f}% CPU")
        self.horizontalHeaderItem(3).setText(f"{total_mem_pct:.0f}% Memory")

    def update_data(self, processes: list[ProcessInfo]) -> None:
        self._current_processes = processes
        selected_pid = self.get_selected_pid()

        # Filter by search query
        filtered = [
            p for p in processes
            if (not self._filter_query or self._filter_query in p.name.lower()
                or str(p.pid) in self._filter_query)
        ]

        self.setSortingEnabled(False)
        self.setRowCount(len(filtered))

        font = T.ui_font(13)
        mono = T.mono_font(13)
        selected_row_to_restore = -1

        for r, p in enumerate(filtered):
            # Column 0: Name (with PID)
            name_text = f"{p.name} ({p.pid})" if p.is_simulated and p.pid >= 2000 else p.name
            item_name = NumericTableWidgetItem(name_text, p.pid)
            item_name.setData(Qt.UserRole, p.pid)
            item_name.setFont(font)
            item_name.setForeground(QColor(T.TEXT))

            # Column 1: Status
            status_text = p.status
            item_status = NumericTableWidgetItem(status_text, 0 if p.status == "Running" else 1)
            item_status.setFont(font)
            if p.status == "Efficiency mode":
                item_status.setForeground(QColor(T.SUCCESS))   # soft green
            elif p.status == "Suspended":
                item_status.setForeground(QColor(T.AMBER))
            else:
                item_status.setForeground(QColor(T.TEXT2))

            # Column 2: CPU
            cpu_text = f"{p.cpu_percent:.1f}%" if p.cpu_percent > 0 else "0%"
            item_cpu = NumericTableWidgetItem(cpu_text, p.cpu_percent)
            item_cpu.setFont(mono)
            item_cpu.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            item_cpu.setForeground(QColor(T.TEXT))

            # Heatmap background for CPU
            if p.cpu_percent > 10.0:
                item_cpu.setBackground(QBrush(QColor(242, 163, 58, 46)))
            elif p.cpu_percent > 2.0:
                item_cpu.setBackground(QBrush(QColor(236, 235, 232, 16)))

            # Column 3: Memory
            mem_text = f"{p.memory_mb:.1f} MB"
            item_mem = NumericTableWidgetItem(mem_text, p.memory_mb)
            item_mem.setFont(mono)
            item_mem.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            item_mem.setForeground(QColor(T.TEXT))

            # Heatmap background for Memory (dark blue tint for high memory)
            if p.memory_mb > 250.0:
                item_mem.setBackground(QBrush(QColor(236, 235, 232, 26)))
            elif p.memory_mb > 80.0:
                item_mem.setBackground(QBrush(QColor(236, 235, 232, 14)))

            self.setItem(r, 0, item_name)
            self.setItem(r, 1, item_status)
            self.setItem(r, 2, item_cpu)
            self.setItem(r, 3, item_mem)

            if p.pid == selected_pid:
                selected_row_to_restore = r

        self.setSortingEnabled(True)

        if selected_row_to_restore >= 0:
            self.selectRow(selected_row_to_restore)
