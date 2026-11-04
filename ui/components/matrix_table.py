from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QTableWidgetItem
from qfluentwidgets import TableWidget

from styles import colors

ROW_H = 34


class MatrixTable(TableWidget):
    """Small integer matrix editor/viewer with row highlighting."""

    def __init__(self, title: str, editable: bool = True, parent=None):
        super().__init__(parent)
        self._title = title
        self.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.verticalHeader().setDefaultSectionSize(ROW_H)
        if not editable:
            self.setEditTriggers(QAbstractItemView.NoEditTriggers)

    def _cell(self, r: int, c: int) -> QTableWidgetItem:
        item = self.item(r, c)
        if item is None:
            item = QTableWidgetItem("0")
            item.setTextAlignment(Qt.AlignCenter)
            self.setItem(r, c, item)
        return item

    def resize_to(self, rows: int, cols: int, row_labels: list[str], col_labels: list[str]) -> None:
        self.setRowCount(rows)
        self.setColumnCount(cols)
        self.setVerticalHeaderLabels(row_labels)
        self.setHorizontalHeaderLabels(col_labels)
        for r in range(rows):
            for c in range(cols):
                self._cell(r, c)
        self.setFixedHeight(40 + ROW_H * rows + 4)

    def matrix(self) -> list[list[int]]:
        try:
            return [[int(self.item(r, c).text()) for c in range(self.columnCount())]
                    for r in range(self.rowCount())]
        except (ValueError, AttributeError):
            raise ValueError(f"{self._title}: every cell must be a whole number.")

    def set_matrix(self, m: list[list[int]]) -> None:
        self.blockSignals(True)
        for r, row in enumerate(m):
            for c, v in enumerate(row):
                self._cell(r, c).setText(str(v))
        self.blockSignals(False)

    def highlight_row(self, row: int) -> None:
        """Highlight one row (pass -1 to clear)."""
        for r in range(self.rowCount()):
            brush = QBrush(QColor(colors.ACCENT2)) if r == row else QBrush()
            for c in range(self.columnCount()):
                self._cell(r, c).setBackground(brush)