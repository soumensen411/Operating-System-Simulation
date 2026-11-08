from PySide6.QtWidgets import QFrame, QVBoxLayout

from ui.components.widgets import Figure


class StatCard(QFrame):
    """A single figure on a panel."""

    def __init__(self, title: str, value: str = "-", parent=None):
        super().__init__(parent)
        self.setObjectName("panel")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 12)
        self._fig = Figure(title)
        self._fig.set(value)
        lay.addWidget(self._fig)

    def set_value(self, value: str, unit: str = "") -> None:
        self._fig.set(value, unit)
