from PySide6.QtGui import QKeySequence, QShortcut
from qfluentwidgets import FluentIcon as FIF
from qfluentwidgets import FluentWindow, NavigationItemPosition, SwitchButton

from styles import design as T
from styles.theme import add_theme_listener, apply_theme, is_dark_theme, remove_theme_listener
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
        self.addSubInterface(SettingsPage(), icon("SETTING"), "Settings",
                             NavigationItemPosition.BOTTOM)
        self.addSubInterface(about, icon("INFO"), "About", NavigationItemPosition.BOTTOM)

        # Toggle button in navigation bar
        self.navigationInterface.addItem(
            routeKey="theme_toggle",
            icon=FIF.BRIGHTNESS,
            text="Theme: Dark" if is_dark_theme() else "Theme: White",
            onClick=self._toggle_theme,
            selectable=False,
            position=NavigationItemPosition.BOTTOM,
            tooltip="Toggle between Dark and White theme",
        )

        # Toggle switch in TitleBar
        self.theme_switch = SwitchButton(self.titleBar)
        self.theme_switch.setOnText("Dark")
        self.theme_switch.setOffText("Light")
        self.theme_switch.setChecked(is_dark_theme())
        self.theme_switch.setToolTip("Toggle Dark / White Theme")
        self.theme_switch.checkedChanged.connect(lambda dark: apply_theme(dark=dark))
        idx = max(0, self.titleBar.hBoxLayout.count() - 1)
        self.titleBar.hBoxLayout.insertWidget(idx, self.theme_switch)

        # Register theme listener to keep toggle buttons in sync
        add_theme_listener(self._on_theme_changed)

        # Ctrl+1..9 open a module, Ctrl+0 returns to the dashboard (the keycaps on the cards).
        self._shortcuts = []
        for i, (_, go) in enumerate(nav, start=1):
            self._shortcuts.append(QShortcut(QKeySequence(f"Ctrl+{i}"), self, activated=go))
        self._shortcuts.append(QShortcut(QKeySequence("Ctrl+0"), self,
                                         activated=lambda: self.switchTo(dashboard)))

        # Solid graphite instead of the translucent Mica effect
        if hasattr(self, "setMicaEffectEnabled"):
            self.setMicaEffectEnabled(False)
        if hasattr(self, "setCustomBackgroundColor"):
            self.setCustomBackgroundColor(T.BG, T.BG)

    def _toggle_theme(self):
        apply_theme(dark=not is_dark_theme())

    def _on_theme_changed(self, dark: bool):
        self.theme_switch.blockSignals(True)
        self.theme_switch.setChecked(dark)
        self.theme_switch.blockSignals(False)

        item = self.navigationInterface.widget("theme_toggle")
        if item:
            item.setText("Theme: Dark" if dark else "Theme: White")

        if hasattr(self, "setCustomBackgroundColor"):
            self.setCustomBackgroundColor(T.BG, T.BG)

    def closeEvent(self, event):
        remove_theme_listener(self._on_theme_changed)
        super().closeEvent(event)

