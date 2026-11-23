from qfluentwidgets import FluentIcon as FIF
from qfluentwidgets import FluentWindow, NavigationItemPosition

from styles import design as T
from ui.dashboard import DashboardPage
from ui.pages.about import AboutPage
from ui.pages.algorithm_comparison import AlgorithmComparisonPage
from ui.pages.bankers_algorithm import BankersPage
from ui.pages.cpu_scheduling import CpuSchedulingPage
from ui.pages.disk_scheduling import DiskSchedulingPage
from ui.pages.file_system import FileSystemPage
from ui.pages.memory_management import MemoryPage
from ui.pages.planned import PlannedModulePage
from ui.pages.protection_security import SecurityPage
from ui.pages.settings import SettingsPage
from ui.pages.synchronization import SyncPage
from ui.pages.task_manager import TaskManagerPage


def icon(name: str):
    """Look up a FluentIcon by name, falling back to a default if it doesn't exist."""
    return getattr(FIF, name, FIF.APPLICATION)


class MainWindow(FluentWindow):
    # All modules built and ready
    PLANNED: list[tuple[str, str, str]] = []

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Operating System Simulator")
        self.resize(1200, 800)
        self.setMinimumSize(900, 650)

        task_mgr, cpu = TaskManagerPage(), CpuSchedulingPage()
        bankers, memory = BankersPage(), MemoryPage()
        disk, sync = DiskSchedulingPage(), SyncPage()
        file_sys = FileSystemPage()
        security = SecurityPage()
        compare = AlgorithmComparisonPage()
        planned = {key: PlannedModulePage(key) for _, key, _ in self.PLANNED}

        built = [
            ("Task Manager", task_mgr, "TILES"),
            ("CPU Scheduling", cpu, "SPEED_HIGH"),
            ("Banker's Algorithm", bankers, "CERTIFICATE"),
            ("Memory Management", memory, "APPLICATION"),
            ("Disk Scheduling", disk, "ALBUM"),
            ("Process Synchronization", sync, "SYNC"),
            ("File System", file_sys, "FOLDER"),
            ("Protection & Security", security, "SHIELD"),
            ("Algorithm Comparison", compare, "PIE_SINGLE"),
        ]
        nav = [(title, lambda w=page: self.switchTo(w)) for title, page, _ in built]
        nav += [(title, lambda w=planned[key]: self.switchTo(w)) for title, key, _ in self.PLANNED]
        ready = {title for title, _, _ in built}
        dashboard = DashboardPage(nav, ready=ready)
        about = AboutPage(sorted(ready), [t for t, _, _ in self.PLANNED])

        self.addSubInterface(dashboard, icon("HOME"), "Dashboard")
        for title, page, icon_name in built:
            self.addSubInterface(page, icon(icon_name), title)
        for title, key, icon_name in self.PLANNED:
            self.addSubInterface(planned[key], icon(icon_name), title)
        self.addSubInterface(SettingsPage(), icon("SETTING"), "Settings",
                             NavigationItemPosition.BOTTOM)
        self.addSubInterface(about, icon("INFO"), "About", NavigationItemPosition.BOTTOM)

        # Solid graphite instead of the translucent Mica effect
        if hasattr(self, "setMicaEffectEnabled"):
            self.setMicaEffectEnabled(False)
        if hasattr(self, "setCustomBackgroundColor"):
            self.setCustomBackgroundColor(T.BG, T.BG)

