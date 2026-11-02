from PySide6.QtWidgets import QScrollArea, QVBoxLayout, QWidget


def make_scrollable(page: QWidget, name: str) -> QVBoxLayout:
    """Wrap `page` in a transparent scroll area and return the layout to fill."""
    outer = QVBoxLayout(page)
    outer.setContentsMargins(0, 0, 0, 0)
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QScrollArea.NoFrame)
    scroll.setStyleSheet("QScrollArea{background:transparent;border:none;}")
    scroll.viewport().setStyleSheet("background:transparent;")
    outer.addWidget(scroll)
    inner = QWidget()
    inner.setObjectName(name + "Inner")
    inner.setStyleSheet(f"#{name}Inner{{background:transparent;}}")
    scroll.setWidget(inner)
    lay = QVBoxLayout(inner)
    lay.setContentsMargins(24, 16, 24, 16)
    lay.setSpacing(12)
    return lay