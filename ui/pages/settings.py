"""Settings: where the history lives and a way to clear it."""
from __future__ import annotations

from PySide6.QtCore import Qt
from qfluentwidgets import MessageBox

from services.history_service import get_history
from ui.components.page_shell import PageShell
from ui.components.widgets import Figure, button, label, panel


class SettingsPage(PageShell):
    def __init__(self, parent=None):
        super().__init__("settings", "Settings", "Manage the data the simulator keeps",
                         parent=parent)
        box, lay = panel()
        lay.addWidget(label("Simulation history", "sectionTitle"))
        self.count = Figure("Stored simulations")
        lay.addWidget(self.count)
        lay.addWidget(label("Stored in", "caption"))
        self.path_label = label("")
        self.path_label.setWordWrap(True)
        self.path_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        lay.addWidget(self.path_label)
        lay.addSpacing(8)
        self.clear_btn = button("Clear history")
        self.clear_btn.setFixedWidth(140)
        lay.addWidget(self.clear_btn)
        self.content.addWidget(box)
        self.content.addStretch()
        self.clear_btn.clicked.connect(self._confirm_clear)

    def showEvent(self, event):
        self.refresh()
        super().showEvent(event)

    def refresh(self) -> None:
        h = get_history()
        self.count.set(str(h.total()))
        self.path_label.setText(str(h.path))
        self.clear_btn.setEnabled(h.total() > 0)

    def _confirm_clear(self) -> None:
        dlg = MessageBox("Clear history",
                         "This deletes every stored simulation and resets the dashboard. "
                         "It cannot be undone.", self.window())
        dlg.yesButton.setText("Clear")
        dlg.cancelButton.setText("Cancel")
        if dlg.exec():
            get_history().clear()
            self.refresh()
