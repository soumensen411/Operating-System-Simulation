from PySide6.QtWidgets import QVBoxLayout
from qfluentwidgets import CaptionLabel, CardWidget, TitleLabel


class StatCard(CardWidget):
    def __init__(self, title: str, value: str = "-", parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(2)
        lay.addWidget(CaptionLabel(title))
        self._value = TitleLabel(value)
        lay.addWidget(self._value)

    def set_value(self, value: str) -> None:
        self._value.setText(value)