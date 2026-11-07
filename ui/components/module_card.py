"""Glassmorphism Module Navigation Card — dark slate + cyan-violet theme."""
from __future__ import annotations

from typing import Callable
from PySide6.QtCore import QPropertyAnimation, QEasingCurve, Qt, Signal, Property
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QGraphicsOpacityEffect, QHBoxLayout, QLabel, QVBoxLayout
from qfluentwidgets import CardWidget, FluentIcon as FIF, IconWidget
from styles import colors


class ModuleNavCard(CardWidget):
    """A frosted-glass card for launching an OS simulation module."""
    clicked = Signal()

    def __init__(
        self,
        title: str,
        category: str,
        description: str,
        icon: FIF,
        on_click: Callable[[], None],
        accent_color: str = colors.ACCENT,
        parent=None,
    ):
        super().__init__(parent)
        self.on_click = on_click
        self.accent_color = accent_color
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(172)

        # Frosted glass style
        self.setStyleSheet(f"""
            CardWidget {{
                background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(18, 26, 46, 0.78),
                    stop:1 rgba(12, 18, 34, 0.72));
                border: 1px solid rgba(99, 179, 237, 0.16);
                border-top: 1.5px solid rgba(255, 255, 255, 0.12);
                border-radius: 16px;
            }}
            CardWidget:hover {{
                background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(24, 36, 60, 0.88),
                    stop:1 rgba(16, 24, 44, 0.82));
                border: 1.5px solid {self.accent_color};
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 16)
        layout.setSpacing(10)

        # Header: Icon Badge + Category / Title
        header_row = QHBoxLayout()
        header_row.setSpacing(14)

        # Glowing icon container
        self.icon_badge = CardWidget()
        self.icon_badge.setFixedSize(42, 42)
        self.icon_badge.setStyleSheet(f"""
            CardWidget {{
                background-color: {self._rgba(accent_color, 0.12)};
                border: 1px solid {self._rgba(accent_color, 0.40)};
                border-radius: 12px;
            }}
        """)
        ib_lay = QVBoxLayout(self.icon_badge)
        ib_lay.setContentsMargins(0, 0, 0, 0)
        ib_lay.setAlignment(Qt.AlignCenter)
        self.icon_widget = IconWidget(icon)
        self.icon_widget.setFixedSize(22, 22)
        ib_lay.addWidget(self.icon_widget)
        header_row.addWidget(self.icon_badge)

        # Category + title
        v_cat = QVBoxLayout()
        v_cat.setSpacing(2)
        v_cat.setContentsMargins(0, 2, 0, 0)

        self.lbl_category = QLabel(category.upper())
        self.lbl_category.setStyleSheet(f"""
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 1.2px;
            color: {self.accent_color};
        """)
        v_cat.addWidget(self.lbl_category)

        self.lbl_title = QLabel(title)
        self.lbl_title.setStyleSheet(f"""
            font-size: 15px;
            font-weight: 700;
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
            line-height: 1.5;
        """)
        layout.addWidget(self.lbl_desc)
        layout.addStretch()

        # Launch pill
        footer_row = QHBoxLayout()
        footer_row.addStretch()
        self.lbl_action = QLabel("Launch →")
        self.lbl_action.setStyleSheet(f"""
            font-size: 11px;
            font-weight: 600;
            color: {self.accent_color};
            padding: 4px 14px;
            background-color: {self._rgba(accent_color, 0.10)};
            border: 1px solid {self._rgba(accent_color, 0.28)};
            border-radius: 10px;
        """)
        footer_row.addWidget(self.lbl_action)
        layout.addLayout(footer_row)

        # Fade-in entrance animation
        self._opacity_effect = QGraphicsOpacityEffect(self)
        self._opacity_effect.setOpacity(0.0)
        self.setGraphicsEffect(self._opacity_effect)
        self._fade_in = QPropertyAnimation(self._opacity_effect, b"opacity")
        self._fade_in.setDuration(500)
        self._fade_in.setStartValue(0.0)
        self._fade_in.setEndValue(1.0)
        self._fade_in.setEasingCurve(QEasingCurve.OutCubic)

    @staticmethod
    def _rgba(hex_color: str, alpha: float) -> str:
        """Convert #RRGGBB to rgba string."""
        c = QColor(hex_color)
        return f"rgba({c.red()}, {c.green()}, {c.blue()}, {alpha})"

    def showEvent(self, event):
        super().showEvent(event)
        self._fade_in.start()

    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        self.on_click()
        self.clicked.emit()
