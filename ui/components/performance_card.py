"""Sidebar card for the CPU and Memory performance views: title, live value, sparkline."""
from __future__ import annotations

from typing import Sequence

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout

from styles import design as T
from styles.theme import theme_signals
from visualization.performance_graph import PerformanceGraph


class PerformanceSidebarCard(QFrame):
    clicked = Signal()

    def __init__(self, mode: str = "cpu", title: str = "CPU", parent=None):
        super().__init__(parent)
        self.setObjectName("perfcard")
        self.mode = mode
        self.title_text = title
        self._is_active = False
        self.setFixedHeight(72)
        self.setCursor(Qt.PointingHandCursor)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 12, 8)
        layout.setSpacing(10)
        self.sparkline = PerformanceGraph(mode=mode, is_mini=True)
        layout.addWidget(self.sparkline)

        text_layout = QVBoxLayout()
        text_layout.setSpacing(2)
        text_layout.setContentsMargins(0, 2, 0, 2)
        self.lbl_title = QLabel(title)
        self.lbl_title.setFont(T.ui_font(13, medium=True))
        self.lbl_value = QLabel("-")
        self.lbl_value.setObjectName("caption")
        text_layout.addWidget(self.lbl_title)
        text_layout.addWidget(self.lbl_value)
        text_layout.addStretch()
        layout.addLayout(text_layout)
        self._update_style()
        theme_signals.changed.connect(self._on_theme_changed)

    def _on_theme_changed(self, _dark: bool) -> None:
        self._update_style()
        self.update()

    def set_data(self, history: Sequence[float], max_val: float, val_text: str) -> None:
        self.sparkline.set_data(history, max_val)
        self.lbl_value.setText(val_text)

    def set_active(self, active: bool) -> None:
        self._is_active = active
        self._update_style()

    def _update_style(self) -> None:
        border = T.AMBER if self._is_active else T.LINE
        self.setStyleSheet(
            f"#perfcard {{ background: {T.PANEL}; border: 1px solid {border};"
            f" border-radius: 12px; }}"
            f"#perfcard:hover {{ background: {T.INSET}; }}")

    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        self.clicked.emit()
