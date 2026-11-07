"""Main application window — FluentWindow with modern glassmorphism theme."""
from PySide6.QtWidgets import QVBoxLayout, QWidget
from qfluentwidgets import FluentIcon as FIF, FluentWindow, NavigationItemPosition, SubtitleLabel
from styles import colors
from ui.dashboard import DashboardPage
from ui.pages.bankers_algorithm import BankersPage
from ui.pages.cpu_scheduling import CpuSchedulingPage
from ui.pages.disk_scheduling import DiskSchedulingPage
from ui.pages.memory_management import MemoryPage
from ui.pages.synchronization import SyncPage
from ui.pages.task_manager import TaskManagerPage

def icon(name: str):
    """Look up a FluentIcon by name, falling back to a default if it doesn't exist."""
    return getattr(FIF, name, FIF.APPLICATION)


class PlaceholderPage(QWidget):
    def __init__(self, title: str, key: str):
        super().__init__()
        self.setObjectName(key)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 16, 24, 16)
        lay.addWidget(SubtitleLabel(f"{title} — coming in a later phase"))
        lay.addStretch()


class MainWindow(FluentWindow):
    MODULES = [("Banker's Algorithm", "bankers", "CERTIFICATE"),
               ("Memory Management", "memory", "APPLICATION"),
               ("Disk Scheduling", "disk", "ALBUM"),
               ("Process Synchronization", "sync", "SYNC"),
               ("Algorithm Comparison", "compare", "PIE_SINGLE")]

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Operating System Simulator")
        self.resize(1280, 850)
        self.setMinimumSize(900, 650)

        task_mgr = TaskManagerPage()
        cpu = CpuSchedulingPage()
        disk = DiskSchedulingPage()
        sync = SyncPage()
        pages = {key: PlaceholderPage(title, key) for title, key, _ in self.MODULES}
        pages["bankers"] = BankersPage()
        pages["memory"] = MemoryPage()
        pages["disk"] = disk
        pages["sync"] = sync

        nav = [
            ("Task Manager", lambda: self.switchTo(task_mgr)),
            ("CPU Scheduling", lambda: self.switchTo(cpu)),
        ]
        nav += [(title, lambda w=pages[key]: self.switchTo(w)) for title, key, _ in self.MODULES]
        dashboard = DashboardPage(nav)

        self.addSubInterface(dashboard, icon("HOME"), "Dashboard")
        self.addSubInterface(task_mgr, icon("TILES"), "Task Manager")
        self.addSubInterface(cpu, icon("SPEED_HIGH"), "CPU Scheduling")
        for title, key, icon_name in self.MODULES:
            self.addSubInterface(pages[key], icon(icon_name), title)
        self.addSubInterface(PlaceholderPage("Settings", "settings"), icon("SETTING"),
                             "Settings", NavigationItemPosition.BOTTOM)
        self.addSubInterface(PlaceholderPage("About", "about"), icon("INFO"),
                             "About", NavigationItemPosition.BOTTOM)

        # Dark glassmorphic background — disable Mica, set solid dark BG
        if hasattr(self, "setMicaEffectEnabled"):
            self.setMicaEffectEnabled(False)
        if hasattr(self, "setCustomBackgroundColor"):
            self.setCustomBackgroundColor("#F1F5F9", colors.BG)

        # Enable acrylic effect on navigation pane
        if hasattr(self.navigationInterface, "setAcrylicEnabled"):
            self.navigationInterface.setAcrylicEnabled(True)
