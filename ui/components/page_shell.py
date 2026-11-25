"""Common page frame: graphite background, scroll area, title and subtitle."""
from __future__ import annotations

from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QFrame, QHBoxLayout, QScrollArea, QVBoxLayout, QWidget

from styles import design as T
from styles.stylesheet import page_qss
from styles.theme import theme_signals
from ui.components.widgets import label


class PageShell(QWidget):
    """`self.content` is the vertical layout below the header; `self.header_row` holds the
    titles (add right-aligned controls to it)."""

    def __init__(self, object_name: str, title: str, subtitle: str = "", scroll: bool = True,
                 parent=None):
        super().__init__(parent)
        self.setObjectName(object_name)
        self.setStyleSheet(page_qss())
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        host = QWidget()
        host.setObjectName("pageContent")
        if scroll:
            area = QScrollArea()
            area.setWidgetResizable(True)
            area.setFrameShape(QFrame.NoFrame)
            area.viewport().setAutoFillBackground(False)
            area.setWidget(host)
            outer.addWidget(area)
        else:
            outer.addWidget(host)
        self.content = QVBoxLayout(host)
        self.content.setContentsMargins(24, 24, 24, 24)
        self.content.setSpacing(16)

        self.header_row = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(4)
        titles.addWidget(label(title, "pageTitle"))
        if subtitle:
            titles.addWidget(label(subtitle, "pageSub"))
        self.header_row.addLayout(titles)
        self.header_row.addStretch()
        self.content.addLayout(self.header_row)
        theme_signals.changed.connect(self._on_theme_changed)

    def _on_theme_changed(self, _dark: bool) -> None:
        self.setStyleSheet(page_qss())
        self.update()

    def paintEvent(self, _):
        QPainter(self).fillRect(self.rect(), QColor(T.BG))
