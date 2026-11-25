"""Module Navigation Card for the Home Page / Dashboard.
Graphite + amber timetable board style matching the CPU redesign theme.
"""
from __future__ import annotations

from typing import Callable

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout
from qfluentwidgets import CardWidget, IconWidget
from qfluentwidgets import FluentIcon as FIF

from styles import cpu_theme as T


class ModuleNavCard(CardWidget):
    """A timetable-styled card for launching an OS simulation module."""
    clicked = Signal()

    def __init__(
        self,
        title: str,
        category: str,
        description: str,
        icon: FIF,
        on_click: Callable[[], None],
        accent_color: str = T.AMBER,
        parent=None,
    ):
        super().__init__(parent)
        self.on_click = on_click
        self.accent_color = accent_color
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(164)

        self.setStyleSheet(f"""
            CardWidget {{
                background-color: {T.PANEL};
                border: 1px solid {T.LINE};
                border-radius: 12px;
            }}
            CardWidget:hover {{
                background-color: {T.INSET};
                border: 1px solid {self.accent_color};
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(8)

        # Header: Icon Badge + Category Label
        header_row = QHBoxLayout()
        header_row.setSpacing(12)

        self.icon_badge = CardWidget()
        self.icon_badge.setFixedSize(38, 38)
        self.icon_badge.setStyleSheet(f"""
            CardWidget {{
                background-color: {T.INSET};
                border: 1px solid {T.LINE};
                border-radius: 8px;
            }}
        """)
        ib_lay = QVBoxLayout(self.icon_badge)
        ib_lay.setContentsMargins(0, 0, 0, 0)
        ib_lay.setAlignment(Qt.AlignCenter)
        self.icon_widget = IconWidget(icon)
        self.icon_widget.setFixedSize(20, 20)
        ib_lay.addWidget(self.icon_widget)
        header_row.addWidget(self.icon_badge)

        v_cat = QVBoxLayout()
        v_cat.setSpacing(2)
        v_cat.setContentsMargins(0, 1, 0, 0)

        self.lbl_category = QLabel(category.upper())
        self.lbl_category.setFont(T.mono_font(10, medium=True))
        self.lbl_category.setStyleSheet(f"color: {self.accent_color}; letter-spacing: 0.5px;")
        v_cat.addWidget(self.lbl_category)

        self.lbl_title = QLabel(title)
        self.lbl_title.setFont(T.ui_font(15, medium=True))
        self.lbl_title.setStyleSheet(f"color: {T.TEXT};")
        v_cat.addWidget(self.lbl_title)
        header_row.addLayout(v_cat)

        header_row.addStretch()
        layout.addLayout(header_row)

        # Description
        self.lbl_desc = QLabel(description)
        self.lbl_desc.setWordWrap(True)
        self.lbl_desc.setFont(T.ui_font(12))
        self.lbl_desc.setStyleSheet(f"color: {T.TEXT2}; line-height: 1.4;")
        layout.addWidget(self.lbl_desc)

        layout.addStretch()

        # Bottom footer row: Launch action pill
        footer_row = QHBoxLayout()
        footer_row.addStretch()

        self.lbl_action = QLabel("Launch →")
        self.lbl_action.setFont(T.mono_font(11, medium=True))
        self.lbl_action.setStyleSheet(f"""
            color: {T.AMBER};
            padding: 3px 10px;
            background-color: {T.INSET};
            border: 1px solid {T.LINE};
            border-radius: 6px;
        """)
        footer_row.addWidget(self.lbl_action)
        layout.addLayout(footer_row)

    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        self.on_click()
        self.clicked.emit()
