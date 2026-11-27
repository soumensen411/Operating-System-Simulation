"""Disk, network (Wi-Fi / Ethernet) and GPU statistics for the Task Manager.

Data sources
------------
* Disk     psutil I/O counters (live on Windows, Linux and macOS).
* Network  psutil per-adapter counters; on Windows ``netsh wlan show interfaces`` (run
           asynchronously) adds the SSID, radio type and signal strength.
* GPU      Windows performance counters streamed from ``typeperf`` (works for any vendor),
           plus driver details from the registry.

Every ``*Stats`` object carries ``source``:

``live``         measured on this machine
``simulated``    invented, used only off Windows so the page can be developed and tested
``unavailable``  Windows, but the data source is missing (e.g. psutil not installed)

so the UI can say which one it is and never passes invented numbers off as real.
"""
from __future__ import annotations

import csv
import math
import os
import random
import re
import shutil
import socket
import sys
import time
from dataclasses import dataclass, field
from typing import Callable, Iterable

from PySide6.QtCore import QCoreApplication, QObject, QProcess, Signal

try:                                   # optional: without it disk/network are "unavailable"
    import psutil
except ImportError:                    # pragma: no cover - exercised only without psutil
    psutil = None

try:
    import winreg
except ImportError:                    # not Windows
    winreg = None

IS_WINDOWS = sys.platform == "win32"

LIVE, SIMULATED, UNAVAILABLE = "live", "simulated", "unavailable"


def _fallback_source() -> str:
    """Off Windows we simulate; on Windows we never invent numbers."""
    return UNAVAILABLE if IS_WINDOWS else SIMULATED


# ---------------------------------------------------------------------------
# Formatting and scaling helpers
# ---------------------------------------------------------------------------
def format_bits(bps: float) -> str:
    """Network rate the way Windows shows it: Kbps / Mbps / Gbps."""
    bps = max(0.0, bps)
    if bps >= 1e9:
        return f"{bps / 1e9:.1f} Gbps"
    if bps >= 1e6:
        return f"{bps / 1e6:.1f} Mbps"
    return f"{bps / 1e3:.1f} Kbps"


def format_bits_pair(send_bps: float, recv_bps: float) -> str:
    """Compact "S: 0.0  R: 8.0 Kbps" for the sidebar card: one shared unit for both numbers."""
    top = max(send_bps, recv_bps, 0.0)
    div, unit = (1e9, "Gbps") if top >= 1e9 else (1e6, "Mbps") if top >= 1e6 else (1e3, "Kbps")
    return f"S: {max(0.0, send_bps) / div:.1f}  R: {max(0.0, recv_bps) / div:.1f} {unit}"


def format_bytes_rate(bytes_per_s: float) -> str:
    """Disk transfer rate: KB/s, MB/s or GB/s."""
    b = max(0.0, bytes_per_s)
    if b >= 1024 ** 3:
        return f"{b / 1024 ** 3:.1f} GB/s"
    if b >= 1024 ** 2:
        return f"{b / 1024 ** 2:.1f} MB/s"
    return f"{b / 1024:.0f} KB/s"


def format_size(num_bytes: float) -> str:
    """Capacity: 512 MB, 7.9 GB, 238 GB, 1.82 TB."""
    n = max(0.0, num_bytes)
    if n >= 1024 ** 4:
        return f"{n / 1024 ** 4:.2f} TB"
    if n >= 1024 ** 3:
        gb = n / 1024 ** 3
        return f"{gb:.1f} GB" if gb < 10 else f"{gb:.0f} GB"
    return f"{n / 1024 ** 2:.0f} MB"


def nice_ceiling(value: float, floor: float = 1.0) -> float:
    """Smallest 1/2/5 x 10^k at or above ``value`` (never below ``floor``): a graph's top."""
    v = max(value, floor)
    exp = math.floor(math.log10(v))
    for m in (1, 2, 5, 10):
        top = m * 10 ** exp
        if top >= v:
            return float(top)
    return float(10 ** (exp + 1))              # pragma: no cover - unreachable


