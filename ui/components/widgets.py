"""Small building blocks every page shares: labels, panels, buttons, tables, figures."""
from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QStyledItemDelegate,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from styles import design as T
from styles.theme import theme_signals

ROW_H = 32


def label(text: str = "", name: str | None = None) -> QLabel:
    lab = QLabel(text)
    if name:
        lab.setObjectName(name)
    return lab


def panel(margins: int = 16, spacing: int = 12) -> tuple[QFrame, QVBoxLayout]:
    frame = QFrame()
    frame.setObjectName("panel")
    lay = QVBoxLayout(frame)
    lay.setContentsMargins(margins, margins, margins, margins)
    lay.setSpacing(spacing)
    return frame, lay


def button(text: str, name: str = "quiet", height: int = 32) -> QPushButton:
    b = QPushButton(text)
    b.setObjectName(name)
    b.setFixedHeight(height)
    b.setCursor(Qt.PointingHandCursor)
    return b


def text_input(text: str = "", placeholder: str = "", width: int | None = None) -> QLineEdit:
    e = QLineEdit(text)
    e.setObjectName("input")
    e.setPlaceholderText(placeholder)
    e.setFixedHeight(36)
    if width:
        e.setMinimumWidth(width)
    return e


def divider(vertical: bool = False) -> QFrame:
    d = QFrame()
    d.setObjectName("divider")
    d.setFixedWidth(1) if vertical else d.setFixedHeight(1)
    return d


class CenteredEditorDelegate(QStyledItemDelegate):
    def createEditor(self, parent, option, index):
        editor = super().createEditor(parent, option, index)
        if isinstance(editor, QLineEdit):
            editor.setAlignment(Qt.AlignCenter)
        return editor


def make_table(headers: list[str], aligns: list[Qt.AlignmentFlag] | None = None,
               editable: bool = False) -> QTableWidget:
    aligns = aligns or [Qt.AlignLeft] * len(headers)
    t = QTableWidget(0, len(headers))
    t.setFrameShape(QFrame.NoFrame)
    t.setShowGrid(False)
    t.verticalHeader().hide()
    t.verticalHeader().setDefaultSectionSize(ROW_H)
    t.horizontalHeader().setFixedHeight(ROW_H)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    t.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
    t.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    for c, (h, a) in enumerate(zip(headers, aligns)):
        item = QTableWidgetItem(h)
        item.setTextAlignment(a | Qt.AlignVCenter)
        t.setHorizontalHeaderItem(c, item)
    if editable:
        t.setItemDelegate(CenteredEditorDelegate(t))
        t.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed
                          | QAbstractItemView.AnyKeyPressed)
    else:
        t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        t.setSelectionMode(QAbstractItemView.NoSelection)
        t.setFocusPolicy(Qt.NoFocus)
    return t


def fit_table(table: QTableWidget, max_rows: int | None = None) -> None:
    rows = table.rowCount() if max_rows is None else min(table.rowCount(), max_rows)
    table.setFixedHeight(ROW_H * (rows + 1) + 2)


def table_item(text, align=Qt.AlignRight, mono: bool = True) -> QTableWidgetItem:
    item = QTableWidgetItem(str(text))
    item.setTextAlignment(align | Qt.AlignVCenter)
    item.setFont(T.mono_font(13) if mono else T.ui_font(13))
    return item


class Figure(QWidget):
    """One metric: quiet label, large tabular figure, small unit."""

    def __init__(self, caption: str, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        lay.addWidget(label(caption, "caption"))
        row = QHBoxLayout()
        row.setSpacing(4)
        self.value = QLabel("-")
        self.value.setFont(T.mono_font(24, medium=True))
        self.value.setStyleSheet(f"color: {T.NEON}; font-weight: 600;")
        theme_signals.changed.connect(self._on_theme_changed)
        self.unit = label("", "caption")
        row.addWidget(self.value)
        row.addWidget(self.unit, 0, Qt.AlignBottom)
        row.addStretch()
        lay.addLayout(row)

    def _on_theme_changed(self, _dark: bool) -> None:
        self.value.setStyleSheet(f"color: {T.NEON}; font-weight: 600;")

    def set(self, value: str, unit: str = "") -> None:
        self.value.setText(value)
        self.unit.setText(unit)


class FigureGrid(QWidget):
    """Figures in one row with hairline dividers; wraps to 3 per row when narrow."""
    WIDE_MIN = 760

    def __init__(self, figures: list[Figure], parent=None):
        super().__init__(parent)
        self._figs = figures
        self._dividers = [divider(vertical=True) for _ in figures[1:]]
        self._grid = QGridLayout(self)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setSpacing(16)
        self._wide: bool | None = None
        self._arrange(True)

    def _arrange(self, wide: bool) -> None:
        if wide == self._wide:
            return
        self._wide = wide
        while self._grid.count():
            self._grid.takeAt(0)
        for c in range(14):
            self._grid.setColumnStretch(c, 0)
        for d in self._dividers:
            d.setVisible(wide)
        if wide:
            col = 0
            for i, f in enumerate(self._figs):
                if i:
                    self._grid.addWidget(self._dividers[i - 1], 0, col)
                    col += 1
                self._grid.addWidget(f, 0, col)
                self._grid.setColumnStretch(col, 1)
                col += 1
        else:
            for i, f in enumerate(self._figs):
                self._grid.addWidget(f, i // 3, i % 3)
                self._grid.setColumnStretch(i % 3, 1)

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        self._arrange(self.width() >= self.WIDE_MIN)


class ResponsiveGrid(QWidget):
    """Lays widgets out in as many equal columns as fit `min_item_width`."""

    def __init__(self, items: list[QWidget], min_item_width: int = 260, spacing: int = 16,
                 align_top: bool = False, parent=None):
        super().__init__(parent)
        self._items, self._min_w, self._cols = items, min_item_width, 0
        self._align = Qt.AlignTop if align_top else Qt.Alignment()
        self._grid = QGridLayout(self)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setSpacing(spacing)
        self._spacing = spacing
        self._arrange(1)            # real column count is set on the first resize

    def minimumSizeHint(self) -> QSize:
        # One column is always enough, so a wide first layout never pins the page width.
        return QSize(self._min_w, super().minimumSizeHint().height())

    def _arrange(self, cols: int) -> None:
        cols = max(1, min(cols, len(self._items)))
        if cols == self._cols:
            return
        self._cols = cols
        while self._grid.count():
            self._grid.takeAt(0)
        for c in range(len(self._items) + 1):
            self._grid.setColumnStretch(c, 0)
        for i, w in enumerate(self._items):
            self._grid.addWidget(w, i // cols, i % cols, self._align)
        for c in range(cols):
            self._grid.setColumnStretch(c, 1)
        self.updateGeometry()

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        self._arrange((self.width() + self._spacing) // (self._min_w + self._spacing))
