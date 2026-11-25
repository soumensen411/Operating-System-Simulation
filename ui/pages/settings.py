"""Settings: theme switcher and simulation history management."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout
from qfluentwidgets import MessageBox, SwitchButton

from services.history_service import get_history
from styles.theme import apply_theme, is_dark_theme, theme_signals
from ui.components.page_shell import PageShell
from ui.components.widgets import Figure, button, label, panel


class SettingsPage(PageShell):
    def __init__(self, parent=None):
        super().__init__("settings", "Settings", "Appearance and simulation data",
                         parent=parent)

        # Appearance / Theme switcher panel
        theme_box, theme_lay = panel()
        theme_lay.addWidget(label("Appearance", "sectionTitle"))
        row = QHBoxLayout()
        row.setSpacing(12)
        info_col = QVBoxLayout()
        info_col.setSpacing(2)
        info_col.addWidget(label("Theme mode"))
        info_col.addWidget(label("Switch between Dark theme and White theme", "caption"))
        row.addLayout(info_col)
        row.addStretch()

        self.theme_switch = SwitchButton(self)
        self.theme_switch.setOffText("Dark")
        self.theme_switch.setOnText("White")
        self.theme_switch.setChecked(not is_dark_theme())
        self.theme_switch.checkedChanged.connect(self._on_theme_toggled)
        theme_signals.changed.connect(self._sync_theme_switch)
        row.addWidget(self.theme_switch)
        theme_lay.addLayout(row)
        self.content.addWidget(theme_box)

        # Simulation history panel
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

    def _on_theme_toggled(self, white_enabled: bool) -> None:
        if is_dark_theme() == white_enabled:
            apply_theme(dark=not white_enabled)

    def _sync_theme_switch(self, dark: bool) -> None:
        want_white = not dark
        if self.theme_switch.isChecked() != want_white:
            self.theme_switch.blockSignals(True)
            self.theme_switch.setChecked(want_white)
            self.theme_switch.blockSignals(False)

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
