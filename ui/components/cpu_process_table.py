"""Editable CPU process input table with Add / Remove / Reset controls."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from core.models import Process
from ui.components.widgets import button, fit_table, make_table, table_item

HEADERS = ["PID", "Arrival", "Burst", "Priority"]


class CpuProcessTable(QWidget):
    """Editable table of (PID, Arrival, Burst, Priority) rows."""

    changed = Signal()

    def __init__(self, sample: list[tuple[str, int, int, int]],
                 max_rows: int = 8, parent=None):
        super().__init__(parent)
        self._sample = list(sample)
        self._max_rows = max_rows

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        self.table = make_table(HEADERS, [Qt.AlignCenter] * 4, editable=True)
        lay.addWidget(self.table)

        btns = QHBoxLayout()
        btns.setSpacing(8)
        self.add_btn = button("Add")
        self.del_btn = button("Remove")
        self.reset_btn = button("Reset")
        for b in (self.add_btn, self.del_btn, self.reset_btn):
            btns.addWidget(b)
        btns.addStretch()
        lay.addLayout(btns)

        self.add_btn.clicked.connect(self.add_next)
        self.del_btn.clicked.connect(self.remove_selected)
        self.reset_btn.clicked.connect(self.load_sample)

        self.load_sample()

    def load_sample(self) -> None:
        self.table.setRowCount(0)
        for row in self._sample:
            self.add_row(*row)
        self.changed.emit()

    def add_row(self, pid: str, arrival: int, burst: int, priority: int) -> None:
        r = self.table.rowCount()
        self.table.insertRow(r)
        for c, v in enumerate((pid, arrival, burst, priority)):
            self.table.setItem(r, c, table_item(v, Qt.AlignCenter))
        fit_table(self.table, self._max_rows)

    def add_next(self) -> None:
        nums = []
        for r in range(self.table.rowCount()):
            item = self.table.item(r, 0)
            t = item.text().strip() if item else ""
            if t.startswith("P") and t[1:].isdigit():
                nums.append(int(t[1:]))
        self.add_row(f"P{max(nums, default=0) + 1}", 0, 1, 0)
        self.table.scrollToBottom()

    def remove_selected(self) -> None:
        rows = sorted({i.row() for i in self.table.selectedItems()}, reverse=True)
        if not rows and self.table.rowCount() > 0:
            rows = [self.table.rowCount() - 1]
        for r in rows:
            self.table.removeRow(r)
        fit_table(self.table, self._max_rows)
        self.changed.emit()

    def read_processes(self) -> list[Process]:
        procs: list[Process] = []
        for r in range(self.table.rowCount()):
            cells = [(self.table.item(r, c).text() if self.table.item(r, c) else "").strip()
                     for c in range(4)]
            if not cells[0]:
                raise ValueError(f"Row {r + 1}: process ID cannot be empty")
            try:
                arrival, burst, prio = int(cells[1]), int(cells[2]), int(cells[3] or 0)
            except ValueError:
                raise ValueError(
                    f"Row {r + 1}: arrival, burst and priority must be whole numbers") from None
            if burst < 1 or arrival < 0:
                raise ValueError(f"Row {r + 1}: burst must be at least 1, arrival at least 0")
            procs.append(Process(cells[0], arrival, burst, prio))
        if not procs:
            raise ValueError("Enter at least one process")
        return procs
