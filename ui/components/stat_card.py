from PySide6.QtWidgets import QFrame, QVBoxLayout

from ui.components.widgets import Figure


class StatCard(QFrame):
    """A single figure on a panel."""

    def __init__(self, title: str, value: str = "-", subtext: str = "", color: str | None = None, parent=None):
        super().__init__(parent)
        self.setObjectName("panel")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 12)
        self._fig = Figure(title)
        self._fig.set(value, subtext)
        if color:
            self._fig.value.setStyleSheet(f"color: {color}; font-weight: 600;")
        lay.addWidget(self._fig)

    @property
    def value(self):
        return self._fig.value

    def set_value(self, value: str, unit: str = "") -> None:
        self._fig.set(value, unit)

    def set_subtext(self, subtext: str) -> None:
        self._fig.unit.setText(subtext)

