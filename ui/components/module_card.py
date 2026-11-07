"""Glassmorphism Module Navigation Card for the Home Page / Dashboard.
Inspired by glossy translucent glass panels with neon emerald rim glows.
"""
from __future__ import annotations

from typing import Callable
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout
from qfluentwidgets import CardWidget, FluentIcon as FIF, IconWidget
from styles import colors


class ModuleNavCard(CardWidget):
    """A glassmorphic card for launching an OS simulation module."""
    clicked = Signal()

    def __init__(
        self,
        title: str,
        category: str,
        description: str,
        icon: FIF,
        on_click: Callable[[], None],
        accent_color: str = colors.ACCENT_NEON,
        parent=None,
    ):
        super().__init__(parent)
        self.on_click = on_click
        self.accent_color = accent_color
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(168)

        # Base glass style with glossy top sheen
        self.setStyleSheet(f"""
            CardWidget {{
                background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(18, 40, 30, 0.78),
                    stop:1 rgba(9, 20, 15, 0.72));
                border: 1px solid rgba(52, 211, 153, 0.22);
                border-top: 1.5px solid rgba(255, 255, 255, 0.35);
                border-radius: 14px;
            }}
            CardWidget:hover {{
                background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(26, 56, 42, 0.88),
                    stop:1 rgba(13, 28, 21, 0.82));
                border: 1.5px solid {self.accent_color};
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(8)

        # Header: Icon Badge + Category Pill
        header_row = QHBoxLayout()
        header_row.setSpacing(12)

        # Glowing glass icon container
        self.icon_badge = CardWidget()
        self.icon_badge.setFixedSize(40, 40)
        self.icon_badge.setStyleSheet(f"""
            CardWidget {{
                background-color: rgba(16, 185, 129, 0.14);
                border: 1px solid rgba(52, 211, 153, 0.40);
                border-radius: 10px;
            }}
        """)
        ib_lay = QVBoxLayout(self.icon_badge)
        ib_lay.setContentsMargins(0, 0, 0, 0)
        ib_lay.setAlignment(Qt.AlignCenter)
        self.icon_widget = IconWidget(icon)
        self.icon_widget.setFixedSize(22, 22)
        ib_lay.addWidget(self.icon_widget)
        header_row.addWidget(self.icon_badge)

        # Category pill
        v_cat = QVBoxLayout()
        v_cat.setSpacing(2)
        v_cat.setContentsMargins(0, 2, 0, 0)

        self.lbl_category = QLabel(category.upper())
        self.lbl_category.setStyleSheet(f"""
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 1px;
            color: {self.accent_color};
        """)
        v_cat.addWidget(self.lbl_category)

        self.lbl_title = QLabel(title)
        self.lbl_title.setStyleSheet(f"""
            font-size: 16px;
            font-weight: bold;
            color: {colors.TEXT};
        """)
        v_cat.addWidget(self.lbl_title)
        header_row.addLayout(v_cat)

        header_row.addStretch()
        layout.addLayout(header_row)

        # Description
        self.lbl_desc = QLabel(description)
        self.lbl_desc.setWordWrap(True)
        self.lbl_desc.setStyleSheet(f"""
            font-size: 12px;
            color: {colors.TEXT2};
            line-height: 1.4;
        """)
        layout.addWidget(self.lbl_desc)

        layout.addStretch()

        # Bottom footer row: Launch action pill
        footer_row = QHBoxLayout()
        footer_row.addStretch()

        self.lbl_action = QLabel("Launch Module →")
        self.lbl_action.setStyleSheet(f"""
            font-size: 12px;
            font-weight: 600;
            color: {colors.ACCENT_LIGHT};
            padding: 4px 10px;
            background-color: rgba(16, 185, 129, 0.12);
            border: 1px solid rgba(52, 211, 153, 0.28);
            border-radius: 8px;
        """)
        footer_row.addWidget(self.lbl_action)
        layout.addLayout(footer_row)

    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        self.on_click()
        self.clicked.emit()
