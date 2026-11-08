"""Sidebar navigation card for CPU and Memory performance views.
Displays title, live utilization metric, and a mini sparkline graph.
"""
from __future__ import annotations

from typing import Sequence
from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout
from qfluentwidgets import CardWidget
from styles import colors
from styles import cpu_theme as T
from visualization.performance_graph import PerformanceGraph


class PerformanceSidebarCard(CardWidget):
    clicked = Signal()

    def __init__(self, mode: str = "cpu", title: str = "CPU", parent=None):
        super().__init__(parent)
        self.mode = mode
        self.title_text = title
        self._is_active = False

        self.setFixedHeight(72)
        self.setCursor(self.cursor())

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 12, 8)
        layout.setSpacing(10)

        # Mini sparkline graph
        self.sparkline = PerformanceGraph(mode=mode, is_mini=True)
        layout.addWidget(self.sparkline)

        # Right text info
        text_layout = QVBoxLayout()
        text_layout.setSpacing(2)
        text_layout.setContentsMargins(0, 2, 0, 2)

        self.lbl_title = QLabel(title)
        self.lbl_title.setFont(T.ui_font(13, medium=True))
        self.lbl_title.setStyleSheet(f"color: {T.TEXT};")

        self.lbl_value = QLabel("-")
        self.lbl_value.setFont(T.mono_font(12, medium=False))
        self.lbl_value.setStyleSheet(f"color: {T.TEXT2};")

        text_layout.addWidget(self.lbl_title)
        text_layout.addWidget(self.lbl_value)
        text_layout.addStretch()

        layout.addLayout(text_layout)
        self._update_style()

    def set_data(self, history: Sequence[float], max_val: float, val_text: str) -> None:
        self.sparkline.set_data(history, max_val)
        self.lbl_value.setText(val_text)

    def set_active(self, active: bool) -> None:
        self._is_active = active
        self._update_style()

    def _update_style(self) -> None:
        if self._is_active:
            self.setStyleSheet(
                f"CardWidget {{ background-color: {T.INSET}; border: 1.5px solid {T.AMBER}; border-radius: 10px; }}"
            )
        else:
            self.setStyleSheet(
                f"CardWidget {{ background-color: {T.PANEL}; border: 1px solid {T.LINE}; border-radius: 10px; }}"
                f"CardWidget:hover {{ background-color: {T.INSET}; border: 1px solid {T.TEXT3}; }}"
            )

    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        self.clicked.emit()