# ---------------------------------------------------------------------------
# Disk
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class DiskStats:
    label: str = "C:"
    capacity_bytes: int = 0
    used_bytes: int = 0
    active_percent: float = 0.0
    response_ms: float = 0.0
    read_bps: float = 0.0             # bytes per second
    write_bps: float = 0.0
    source: str = UNAVAILABLE


def default_system_path() -> str:
    return (os.environ.get("SystemDrive", "C:") + "\\") if IS_WINDOWS else "/"


class DiskCollector:
    """Active time, response time and transfer rates from psutil's cumulative counters."""

    def __init__(self, path: str | None = None, clock: Callable[[], float] = time.monotonic):
        self.path = path or default_system_path()
        self.label = self.path.rstrip("\\/") or "/"
        self._clock = clock
        self._prev = None
        self._prev_t = 0.0
        self._sim_active = 3.0

    # kept separate so tests can feed fake counters
    def _read_counters(self):
        if psutil is None:
            return None
        try:
            return psutil.disk_io_counters()
        except Exception:
            return None

    def _usage(self) -> tuple[int, int]:
        try:
            u = shutil.disk_usage(self.path)
            return int(u.total), int(u.used)
        except OSError:
            return 0, 0

    def sample(self) -> DiskStats:
        total, used = self._usage()
        counters = self._read_counters()
        now = self._clock()
        if counters is None:
            return self._fallback(total, used)

        prev, prev_t = self._prev, self._prev_t
        self._prev, self._prev_t = counters, now
        if prev is None or now <= prev_t:
            return DiskStats(self.label, total, used, source=LIVE)

        dt = now - prev_t
        d = lambda attr: max(0, getattr(counters, attr, 0) - getattr(prev, attr, 0))  # noqa: E731
        busy = getattr(counters, "busy_time", None)
        if busy is not None:                                  # Linux: true busy time
            busy_ms = max(0, busy - getattr(prev, "busy_time", 0))
        else:                                                  # Windows: time spent in I/O
            busy_ms = d("read_time") + d("write_time")
        ops = d("read_count") + d("write_count")
        io_ms = d("read_time") + d("write_time")
        return DiskStats(
            label=self.label, capacity_bytes=total, used_bytes=used,
            active_percent=max(0.0, min(100.0, 100.0 * busy_ms / (dt * 1000.0))),
            response_ms=(io_ms / ops) if ops else 0.0,
            read_bps=d("read_bytes") / dt, write_bps=d("write_bytes") / dt, source=LIVE)

    def _fallback(self, total: int, used: int) -> DiskStats:
        if _fallback_source() == UNAVAILABLE:
            return DiskStats(self.label, total, used, source=UNAVAILABLE)
        self._sim_active = max(0.0, min(100.0, self._sim_active + random.uniform(-2, 2.5)))
        return DiskStats(
            self.label, total or 256 * 1024 ** 3, used or 120 * 1024 ** 3, self._sim_active,
            round(random.uniform(0.3, 2.0), 1), random.uniform(0, 4e6), random.uniform(0, 3e6),
            SIMULATED)


# ---------------------------------------------------------------------------
# Network
# ---------------------------------------------------------------------------
_VIRTUAL = re.compile(
    r"(vethernet|virtual|vmware|vbox|virtualbox|loopback|bluetooth|docker|veth|br-|"
    r"tailscale|vpn|tun\d|tap\d|isatap|teredo|pseudo|hyper-v|wsl)", re.I)
_WIFI = re.compile(r"(wi-?fi|wlan|wireless|802\.11|^wl[a-z]*\d)", re.I)


def classify_adapter(name: str) -> str:
    return "Wi-Fi" if _WIFI.search(name) else "Ethernet" if re.search(
        r"(ethernet|^eth\d|^en[a-z]*\d|local area)", name, re.I) else "Network"


def is_virtual_adapter(name: str) -> bool:
    return bool(_VIRTUAL.search(name)) or name == "lo"


@dataclass(frozen=True)
class AdapterCandidate:
    name: str
    is_up: bool
    has_ipv4: bool
    total_bytes: int = 0


def pick_adapter(candidates: Iterable[AdapterCandidate]) -> str | None:
    """The adapter Task Manager should show: connected, real, and busiest (Wi-Fi on a tie)."""
    real = [c for c in candidates if c.is_up and not is_virtual_adapter(c.name)]
    usable = [c for c in real if c.has_ipv4] or real
    if not usable:
        return None
    best = max(usable, key=lambda c: (c.total_bytes, classify_adapter(c.name) == "Wi-Fi"))
    return best.name


