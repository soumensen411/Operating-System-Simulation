"""Row (or wrapped grid) of exclusive chips with a combo-box-like API."""
from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton, QButtonGroup, QGridLayout, QWidget

from styles import design as T


class _Chip(QAbstractButton):
    def __init__(self, text: str, parent=None):
        super().__init__(parent)
        self.setText(text)
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(max(40, QFontMetrics(T.ui_font(13)).horizontalAdvance(text) + 28), 32)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        if self.isChecked() or self.underMouse():
            p.setPen(QPen(QColor(T.LINE), 1) if self.isChecked() else Qt.NoPen)
            p.setBrush(QColor(T.INSET))
            p.drawRoundedRect(rect, 8, 8)
        if self.hasFocus():
            p.setPen(QPen(QColor(T.TEXT2), 1))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(rect, 8, 8)
        p.setPen(QColor(T.AMBER if self.isChecked() else T.TEXT2))
        p.setFont(T.ui_font(13, medium=self.isChecked()))
        p.drawText(rect, Qt.AlignCenter, self.text())


class Segmented(QWidget):
    currentIndexChanged = Signal(int)

    def __init__(self, items=(), max_per_row: int | None = None, parent=None):
        super().__init__(parent)
        self._cols = max_per_row
        self._grid = QGridLayout(self)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setSpacing(4)
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._chips: list[_Chip] = []
        self._index = -1
        self.addItems(items)

    def addItems(self, items) -> None:
        for text in items:
            i = len(self._chips)
            chip = _Chip(str(text))
            self._chips.append(chip)
            self._group.addButton(chip)
            row, col = divmod(i, self._cols) if self._cols else (0, i)
            self._grid.addWidget(chip, row, col, Qt.AlignLeft)
            chip.toggled.connect(lambda on, k=i: on and self._select(k))
        for c in range(30):
            self._grid.setColumnStretch(c, 0)
        self._grid.setColumnStretch(self._cols or len(self._chips), 1)
        if self._index < 0 and self._chips:             # first item is current, silently
            self._chips[0].blockSignals(True)
            self._chips[0].setChecked(True)
            self._chips[0].blockSignals(False)
            self._index = 0

    def clear(self) -> None:
        for chip in self._chips:
            self._group.removeButton(chip)
            self._grid.removeWidget(chip)
            chip.setParent(None)
            chip.deleteLater()
        self._chips, self._index = [], -1

    def _select(self, i: int) -> None:
        if i != self._index:
            self._index = i
            self.currentIndexChanged.emit(i)

    def setCurrentIndex(self, i: int) -> None:
        if 0 <= i < len(self._chips):
            self._chips[i].setChecked(True)

    def currentIndex(self) -> int:
        return self._index

    def currentText(self) -> str:
        return self._chips[self._index].text() if 0 <= self._index < len(self._chips) else ""
