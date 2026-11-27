"""System and process monitor service.
Retrieves real-time CPU and Memory metrics from Windows APIs via ctypes,
with graceful fallbacks and rich process management for OS simulation.
"""
from __future__ import annotations

import collections
import ctypes
import datetime
import os
import random
from ctypes import wintypes
from typing import NamedTuple

try:
    import winreg
except ImportError:      # not Windows: CPU model/MHz fall back to defaults below
    winreg = None

from PySide6.QtCore import QObject, QTimer, Signal

from services.hardware_stats import (
    DiskCollector,
    DiskStats,
    GpuCollector,
    GpuStats,
    NetworkCollector,
    NetworkStats,
    WifiInfoFetcher,
)


class ProcessInfo(NamedTuple):
    pid: int
    name: str
    status: str          # "Running", "Suspended", "Efficiency mode"
    cpu_percent: float
    memory_mb: float
    threads: int
    is_simulated: bool = False


# Memory status struct for GlobalMemoryStatusEx
class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", wintypes.DWORD),
        ("dwMemoryLoad", wintypes.DWORD),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


class FILETIME(ctypes.Structure):
    _fields_ = [("dwLowDateTime", wintypes.DWORD), ("dwHighDateTime", wintypes.DWORD)]


def _filetime_to_int(ft: FILETIME) -> int:
    return (ft.dwHighDateTime << 32) | ft.dwLowDateTime


# Initial textbook / Windows 11 Task Manager realistic processes matching user screenshots
DEFAULT_PROCESSES = [
    {"name": "Antigravity Settings - OS-Simulation", "cpu": 0.0, "mem": 494.8, "status": "Running", "threads": 18},
    {"name": "agy", "cpu": 0.0, "mem": 89.8, "status": "Running", "threads": 12},
    {"name": "Microsoft Defender Antimalware", "cpu": 0.0, "mem": 85.3, "status": "Running", "threads": 24},
    {"name": "Task Manager", "cpu": 0.6, "mem": 78.1, "status": "Running", "threads": 14},
    {"name": "Windows Explorer", "cpu": 0.0, "mem": 77.5, "status": "Running", "threads": 36},
    {"name": "Microsoft Edge (12)", "cpu": 0.0, "mem": 66.7, "status": "Efficiency mode", "threads": 48},
    {"name": "Secure System", "cpu": 0.0, "mem": 41.3, "status": "Running", "threads": 8},
    {"name": "Desktop Window Manager", "cpu": 0.2, "mem": 23.6, "status": "Running", "threads": 16},
    {"name": "Search (7)", "cpu": 0.0, "mem": 21.9, "status": "Running", "threads": 22},
    {"name": "Start", "cpu": 0.0, "mem": 17.8, "status": "Running", "threads": 10},
    {"name": "Copilot (9)", "cpu": 0.2, "mem": 16.6, "status": "Efficiency mode", "threads": 15},
    {"name": "Service Host: Diagnostic Policy...", "cpu": 0.2, "mem": 11.1, "status": "Running", "threads": 6},
    {"name": "AMD Software (5)", "cpu": 0.0, "mem": 9.8, "status": "Running", "threads": 14},
    {"name": "Windows Input Experience", "cpu": 0.0, "mem": 8.0, "status": "Running", "threads": 9},
]