@dataclass(frozen=True)
class WifiInfo:
    name: str
    description: str
    connected: bool
    ssid: str
    radio: str
    signal_percent: int | None
    receive_mbps: float | None
    transmit_mbps: float | None


def parse_netsh_wlan(text: str) -> WifiInfo | None:
    """Parse ``netsh wlan show interfaces`` (English output). None if it can't be understood."""
    fields: dict[str, str] = {}
    for line in text.splitlines():
        m = re.match(r"^\s*([^:]+?)\s*:\s*(.*?)\s*$", line)
        if m:
            fields.setdefault(m.group(1).strip().lower(), m.group(2))   # first interface only
    state = fields.get("state")
    if state is None:
        return None

    def number(key: str, pattern: str = r"[\d.]+") -> float | None:
        m = re.match(pattern, fields.get(key, ""))
        return float(m.group(0)) if m else None

    signal = number("signal", r"\d+")
    return WifiInfo(
        name=fields.get("name", ""), description=fields.get("description", ""),
        connected=state.strip().lower() == "connected", ssid=fields.get("ssid", ""),
        radio=fields.get("radio type", ""),
        signal_percent=int(signal) if signal is not None else None,
        receive_mbps=number("receive rate (mbps)"), transmit_mbps=number("transmit rate (mbps)"))


def _decode(data: bytes) -> str:
    for enc in ("oem", "utf-8"):               # netsh writes in the console (OEM) code page
        try:
            return data.decode(enc, errors="replace")
        except LookupError:
            continue
    return data.decode("latin-1", errors="replace")   # pragma: no cover


class WifiInfoFetcher(QObject):
    """Runs ``netsh wlan show interfaces`` without blocking the UI thread (Windows only)."""

    updated = Signal(object)                    # WifiInfo | None

    def __init__(self, parent=None, program: str = "netsh",
                 args: list[str] | None = None, min_interval: float = 10.0):
        super().__init__(parent)
        self._program = program
        self._args = args if args is not None else ["wlan", "show", "interfaces"]
        self._min_interval = min_interval
        self._last = -1e9
        self._process: QProcess | None = None

    def refresh(self, force: bool = False) -> None:
        if not (IS_WINDOWS or force):
            return
        now = time.monotonic()
        if self._process is not None or (not force and now - self._last < self._min_interval):
            return
        self._last = now
        proc = QProcess(self)
        proc.finished.connect(self._on_finished)
        proc.errorOccurred.connect(self._on_error)
        self._process = proc
        proc.start(self._program, self._args)

    def _on_finished(self, *_):
        proc, self._process = self._process, None
        if proc is None:
            return
        text = _decode(bytes(proc.readAllStandardOutput().data()))
        proc.deleteLater()
        self.updated.emit(parse_netsh_wlan(text))

    def _on_error(self, *_):
        proc = self._process
        if proc is not None and proc.state() == QProcess.NotRunning:
            self._process = None
            proc.deleteLater()
            self.updated.emit(None)


@dataclass(frozen=True)
class NetworkStats:
    kind: str = "Network"                      # Wi-Fi / Ethernet / Network
    adapter: str = ""
    description: str = ""
    ipv4: str = ""
    ipv6: str = ""
    send_bps: float = 0.0                      # bits per second
    recv_bps: float = 0.0
    link_mbps: float = 0.0
    ssid: str = ""
    signal_percent: int | None = None
    radio: str = ""
    connected: bool = False
    source: str = UNAVAILABLE


def _psutil_network_provider():
    """(if_stats, if_addrs, per-adapter I/O counters) from psutil."""
    return psutil.net_if_stats(), psutil.net_if_addrs(), psutil.net_io_counters(pernic=True)


