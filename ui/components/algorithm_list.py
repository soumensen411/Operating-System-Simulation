"""Vertical list of scheduling policies. Same API as a combo box
(currentText / setCurrentText / currentTextChanged), so the page logic is unchanged."""
from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton, QButtonGroup, QVBoxLayout, QWidget

from styles import cpu_theme as T

DESCRIPTIONS = {
    "FCFS": "First come, first served",
    "SJF": "Shortest job first",
    "SRTF": "Shortest remaining time",
    "Priority": "Lowest number runs first",
    "RR": "Round robin, fixed quantum",
}
ROW_H = 32


class _Row(QAbstractButton):
    def __init__(self, name: str, parent=None):
        super().__init__(parent)
        self.name = name
        self.setCheckable(True)
        self.setFixedHeight(ROW_H)
        self.setCursor(Qt.PointingHandCursor)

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
        p.setPen(QColor(T.AMBER if self.isChecked() else T.TEXT))
        p.setFont(T.mono_font(12))
        p.drawText(QRectF(12, 0, 64, ROW_H), Qt.AlignVCenter | Qt.AlignLeft, self.name)
        p.setPen(QColor(T.TEXT2 if self.isChecked() else T.TEXT3))
        p.setFont(T.ui_font(12))
        p.drawText(QRectF(80, 0, self.width() - 88, ROW_H), Qt.AlignVCenter | Qt.AlignLeft,
                   DESCRIPTIONS.get(self.name, ""))


class AlgorithmList(QWidget):
    currentTextChanged = Signal(str)

    def __init__(self, names, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(2)
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._rows: dict[str, _Row] = {}
        for n in names:
            row = _Row(n)
            self._group.addButton(row)
            lay.addWidget(row)
            self._rows[n] = row
            row.toggled.connect(lambda on, name=n: on and self.currentTextChanged.emit(name))
        self._current = next(iter(self._rows))
        self._rows[self._current].setChecked(True)
        self.currentTextChanged.connect(lambda n: setattr(self, "_current", n))

    def currentText(self) -> str:
        return self._current

    def setCurrentText(self, name: str) -> None:
        if name in self._rows:
            self._rows[name].setChecked(True)
