from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QLineEdit, QTableWidgetItem
from qfluentwidgets import TableWidget
from qfluentwidgets.components.widgets.table_view import TableItemDelegate
from styles import colors

ROW_H = 34


class TableCellDelegate(TableItemDelegate):
    """Custom delegate ensuring edited numbers are centered, crisp and unobscured."""

    def createEditor(self, parent, option, index):
        editor = QLineEdit(parent)
        editor.setAlignment(Qt.AlignCenter)
        editor.setStyleSheet(
            f"color: {colors.TEXT}; background-color: {colors.CARD_SOLID}; "
            f"border: 1.5px solid {colors.ACCENT}; border-radius: 4px; font-size: 13px; font-weight: 500; padding: 2px;"
        )
        return editor


class MatrixTable(TableWidget):
    """Small integer matrix editor/viewer with row highlighting and clear number display."""

    def __init__(self, title: str, editable: bool = True, parent=None):
        super().__init__(parent)
        self._title = title
        self.setItemDelegate(TableCellDelegate(self))
        self.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.verticalHeader().setDefaultSectionSize(ROW_H)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        if not editable:
            self.setEditTriggers(QAbstractItemView.NoEditTriggers)

    def _cell(self, r: int, c: int) -> QTableWidgetItem:
        item = self.item(r, c)
        if item is None:
            item = QTableWidgetItem("0")
            item.setTextAlignment(Qt.AlignCenter)
            item.setForeground(QBrush(QColor(colors.TEXT)))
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
            if r >= self.rowCount():
                break
            for c, v in enumerate(row):
                if c >= self.columnCount():
                    break
                cell = self._cell(r, c)
                cell.setText(str(v))
                if isinstance(v, (int, float)) and v < 0:
                    cell.setForeground(QBrush(QColor(colors.ERROR)))
                else:
                    cell.setForeground(QBrush(QColor(colors.TEXT)))
        self.blockSignals(False)

    def highlight_row(self, row: int) -> None:
        """Highlight one row (pass -1 to clear). Kept for backward compatibility."""
        self.highlight_status(evaluating=row if row >= 0 else None)

    def highlight_status(self, evaluating: int | None = None, finished: tuple[bool, ...] | list[bool] = ()) -> None:
        """Highlight evaluating row in purple and finished rows in soft green."""
        for r in range(self.rowCount()):
            if evaluating is not None and r == evaluating:
                brush = QBrush(QColor(139, 92, 246, 160))  # ACCENT2
            elif finished and r < len(finished) and finished[r]:
                brush = QBrush(QColor(34, 197, 94, 70))    # SUCCESS tint
            else:
                brush = QBrush()
            for c in range(self.columnCount()):
                cell = self._cell(r, c)
                cell.setBackground(brush)
                if not (cell.foreground().color().name() == colors.ERROR):
                    cell.setForeground(QBrush(QColor(colors.TEXT)))