class NetworkCollector:
    def __init__(self, provider: Callable | None = None,
                 clock: Callable[[], float] = time.monotonic):
        self._provider = provider or (_psutil_network_provider if psutil else None)
        self._clock = clock
        self._adapter: str | None = None
        self._prev: tuple[int, int] | None = None
        self._prev_t = 0.0
        self._wifi: WifiInfo | None = None
        self._sim = (20_000.0, 60_000.0)

    def set_wifi_info(self, info: WifiInfo | None) -> None:
        self._wifi = info

    @property
    def wants_wifi_info(self) -> bool:
        return self._adapter is not None and classify_adapter(self._adapter) == "Wi-Fi"

    def sample(self) -> NetworkStats:
        if self._provider is None:
            return self._fallback()
        try:
            if_stats, if_addrs, io = self._provider()
        except Exception:
            return self._fallback()

        candidates = []
        for name, st in if_stats.items():
            addrs = if_addrs.get(name, [])
            has_v4 = any(a.family == socket.AF_INET and not a.address.startswith(("127.", "169.254."))
                         for a in addrs)
            c = io.get(name)
            candidates.append(AdapterCandidate(
                name, bool(st.isup), has_v4, (c.bytes_sent + c.bytes_recv) if c else 0))
        keep = next((c for c in candidates if c.name == self._adapter and c.is_up), None)
        chosen = keep.name if keep else pick_adapter(candidates)
        if chosen != self._adapter:
            self._adapter, self._prev = chosen, None
        if chosen is None:
            return NetworkStats(source=LIVE)

        counters = io.get(chosen)
        now = self._clock()
        send = recv = 0.0
        if counters is not None and self._prev is not None and now > self._prev_t:
            dt = now - self._prev_t
            send = max(0, counters.bytes_sent - self._prev[0]) * 8 / dt
            recv = max(0, counters.bytes_recv - self._prev[1]) * 8 / dt
        if counters is not None:
            self._prev, self._prev_t = (counters.bytes_sent, counters.bytes_recv), now

        addrs = if_addrs.get(chosen, [])
        v4 = next((a.address for a in addrs if a.family == socket.AF_INET), "")
        v6 = next((a.address.split("%")[0] for a in addrs if a.family == socket.AF_INET6), "")
        kind = classify_adapter(chosen)
        wifi = self._wifi if kind == "Wi-Fi" else None
        return NetworkStats(
            kind=kind, adapter=chosen, description=wifi.description if wifi else "",
            ipv4=v4, ipv6=v6, send_bps=send, recv_bps=recv,
            link_mbps=float(getattr(if_stats[chosen], "speed", 0) or 0),
            ssid=wifi.ssid if wifi and wifi.connected else "",
            signal_percent=wifi.signal_percent if wifi and wifi.connected else None,
            radio=wifi.radio if wifi else "", connected=bool(if_stats[chosen].isup), source=LIVE)

    def _fallback(self) -> NetworkStats:
        if _fallback_source() == UNAVAILABLE:
            return NetworkStats(source=UNAVAILABLE)
        send, recv = (max(0.0, v * random.uniform(0.6, 1.5)) for v in self._sim)
        return NetworkStats("Wi-Fi", "Wi-Fi", "Simulated wireless adapter", "192.168.1.23",
                            "fe80::1", send, recv, 866.0, "Simulated network", 85, "802.11ax",
                            True, SIMULATED)


# ---------------------------------------------------------------------------
# GPU
# ---------------------------------------------------------------------------
GPU_COUNTERS = [
    r"\GPU Engine(*)\Utilization Percentage",
    r"\GPU Adapter Memory(*)\Dedicated Usage",
    r"\GPU Adapter Memory(*)\Shared Usage",
]
_COUNTER_PATH = re.compile(r"^\\\\[^\\]+\\([^(\\]+)\(([^)]*)\)\\(.+)$")
_DISPLAY_CLASS = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"


@dataclass(frozen=True)
class GpuInfo:
    name: str = "GPU"
    driver_version: str = ""
    driver_date: str = ""
    dedicated_bytes: int = 0


