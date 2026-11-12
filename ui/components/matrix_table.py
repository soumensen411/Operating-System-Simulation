"""Small integer matrix editor/viewer with interactive simulation row/cell highlighting.

The global app.qss stylesheet can suppress QTableWidgetItem.setBackground() because
Qt's styled item delegate overrides item backgrounds.  We fix this with a custom
`_MatrixDelegate` that explicitly paints the background from the item's BackgroundRole
(and a custom _ROW_COLOR_ROLE for whole-row colour) BEFORE the default text paint.
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QPainter
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHeaderView,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTableWidget,
    QTableWidgetItem,
)

from styles import design as T
from ui.components.widgets import ROW_H, CenteredEditorDelegate

# ── Custom item data role for per-row background colour ─────────────────────
_ROW_BG_ROLE = Qt.UserRole + 100

# ── Simulation colour palette (Golden #F2A437 & Dark) ─────────────────────────
# Active row: solid golden fill (#F2A437) — the whole row lights up in golden
EVAL_BG      = QColor(242, 164,  55, 195)
EVAL_BG_CELL = QColor(242, 164,  55, 220)
EVAL_TEXT    = "#1A1204"

# Finished row: warm subdued golden/amber wash
DONE_BG   = QColor(140,  95,  30, 150)
DONE_TEXT = "#FDE68A"

# Need cell: satisfied (Need ≤ Work)
PASS_BG   = QColor( 50, 175,  85, 190)
PASS_TEXT = "#FFFFFF"

# Need cell: shortage (Need > Work)
FAIL_BG   = QColor(230,  55,  55, 190)
FAIL_TEXT = "#FFFFFF"

# Deadlock-stuck row
STUCK_BG   = QColor(220,  40,  40, 130)
STUCK_TEXT = "#FF8888"

# Legacy alias names kept for other callers
EVAL_TINT  = EVAL_BG
DONE_TINT  = DONE_BG
PASS_TINT  = PASS_BG
FAIL_TINT  = FAIL_BG
STUCK_TINT = STUCK_BG


class _MatrixDelegate(QStyledItemDelegate):
    """Paints cell background from BackgroundRole BEFORE the default text paint.

    Qt's stylesheet-based delegate can suppress QTableWidgetItem.setBackground(),
    so we override paint() to draw it explicitly with high priority.
    """

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index) -> None:
        bg: QBrush | None = index.data(Qt.BackgroundRole)
        if bg and isinstance(bg, QBrush) and bg.color().alpha() > 0:
            painter.save()
            painter.fillRect(option.rect, bg)
            painter.restore()
            # Clear the brush so the base class doesn't paint over our fill
            opt = QStyleOptionViewItem(option)
            opt.backgroundBrush = QBrush()
            super().paint(painter, opt, index)
        else:
            super().paint(painter, option, index)


class _MatrixEditorDelegate(_MatrixDelegate):
    """Same background-aware delegate but also allows inline editing."""

    def createEditor(self, parent, option, index):
        from PySide6.QtWidgets import QLineEdit
        editor = QLineEdit(parent)
        editor.setAlignment(Qt.AlignCenter)
        return editor


class MatrixTable(QTableWidget):
    def __init__(self, title: str, editable: bool = True, parent=None):
        super().__init__(parent)
        self._title = title
        self._row_labels: list[str] = []
        self._col_labels: list[str] = []
        self.setFrameShape(QFrame.NoFrame)
        self.setShowGrid(False)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.horizontalHeader().setFixedHeight(ROW_H)
        self.horizontalHeader().setDefaultAlignment(Qt.AlignCenter)
        self.verticalHeader().setDefaultSectionSize(ROW_H)
        self.verticalHeader().setFixedWidth(60)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        if editable:
            self.setItemDelegate(_MatrixEditorDelegate(self))
            self.setEditTriggers(
                QAbstractItemView.DoubleClicked
                | QAbstractItemView.EditKeyPressed
                | QAbstractItemView.AnyKeyPressed
            )
        else:
            self.setItemDelegate(_MatrixDelegate(self))
            self.setEditTriggers(QAbstractItemView.NoEditTriggers)
            self.setSelectionMode(QAbstractItemView.NoSelection)
            self.setFocusPolicy(Qt.NoFocus)

    # ── helpers ──────────────────────────────────────────────────────────────

    def _cell(self, r: int, c: int) -> QTableWidgetItem:
        item = self.item(r, c)
        if item is None:
            item = QTableWidgetItem("0")
            item.setTextAlignment(Qt.AlignCenter)
            item.setFont(T.mono_font(13))
            item.setForeground(QBrush(QColor(T.TEXT)))
            self.setItem(r, c, item)
        return item

    # ── public API ───────────────────────────────────────────────────────────

    def resize_to(self, rows: int, cols: int,
                  row_labels: list[str], col_labels: list[str]) -> None:
        self.setRowCount(rows)
        self.setColumnCount(cols)
        self._row_labels = list(row_labels)
        self._col_labels = list(col_labels)
        self.setVerticalHeaderLabels(row_labels)
        self.setHorizontalHeaderLabels(col_labels)
        for r in range(rows):
            for c in range(cols):
                self._cell(r, c)
        self.setFixedHeight(ROW_H * (rows + 1) + 2)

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
                negative = isinstance(v, (int, float)) and v < 0
                cell.setForeground(QBrush(QColor(T.ERROR if negative else T.TEXT)))
        self.blockSignals(False)

    def highlight_row(self, row: int) -> None:
        self.highlight_status(evaluating=row if row >= 0 else None)

    def highlight_status(self,
                         evaluating: int | None = None,
                         finished: tuple[bool, ...] | list[bool] = (),
                         cell_eval: dict[int, bool] | None = None,
                         cell_tooltips: dict[tuple[int, int], str] | None = None,
                         is_release: bool = False,
                         stuck_processes: list[int] | None = None) -> None:
        """Apply row/cell colour highlighting for the Banker's simulation:

        • evaluating row  →  solid teal-emerald wash (whole row lights up)
        • finished rows   →  darker emerald wash  (clearly "done")
        • Need cell pass  →  bright green  (Need ≤ Work)
        • Need cell fail  →  vivid red     (Need > Work)
        • stuck row       →  red wash      (deadlock)
        """
        # ── vertical-header labels ────────────────────────────────────────
        if self._row_labels and len(self._row_labels) == self.rowCount():
            new_labels = []
            for r in range(self.rowCount()):
                base = self._row_labels[r]
                if evaluating is not None and r == evaluating:
                    new_labels.append(f"▶ {base}")
                elif stuck_processes and r in stuck_processes:
                    new_labels.append(f"{base} ✗")
                else:
                    new_labels.append(base)
            self.setVerticalHeaderLabels(new_labels)

        # ── cells ─────────────────────────────────────────────────────────
        for r in range(self.rowCount()):
            is_eval  = (evaluating is not None and r == evaluating)
            is_fin   = (bool(finished) and r < len(finished) and bool(finished[r]))
            is_stuck = bool(stuck_processes and r in stuck_processes)

            # Colour the vertical-header item itself
            v_item = self.verticalHeaderItem(r)
            if v_item:
                if is_eval:
                    v_item.setBackground(QBrush(EVAL_BG))
                    v_item.setForeground(QBrush(QColor(EVAL_TEXT)))
                elif is_fin:
                    v_item.setBackground(QBrush(DONE_BG))
                    v_item.setForeground(QBrush(QColor(DONE_TEXT)))
                elif is_stuck:
                    v_item.setBackground(QBrush(STUCK_BG))
                    v_item.setForeground(QBrush(QColor(STUCK_TEXT)))
                else:
                    v_item.setBackground(QBrush())
                    v_item.setForeground(QBrush(QColor(T.TEXT3)))

            for c in range(self.columnCount()):
                cell = self._cell(r, c)

                if is_eval and cell_eval is not None and c in cell_eval:
                    # Per-cell pass / fail (Need matrix)
                    if cell_eval[c]:
                        cell.setBackground(QBrush(PASS_BG))
                        cell.setForeground(QBrush(QColor(PASS_TEXT)))
                    else:
                        cell.setBackground(QBrush(FAIL_BG))
                        cell.setForeground(QBrush(QColor(FAIL_TEXT)))
                elif is_eval:
                    # Whole-row solid teal-emerald
                    cell.setBackground(QBrush(EVAL_BG_CELL))
                    cell.setForeground(QBrush(QColor(EVAL_TEXT)))
                elif is_stuck:
                    cell.setBackground(QBrush(STUCK_BG))
                    cell.setForeground(QBrush(QColor(STUCK_TEXT)))
                elif is_fin:
                    cell.setBackground(QBrush(DONE_BG))
                    cell.setForeground(QBrush(QColor(DONE_TEXT)))
                else:
                    cell.setBackground(QBrush())
                    cell.setForeground(QBrush(QColor(T.TEXT)))

                if cell_tooltips and (r, c) in cell_tooltips:
                    cell.setToolTip(cell_tooltips[(r, c)])
                elif not is_eval and not is_fin:
                    cell.setToolTip("")

        self.viewport().update()   # force immediate repaint
