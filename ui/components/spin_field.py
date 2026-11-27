"""Integer field with - and + buttons.

Deliberately not a QSS-styled QSpinBox: a stylesheet box on QSpinBox collapses its text
field to 1px. The surface comes from a wrapper frame and the colors from the palette.
Exposes the small part of the QSpinBox API that the pages use.
"""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QFrame, QHBoxLayout, QSpinBox

from styles import design as T
from styles.theme import theme_signals
from ui.components.widgets import button


class SpinField(QFrame):
    valueChanged = Signal(int)

    def __init__(self, lo: int = 0, hi: int = 99, value: int = 0, parent=None):
        super().__init__(parent)
        self.spin = QSpinBox()
        self.spin.setRange(lo, hi)
        self.spin.setValue(value)
        self.spin.setButtonSymbols(QSpinBox.NoButtons)
        self.spin.setFrame(False)
        self.spin.setAlignment(Qt.AlignCenter)
        self.spin.setFont(T.mono_font(13))
        self._apply_palette()
        theme_signals.changed.connect(self._apply_palette)

        field = QFrame()
        field.setObjectName("field")
        field.setFixedSize(56, 32)
        flay = QHBoxLayout(field)
        flay.setContentsMargins(1, 1, 1, 1)
        flay.addWidget(self.spin)

        self.minus, self.plus = button("−"), button("+")
        for b in (self.minus, self.plus):
            b.setFixedSize(32, 32)
            # The shared button style pads 14px per side, which clips the glyph in 32px.
            b.setStyleSheet("padding: 0; font-size: 16px;")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        for w in (self.minus, field, self.plus):
            lay.addWidget(w)
        self.minus.clicked.connect(lambda: self.spin.stepBy(-1))
        self.plus.clicked.connect(lambda: self.spin.stepBy(1))
        self.spin.valueChanged.connect(self.valueChanged)
        self.setFixedWidth(136)

    def _apply_palette(self, _dark: bool = True) -> None:
        """Text colors come from the palette, so they must be re-read on a theme switch."""
        pal = self.spin.palette()
        pal.setColor(QPalette.Base, QColor(0, 0, 0, 0))
        pal.setColor(QPalette.Text, QColor(T.TEXT))
        pal.setColor(QPalette.Highlight, QColor(T.AMBER))
        pal.setColor(QPalette.HighlightedText, QColor(T.ON_AMBER))
        self.spin.setPalette(pal)
        self.spin.lineEdit().setPalette(pal)   # the child that actually draws the digits keeps its own copy

    def value(self) -> int:
        return self.spin.value()

    def setValue(self, v: int) -> None:
        self.spin.setValue(v)

    def setRange(self, lo: int, hi: int) -> None:
        self.spin.setRange(lo, hi)

    def lineEdit(self):
        return self.spin.lineEdit()

    def blockSignals(self, block: bool) -> bool:        # also silence the inner spin box
        self.spin.blockSignals(block)
        return super().blockSignals(block)
