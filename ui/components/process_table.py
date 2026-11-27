"""Live process table for the Task Manager Processes tab."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHeaderView,
    QTableWidget,
    QTableWidgetItem,
)

from services.system_monitor import ProcessInfo
from styles import design as T

ROW_H = 34
HEADERS = ["Name", "PID", "Status", "CPU", "Memory", "Threads"]


class ProcessTable(QTableWidget):
    """Sortable, filterable live process table for Task Manager."""

    process_selected = Signal(int)

    def __init__(self, parent=None):
        super().__init__(0, len(HEADERS), parent)
        self._processes: list[ProcessInfo] = []
        self._filter = ""
        self._sort_col = 3          # default sort: CPU descending
        self._sort_asc = False

        self.setFrameShape(QFrame.NoFrame)
        self.setShowGrid(False)
        self.setAlternatingRowColors(False)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.verticalHeader().hide()
        self.verticalHeader().setDefaultSectionSize(ROW_H)

        hdr = self.horizontalHeader()
        hdr.setFixedHeight(36)
        hdr.setSectionResizeMode(0, QHeaderView.Stretch)
        for col in range(1, len(HEADERS)):
            hdr.setSectionResizeMode(col, QHeaderView.ResizeToContents)
        hdr.setSectionsClickable(True)
        hdr.sectionClicked.connect(self._on_header_clicked)

        aligns = [Qt.AlignLeft, Qt.AlignRight, Qt.AlignLeft,
                  Qt.AlignRight, Qt.AlignRight, Qt.AlignRight]
        for c, (text, align) in enumerate(zip(HEADERS, aligns)):
            it = QTableWidgetItem(text)
            it.setTextAlignment(align | Qt.AlignVCenter)
            self.setHorizontalHeaderItem(c, it)

        self.itemSelectionChanged.connect(self._on_selection_changed)

    def update_header_totals(self, cpu_pct: float, mem_pct: float) -> None:
        self.horizontalHeaderItem(3).setText(f"CPU ({cpu_pct:.0f}%)")
        self.horizontalHeaderItem(4).setText(f"Memory ({mem_pct:.0f}%)")

    def update_data(self, processes: list[ProcessInfo]) -> None:
        self._processes = list(processes)
        self._refresh()

    def set_filter(self, text: str) -> None:
        self._filter = text.strip().lower()
        self._refresh()

    def get_selected_pid(self) -> int | None:
        row = self.currentRow()
        if row < 0:
            sel = self.selectedItems()
            if not sel:
                return None
            row = sel[0].row()
        item = self.item(row, 0)
        if item is None:
            return None
        pid = item.data(Qt.UserRole)
        return int(pid) if pid is not None else None

    def _on_header_clicked(self, col: int) -> None:
        if col == self._sort_col:
            self._sort_asc = not self._sort_asc
        else:
            self._sort_col = col
            self._sort_asc = col in (0, 1, 2)
        self._refresh()

    def _on_selection_changed(self) -> None:
        pid = self.get_selected_pid()
        if pid is not None:
            self.process_selected.emit(pid)

    def _sort_key(self, p: ProcessInfo):
        if self._sort_col == 0:
            return p.name.lower()
        if self._sort_col == 1:
            return p.pid
        if self._sort_col == 2:
            return p.status.lower()
        if self._sort_col == 3:
            return p.cpu_percent
        if self._sort_col == 4:
            return p.memory_mb
        return p.threads

    def _refresh(self) -> None:
        selected_pid = self.get_selected_pid()
        rows = self._processes
        if self._filter:
            q = self._filter
            rows = [p for p in rows if q in p.name.lower() or q in str(p.pid)]
        rows = sorted(rows, key=self._sort_key, reverse=not self._sort_asc)

        self.blockSignals(True)
        self.setRowCount(len(rows))
        restore_row = -1
        for r, p in enumerate(rows):
            if p.pid == selected_pid:
                restore_row = r
            cells = [
                (p.name, Qt.AlignLeft, False),
                (str(p.pid), Qt.AlignRight, True),
                (p.status, Qt.AlignLeft, False),
                (f"{p.cpu_percent:.1f}%", Qt.AlignRight, True),
                (f"{p.memory_mb:.1f} MB", Qt.AlignRight, True),
                (str(p.threads), Qt.AlignRight, True),
            ]
            for c, (val, align, mono) in enumerate(cells):
                it = QTableWidgetItem(val)
                it.setTextAlignment(align | Qt.AlignVCenter)
                it.setFont(T.mono_font(13) if mono else T.ui_font(13))
                if c == 0:
                    it.setData(Qt.UserRole, p.pid)
                if c == 2 and p.status == "Efficiency mode":
                    it.setForeground(QColor(T.NEON))
                self.setItem(r, c, it)
        if restore_row >= 0:
            self.selectRow(restore_row)
        self.blockSignals(False)
