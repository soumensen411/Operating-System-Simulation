from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QHBoxLayout, QLabel
from qfluentwidgets import FluentIcon as FIF
from qfluentwidgets import (
    FluentWindow,
    IconWidget,
    NavigationItemPosition,
    NavigationWidget,
    SwitchButton,
)

from styles import design as T
from styles.theme import apply_theme, is_dark_theme, theme_signals, toggle_theme
from ui.dashboard import DashboardPage
from ui.pages.about import AboutPage
from ui.pages.algorithm_comparison import AlgorithmComparisonPage
from ui.pages.bankers_algorithm import BankersPage
from ui.pages.cpu_scheduling import CpuSchedulingPage
from ui.pages.disk_scheduling import DiskSchedulingPage
from ui.pages.file_system import FileSystemPage
from ui.pages.memory_management import MemoryPage
from ui.pages.protection_security import ProtectionSecurityPage
from ui.pages.settings import SettingsPage
from ui.pages.synchronization import SyncPage
from ui.pages.task_manager import TaskManagerPage


def icon(name: str):
    """Look up a FluentIcon by name, falling back to a default if it doesn't exist."""
    return getattr(FIF, name, FIF.APPLICATION)


class ThemeSwitchNavWidget(NavigationWidget):
    """Sidebar theme switcher with a SwitchButton when expanded and icon toggle when collapsed."""

    def __init__(self, parent=None):
        super().__init__(isSelectable=False, parent=parent)
        self.setFixedHeight(40)
        self.setCursor(Qt.PointingHandCursor)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 0, 10, 0)
        lay.setSpacing(10)

        self.icon_widget = IconWidget(icon("BRIGHTNESS"), self)
        self.icon_widget.setFixedSize(16, 16)
        lay.addWidget(self.icon_widget, 0, Qt.AlignVCenter)

        self.title_label = QLabel("White", self)
        self.title_label.setFont(T.ui_font(13))
        lay.addWidget(self.title_label, 1, Qt.AlignVCenter)

        self.switch = SwitchButton(self)
        self.switch.setOffText("")
        self.switch.setOnText("")
        self.switch.setChecked(not is_dark_theme())
        self.switch.checkedChanged.connect(self._on_switch)
        lay.addWidget(self.switch, 0, Qt.AlignVCenter)

        theme_signals.changed.connect(self._sync)
        self._sync(is_dark_theme())

    def setCompacted(self, compacted: bool) -> None:
        super().setCompacted(compacted)
        self.title_label.setVisible(not compacted)
        self.switch.setVisible(not compacted)

    def mouseReleaseEvent(self, e):
        super().mouseReleaseEvent(e)
        if e.button() == Qt.LeftButton and self.isCompacted:
            toggle_theme()

    def _on_switch(self, white_enabled: bool) -> None:
        if is_dark_theme() == white_enabled:
            apply_theme(dark=not white_enabled)

    def _sync(self, dark: bool) -> None:
        want_white = not dark
        if self.switch.isChecked() != want_white:
            self.switch.blockSignals(True)
            self.switch.setChecked(want_white)
            self.switch.blockSignals(False)
        self.title_label.setStyleSheet(f"color: {T.TEXT2}; background: transparent;")
        self.setToolTip("Switch to Dark theme" if want_white else "Switch to White theme")


class MainWindow(FluentWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Operating System Simulator")
        self.resize(1200, 800)
        self.setMinimumSize(900, 650)

        # (title, page, icon). Order here is the process id (P1..P9) and the Ctrl+N shortcut.
        built = [
            ("Task Manager", TaskManagerPage(), "TILES"),
            ("CPU Scheduling", CpuSchedulingPage(), "SPEED_HIGH"),
            ("Banker's Algorithm", BankersPage(), "CERTIFICATE"),
            ("Memory Management", MemoryPage(), "APPLICATION"),
            ("Disk Scheduling", DiskSchedulingPage(), "ALBUM"),
            ("Process Synchronization", SyncPage(), "SYNC"),
            ("File System", FileSystemPage(), "FOLDER"),
            ("Protection & Security", ProtectionSecurityPage(), "VPN"),
            ("Algorithm Comparison", AlgorithmComparisonPage(), "PIE_SINGLE"),
        ]
        nav = [(title, lambda w=page: self.switchTo(w)) for title, page, _ in built]
        ready = {title for title, _, _ in built}
        dashboard = DashboardPage(nav, ready=ready)
        about = AboutPage(sorted(ready), [])

        self.addSubInterface(dashboard, icon("HOME"), "Dashboard")
        for title, page, icon_name in built:
            self.addSubInterface(page, icon(icon_name), title)

        self.theme_nav = ThemeSwitchNavWidget(self)
        self.navigationInterface.addWidget(
            routeKey="theme_switcher",
            widget=self.theme_nav,
            position=NavigationItemPosition.BOTTOM,
        )
        self.addSubInterface(SettingsPage(), icon("SETTING"), "Settings",
                             NavigationItemPosition.BOTTOM)
        self.addSubInterface(about, icon("INFO"), "About", NavigationItemPosition.BOTTOM)

        # Ctrl+1..9 open a module, Ctrl+0 returns to the dashboard (the keycaps on the cards).
        self._shortcuts = []
        for i, (_, go) in enumerate(nav, start=1):
            self._shortcuts.append(QShortcut(QKeySequence(f"Ctrl+{i}"), self, activated=go))
        self._shortcuts.append(QShortcut(QKeySequence("Ctrl+0"), self,
                                         activated=lambda: self.switchTo(dashboard)))

        # Solid canvas instead of the translucent Mica effect
        if hasattr(self, "setMicaEffectEnabled"):
            self.setMicaEffectEnabled(False)
        self._apply_window_bg(is_dark_theme())
        theme_signals.changed.connect(self._apply_window_bg)

    def _apply_window_bg(self, _dark: bool) -> None:
        if hasattr(self, "setCustomBackgroundColor"):
            self.setCustomBackgroundColor(T.BG, T.BG)
        self.update()