def read_gpu_info() -> list[GpuInfo]:
    """Display adapters from the registry (Windows); empty elsewhere."""
    if winreg is None:
        return []
    found: list[GpuInfo] = []
    try:
        root = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, _DISPLAY_CLASS)
    except OSError:
        return []
    with root:
        for i in range(32):
            try:
                key = winreg.OpenKey(root, f"{i:04d}")
            except OSError:
                continue
            with key:
                def value(name, _key=key):
                    try:
                        return winreg.QueryValueEx(_key, name)[0]
                    except OSError:
                        return None
                desc = value("DriverDesc")
                if not desc or re.search(r"basic|remote display", str(desc), re.I):
                    continue
                mem = value("HardwareInformation.qwMemorySize")
                if mem is None:
                    mem = value("HardwareInformation.MemorySize")
                if isinstance(mem, (bytes, bytearray)):
                    mem = int.from_bytes(mem, "little")
                found.append(GpuInfo(str(desc), str(value("DriverVersion") or ""),
                                     str(value("DriverDate") or ""), int(mem or 0)))
    return found


@dataclass(frozen=True)
class GpuSample:
    utilization: float = 0.0
    engines: dict = field(default_factory=dict)
    dedicated_used: float = 0.0
    shared_used: float = 0.0


def parse_typeperf_header(columns: list[str]) -> list[tuple[str, str, str] | None]:
    """(object, instance, counter) for each data column; None for ones we can't read."""
    out = []
    for col in columns[1:]:
        m = _COUNTER_PATH.match(col.strip())
        out.append(m.groups() if m else None)
    return out


def aggregate_gpu_row(header: list, row: list[str]) -> GpuSample:
    """Task Manager's rule: sum each engine type over all processes, report the busiest."""
    engines: dict[str, float] = {}
    dedicated = shared = 0.0
    for meta, cell in zip(header, row[1:]):
        if meta is None:
            continue
        try:
            v = float(cell)
        except ValueError:
            continue
        obj, inst, counter = meta
        if obj == "GPU Engine" and counter.startswith("Utilization"):
            eng = inst.rsplit("engtype_", 1)[-1] if "engtype_" in inst else inst
            engines[eng] = engines.get(eng, 0.0) + v
        elif obj == "GPU Adapter Memory":
            if counter == "Dedicated Usage":
                dedicated += v
            elif counter == "Shared Usage":
                shared += v
    util = max(0.0, min(100.0, max(engines.values(), default=0.0)))
    return GpuSample(util, engines, dedicated, shared)


class GpuCounterStream(QObject):
    """``typeperf`` emitting a CSV row per second, relaunched whenever it ends.

    typeperf expands the ``(*)`` wildcards once at start-up, so it is asked for a limited
    number of samples (``-sc``) and relaunched, which picks up GPU engines of processes that
    started later. A limited run also means a crashed app can't leave it running forever.
    A run that ends before producing any sample is reported through ``failed`` and not
    relaunched (typical on a localized Windows, whose counter names differ).
    """

    sample = Signal(object)                     # GpuSample
    failed = Signal(str)

    def __init__(self, parent=None, program: str = "typeperf",
                 args: list[str] | None = None, sample_count: int = 45):
        super().__init__(parent)
        self._program = program
        self._args = args if args is not None else (
            GPU_COUNTERS + ["-si", "1", "-sc", str(sample_count)])
        self._process: QProcess | None = None
        self._buffer = ""
        self._header: list | None = None
        self._got_sample = False
        self._wanted = False

    @property
    def is_running(self) -> bool:
        return self._process is not None and self._process.state() != QProcess.NotRunning

    def start(self) -> None:
        self._wanted = True
        if self._process is None:
            self._launch()

    def stop(self) -> None:
        self._wanted = False
        proc, self._process = self._process, None
        if proc is None:
            return
        for sig in (proc.readyReadStandardOutput, proc.finished, proc.errorOccurred):
            try:
                sig.disconnect()
            except (RuntimeError, TypeError):
                pass
        if proc.state() != QProcess.NotRunning:
            proc.kill()
            proc.waitForFinished(500)
        proc.deleteLater()

    def _launch(self) -> None:
        self._buffer, self._header = "", None
        proc = QProcess(self)
        proc.readyReadStandardOutput.connect(self._on_ready)
        proc.finished.connect(self._on_finished)
        proc.errorOccurred.connect(self._on_error)
        self._process = proc
        proc.start(self._program, self._args)

    def _on_ready(self) -> None:
        if self._process is None:
            return
        self._buffer += _decode(bytes(self._process.readAllStandardOutput().data()))
        *lines, self._buffer = self._buffer.split("\n")
        for line in lines:
            self._handle(line)

    def _handle(self, line: str) -> None:
        line = line.strip()
        if not line:
            return
        try:
            row = next(csv.reader([line]))
        except (csv.Error, StopIteration):
            return
        if row and row[0].startswith("(PDH-CSV"):
            self._header = parse_typeperf_header(row)
            return
        if self._header is None or len(row) < 2 or len(row) - 1 != len(self._header):
            return                                   # status line or a row for another header
        self._got_sample = True
        self.sample.emit(aggregate_gpu_row(self._header, row))

    def _on_finished(self, *_) -> None:
        proc, self._process = self._process, None
        if proc is not None:
            self._buffer += _decode(bytes(proc.readAllStandardOutput().data())) + "\n"
            *lines, self._buffer = self._buffer.split("\n")
            for line in lines:
                self._handle(line)
            proc.deleteLater()
        if not self._wanted:
            return
        if self._got_sample:
            self._launch()                           # normal end of a limited run
        else:
            self.failed.emit("typeperf produced no GPU data (counters unavailable or localized)")

    def _on_error(self, *_) -> None:
        proc = self._process
        if proc is not None and proc.state() == QProcess.NotRunning:
            self._process = None
            proc.deleteLater()
            if self._wanted:
                self.failed.emit("typeperf could not be started")


