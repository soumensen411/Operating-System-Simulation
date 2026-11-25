"""Settings: where the history lives and a way to clear it."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout
from qfluentwidgets import MessageBox, SwitchButton

from services.history_service import get_history
from styles.theme import add_theme_listener, apply_theme, is_dark_theme, remove_theme_listener
from ui.components.page_shell import PageShell
from ui.components.widgets import Figure, button, label, panel


class SettingsPage(PageShell):
    def __init__(self, parent=None):
        super().__init__("settings", "Settings", "Manage the data the simulator keeps",
                         parent=parent)
        # Theme / Appearance panel
        theme_box, theme_lay = panel()
        theme_lay.addWidget(label("Appearance & Theme", "sectionTitle"))
        theme_lay.addWidget(label("Switch between solid dark theme and clean white theme", "pageSub"))
        theme_lay.addSpacing(6)

        t_row = QHBoxLayout()
        t_row.setSpacing(12)
        t_row.addWidget(label("Color theme:", "caption"))
        self.theme_switch = SwitchButton(self)
        self.theme_switch.setOnText("Dark")
        self.theme_switch.setOffText("Light")
        self.theme_switch.setChecked(is_dark_theme())
        self.theme_switch.checkedChanged.connect(lambda dark: apply_theme(dark=dark))
        t_row.addWidget(self.theme_switch)
        t_row.addStretch()
        theme_lay.addLayout(t_row)
        self.content.addWidget(theme_box)

        add_theme_listener(self._on_theme_changed)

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

    def _on_theme_changed(self, dark: bool):
        self.theme_switch.blockSignals(True)
        self.theme_switch.setChecked(dark)
        self.theme_switch.blockSignals(False)

    def closeEvent(self, event):
        remove_theme_listener(self._on_theme_changed)
        super().closeEvent(event)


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
