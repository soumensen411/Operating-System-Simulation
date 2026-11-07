"""Glassmorphism Stat Card — shows a label + value with frosted glass styling."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout
from qfluentwidgets import CardWidget
from styles import colors


class StatCard(CardWidget):
    def __init__(self, label: str, initial: str = "-", parent=None):
        super().__init__(parent)
        self.setMinimumWidth(120)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(6)

        self._label = QLabel(label)
        self._label.setStyleSheet(f"""
            font-size: 11px;
            font-weight: 600;
            letter-spacing: 0.5px;
            color: {colors.TEXT2};
        """)
        self._label.setWordWrap(True)
        lay.addWidget(self._label)

        self._value = QLabel(initial)
        self._value.setStyleSheet(f"""
            font-size: 22px;
            font-weight: 800;
            color: {colors.TEXT};
        """)
        lay.addWidget(self._value)
        lay.addStretch()

    def set_value(self, text: str) -> None:
        self._value.setText(text)