@dataclass(frozen=True)
class GpuStats:
    name: str = "GPU"
    driver_version: str = ""
    driver_date: str = ""
    dedicated_total: int = 0
    shared_total: int = 0
    utilization: float = 0.0
    busiest_engine: str = ""
    dedicated_used: float = 0.0
    shared_used: float = 0.0
    source: str = UNAVAILABLE


class GpuCollector(QObject):
    """Latest GPU figures; live data goes stale after ``stale_after`` seconds."""

    def __init__(self, parent=None, stream: GpuCounterStream | None = None,
                 info: GpuInfo | None = None, stale_after: float = 5.0,
                 clock: Callable[[], float] = time.monotonic):
        super().__init__(parent)
        if info is None:
            adapters = read_gpu_info()
            info = adapters[0] if adapters else GpuInfo()
        self.info = info
        self.stream = stream if stream is not None else (
            GpuCounterStream(self) if IS_WINDOWS else None)
        self._stale_after = stale_after
        self._clock = clock
        self._last: GpuSample | None = None
        self._last_t = -1e9
        self._sim_util = 4.0
        if self.stream is not None:
            self.stream.sample.connect(self._on_sample)
            app = QCoreApplication.instance()
            if app is not None:
                app.aboutToQuit.connect(self.stop)

    def _on_sample(self, sample: GpuSample) -> None:
        self._last, self._last_t = sample, self._clock()

    def start(self) -> None:
        if self.stream is not None:
            self.stream.start()

    def stop(self) -> None:
        if self.stream is not None:
            self.stream.stop()

    def sample(self, total_ram_bytes: float = 0.0) -> GpuStats:
        """``total_ram_bytes``: Windows lets the GPU share up to half of system memory."""
        shared_total = int(total_ram_bytes / 2)
        base = dict(name=self.info.name, driver_version=self.info.driver_version,
                    driver_date=self.info.driver_date, dedicated_total=self.info.dedicated_bytes,
                    shared_total=shared_total)
        if self._last is not None and self._clock() - self._last_t <= self._stale_after:
            s = self._last
            busiest = max(s.engines, key=s.engines.get) if s.engines else ""
            return GpuStats(**base, utilization=s.utilization, busiest_engine=busiest,
                            dedicated_used=s.dedicated_used, shared_used=s.shared_used,
                            source=LIVE)
        if _fallback_source() == UNAVAILABLE:
            return GpuStats(**base, source=UNAVAILABLE)
        self._sim_util = max(0.0, min(100.0, self._sim_util + random.uniform(-2, 2.5)))
        base["name"] = "Simulated GPU"
        base["dedicated_total"] = base["dedicated_total"] or 512 * 1024 ** 2
        return GpuStats(**base, utilization=self._sim_util, busiest_engine="3D",
                        dedicated_used=base["dedicated_total"] * 0.3,
                        shared_used=shared_total * 0.05, source=SIMULATED)