class SystemMonitor(QObject):
    updated = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.history_len = 60
        self.cpu_history = collections.deque([0.0] * self.history_len, maxlen=self.history_len)
        self.memory_history = collections.deque([0.0] * self.history_len, maxlen=self.history_len)

        # Disk, network and GPU (see services/hardware_stats.py for where the numbers come from)
        def _history():
            return collections.deque([0.0] * self.history_len, maxlen=self.history_len)
        self.disk_active_history = _history()
        self.disk_read_history = _history()       # bytes per second
        self.disk_write_history = _history()
        self.net_send_history = _history()        # bits per second
        self.net_recv_history = _history()
        self.gpu_util_history = _history()
        self.gpu_memory_history = _history()      # bytes of dedicated memory in use
        self.disk = DiskCollector()
        self.network = NetworkCollector()
        self.wifi_fetcher = WifiInfoFetcher(self)
        self.wifi_fetcher.updated.connect(self.network.set_wifi_info)
        self.gpu = GpuCollector(self)
        self.disk_stats = DiskStats()
        self.network_stats = NetworkStats()
        self.gpu_stats = GpuStats()

        # Hardware specs
        self.cpu_model = self._detect_cpu_model()
        self.base_mhz = self._detect_base_mhz()
        self.logical_cpus = os.cpu_count() or 4
        self.physical_cores = max(1, self.logical_cpus // 2)

        # CPU times tracking
        self._prev_idle = 0
        self._prev_kernel = 0
        self._prev_user = 0
        self._init_cpu_times()

        # Real/Simulated process storage
        self._processes: dict[int, ProcessInfo] = {}
        self._next_pid = 1000
        self._init_processes()

        # Cached live metrics
        self.current_cpu_percent = 5.0
        self.current_cpu_speed_ghz = 2.17
        self.total_memory_bytes = 5.7 * (1024 ** 3)
        self.available_memory_bytes = 1.3 * (1024 ** 3)
        self.used_memory_bytes = 4.4 * (1024 ** 3)
        self.memory_load_percent = 77.0

        self.threads_count = 3442
        self.handles_count = 127209
        self.process_count = len(self._processes)

        # Periodic refresh timer (1 second interval)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refresh)
        self._timer.setInterval(1000)

        # Initial refresh
        self.refresh()

    def start(self) -> None:
        if not self._timer.isActive():
            self._timer.start()
        self.gpu.start()

    def stop(self) -> None:
        self._timer.stop()
        self.gpu.stop()

    def is_running(self) -> bool:
        return self._timer.isActive()

    def _detect_cpu_model(self) -> str:
        try:
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
            name, _ = winreg.QueryValueEx(key, "ProcessorNameString")
            winreg.CloseKey(key)
            return name.strip()
        except Exception:
            return "AMD Ryzen 3 7320U with Radeon Graphics"

    def _detect_base_mhz(self) -> int:
        try:
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
            mhz, _ = winreg.QueryValueEx(key, "~MHz")
            winreg.CloseKey(key)
            return int(mhz)
        except Exception:
            return 2400

    def _init_cpu_times(self) -> None:
        try:
            idle = FILETIME()
            kernel = FILETIME()
            user = FILETIME()
            if ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
                self._prev_idle = _filetime_to_int(idle)
                self._prev_kernel = _filetime_to_int(kernel)
                self._prev_user = _filetime_to_int(user)
        except Exception:
            pass

    def _init_processes(self) -> None:
        pid = 1100
        for item in DEFAULT_PROCESSES:
            self._processes[pid] = ProcessInfo(
                pid=pid,
                name=item["name"],
                status=item["status"],
                cpu_percent=item["cpu"],
                memory_mb=item["mem"],
                threads=item["threads"],
                is_simulated=True,
            )
            pid += random.randint(120, 480)
        self._next_pid = pid + 100

    def get_uptime_string(self) -> str:
        try:
            ms = ctypes.windll.kernel32.GetTickCount64()
            td = datetime.timedelta(milliseconds=ms)
            total_seconds = int(td.total_seconds())
            days, remainder = divmod(total_seconds, 86400)
            hours, remainder = divmod(remainder, 3600)
            minutes, seconds = divmod(remainder, 60)
            return f"{days}:{hours:02d}:{minutes:02d}:{seconds:02d}"
        except Exception:
            return "0:00:34:55"

    def _sample_hardware(self) -> None:
        """Disk, network and GPU; a failure in one must never stop the others (or the refresh)."""
        try:
            self.disk_stats = d = self.disk.sample()
            self.disk_active_history.append(d.active_percent)
            self.disk_read_history.append(d.read_bps)
            self.disk_write_history.append(d.write_bps)
        except Exception:
            pass
        try:
            self.network_stats = n = self.network.sample()
            self.net_send_history.append(n.send_bps)
            self.net_recv_history.append(n.recv_bps)
            if self.network.wants_wifi_info:
                self.wifi_fetcher.refresh()
        except Exception:
            pass
        try:
            self.gpu_stats = g = self.gpu.sample(self.total_memory_bytes)
            self.gpu_util_history.append(g.utilization)
            self.gpu_memory_history.append(g.dedicated_used)
        except Exception:
            pass

    def refresh(self) -> None:
        # 1. Read real system memory via GlobalMemoryStatusEx
        try:
            mem_stat = MEMORYSTATUSEX()
            mem_stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem_stat)):
                self.total_memory_bytes = mem_stat.ullTotalPhys
                self.available_memory_bytes = mem_stat.ullAvailPhys
                self.used_memory_bytes = self.total_memory_bytes - self.available_memory_bytes
                self.memory_load_percent = float(mem_stat.dwMemoryLoad)
            else:
                self._fallback_memory()
        except Exception:
            self._fallback_memory()

        # 2. Read real system CPU via GetSystemTimes
        cpu_val = None
        try:
            idle = FILETIME()
            kernel = FILETIME()
            user = FILETIME()
            if ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
                cur_idle = _filetime_to_int(idle)
                cur_kernel = _filetime_to_int(kernel)
                cur_user = _filetime_to_int(user)

                total_diff = (cur_kernel - self._prev_kernel) + (cur_user - self._prev_user)
                idle_diff = cur_idle - self._prev_idle

                if total_diff > 0:
                    raw_cpu = 100.0 * (1.0 - idle_diff / total_diff)
                    cpu_val = max(0.5, min(100.0, raw_cpu))

                self._prev_idle = cur_idle
                self._prev_kernel = cur_kernel
                self._prev_user = cur_user
        except Exception:
            pass

        if cpu_val is None:
            # realistic variation around 6-12%
            cpu_val = max(1.0, min(100.0, self.current_cpu_percent + random.uniform(-1.5, 1.5)))

        self.current_cpu_percent = round(cpu_val, 1)
        # Calculate dynamic frequency between 1.80 and 2.40 GHz based on load
        base_ghz = self.base_mhz / 1000.0
        self.current_cpu_speed_ghz = round(max(1.6, min(base_ghz + 0.4, base_ghz * (0.85 + 0.15 * (self.current_cpu_percent / 100.0)))), 2)

        # 3. Update rolling history
        self.cpu_history.append(self.current_cpu_percent)
        self.memory_history.append(self.memory_load_percent)
        self._sample_hardware()

        # 4. Small realistic jitter for simulated processes
        updated_dict = {}
        for pid, proc in self._processes.items():
            if proc.is_simulated:
                # Idle processes stay close to 0%, active ones fluctuate naturally
                if proc.status == "Suspended":
                    new_cpu = 0.0
                elif "Task Manager" in proc.name:
                    new_cpu = round(max(0.1, min(3.5, proc.cpu_percent + random.uniform(-0.3, 0.4))), 1)
                elif "Desktop Window Manager" in proc.name or "Copilot" in proc.name:
                    new_cpu = round(max(0.0, min(2.0, proc.cpu_percent + random.uniform(-0.1, 0.1))), 1)
                elif proc.cpu_percent > 0:
                    new_cpu = round(max(0.0, proc.cpu_percent + random.uniform(-0.2, 0.2)), 1)
                else:
                    new_cpu = 0.0 if random.random() > 0.15 else 0.1

                new_mem = round(max(1.0, proc.memory_mb + random.uniform(-0.2, 0.2)), 1)
                updated_dict[pid] = proc._replace(cpu_percent=new_cpu, memory_mb=new_mem)
            else:
                updated_dict[pid] = proc

        self._processes = updated_dict
        self.process_count = len(self._processes) + random.randint(180, 230)
        self.threads_count = sum(p.threads for p in self._processes.values()) + random.randint(2800, 3200)
        self.handles_count = 120000 + random.randint(5000, 9000)

        self.updated.emit()

    def _fallback_memory(self) -> None:
        self.memory_load_percent = round(max(50.0, min(95.0, self.memory_load_percent + random.uniform(-0.5, 0.5))), 1)
        self.used_memory_bytes = (self.memory_load_percent / 100.0) * self.total_memory_bytes
        self.available_memory_bytes = self.total_memory_bytes - self.used_memory_bytes

    def get_processes(self) -> list[ProcessInfo]:
        return list(self._processes.values())

    def add_process(self, name: str, cpu: float = 0.5, memory_mb: float = 50.0, status: str = "Running") -> int:
        pid = self._next_pid
        self._next_pid += 1
        self._processes[pid] = ProcessInfo(
            pid=pid,
            name=name,
            status=status,
            cpu_percent=max(0.0, cpu),
            memory_mb=max(1.0, memory_mb),
            threads=random.randint(4, 16),
            is_simulated=True,
        )
        self.refresh()
        return pid

    def terminate_process(self, pid: int) -> bool:
        if pid in self._processes:
            del self._processes[pid]
            self.refresh()
            return True
        return False

    def toggle_efficiency_mode(self, pid: int) -> str | None:
        if pid in self._processes:
            curr = self._processes[pid]
            new_status = "Running" if curr.status == "Efficiency mode" else "Efficiency mode"
            self._processes[pid] = curr._replace(status=new_status)
            self.refresh()
            return new_status
        return None

    def toggle_suspend_process(self, pid: int) -> str | None:
        if pid in self._processes:
            curr = self._processes[pid]
            new_status = "Running" if curr.status == "Suspended" else "Suspended"
            self._processes[pid] = curr._replace(status=new_status)
            self.refresh()
            return new_status
        return None