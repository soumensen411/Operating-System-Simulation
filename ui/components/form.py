"""Layout helpers shared by the module pages: labelled fields and input rows."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from ui.components.widgets import label


def ints(text: str, what: str) -> list[int]:
    try:
        values = [int(x) for x in text.replace(",", " ").split()]
    except ValueError:
        raise ValueError(f"{what}: enter whole numbers separated by spaces") from None
    if not values:
        raise ValueError(f"{what}: this field is empty")
    return values


def field(caption: str, widget: QWidget) -> QVBoxLayout:
    box = QVBoxLayout()
    box.setSpacing(4)
    box.addWidget(label(caption, "caption"))
    box.addWidget(widget)
    return box


def inputs_row(*items, action: QWidget | None = None) -> QHBoxLayout:
    row = QHBoxLayout()
    row.setSpacing(16)
    for it in items:
        row.addLayout(it)
        row.setAlignment(it, Qt.AlignTop)
    row.addStretch()
    if action is not None:
        row.addWidget(action, 0, Qt.AlignBottom)
    return row
