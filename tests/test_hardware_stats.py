"""Disk, network and GPU statistics: parsers, collectors, process streaming and the page."""
import socket
import sys
import textwrap
from collections import namedtuple

import pytest
from PySide6.QtCore import QObject, Signal

from services import hardware_stats as hw

# ── Formatting ──────────────────────────────────────────────────────


def test_format_bits():
    assert hw.format_bits(0) == "0.0 Kbps"
    assert hw.format_bits(8_000) == "8.0 Kbps"
    assert hw.format_bits(999_999) == "1000.0 Kbps"
    assert hw.format_bits(1_500_000) == "1.5 Mbps"
    assert hw.format_bits(2_000_000_000) == "2.0 Gbps"
    assert hw.format_bits(-5) == "0.0 Kbps"


def test_format_bits_pair_shares_one_unit():
    assert hw.format_bits_pair(0, 8_000) == "S: 0.0  R: 8.0 Kbps"
    assert hw.format_bits_pair(500_000, 2_500_000) == "S: 0.5  R: 2.5 Mbps"


def test_format_bytes_rate_and_size():
    assert hw.format_bytes_rate(0) == "0 KB/s"
    assert hw.format_bytes_rate(2048) == "2 KB/s"
    assert hw.format_bytes_rate(5 * 1024 ** 2) == "5.0 MB/s"
    assert hw.format_bytes_rate(3 * 1024 ** 3) == "3.0 GB/s"
    assert hw.format_size(512 * 1024 ** 2) == "512 MB"
    assert hw.format_size(7.9 * 1024 ** 3) == "7.9 GB"
    assert hw.format_size(238 * 1024 ** 3) == "238 GB"
    assert hw.format_size(2 * 1024 ** 4) == "2.00 TB"


@pytest.mark.parametrize("value,floor,expected", [
    (0, 100, 100), (99, 100, 100), (101, 100, 200), (240, 100, 500), (501, 100, 1000),
    (3.2e6, 1e5, 5e6), (1e6, 1e5, 1e6), (7, 1, 10)])
def test_nice_ceiling(value, floor, expected):
    assert hw.nice_ceiling(value, floor) == expected


# ── netsh output ────────────────────────────────────────────────────
NETSH_CONNECTED = """
There is 1 interface on the system:

    Name                   : Wi-Fi
    Description            : MediaTek Wi-Fi 6 MT7921 Wireless LAN Card
    GUID                   : 11111111-2222-3333-4444-555555555555
    Physical address       : aa:bb:cc:dd:ee:ff
    State                  : connected
    SSID                   : HomeNet
    BSSID                  : 11:22:33:44:55:66
    Network type           : Infrastructure
    Radio type             : 802.11ax
    Authentication         : WPA2-Personal
    Channel                : 36
    Receive rate (Mbps)    : 866.7
    Transmit rate (Mbps)   : 573.5
    Signal                 : 91%
    Profile                : HomeNet
"""


def test_parse_netsh_connected():
    info = hw.parse_netsh_wlan(NETSH_CONNECTED)
    assert info.connected and info.name == "Wi-Fi"
    assert info.ssid == "HomeNet"                       # not the BSSID line
    assert info.radio == "802.11ax" and info.signal_percent == 91
    assert (info.receive_mbps, info.transmit_mbps) == (866.7, 573.5)
    assert info.description.startswith("MediaTek")


def test_parse_netsh_disconnected_and_unparseable():
    off = hw.parse_netsh_wlan("    Name : Wi-Fi\n    State : disconnected\n")
    assert off is not None and not off.connected and off.ssid == "" and off.signal_percent is None
    assert hw.parse_netsh_wlan("") is None
    assert hw.parse_netsh_wlan("The Wireless AutoConfig Service (wlansvc) is not running.") is None
    assert hw.parse_netsh_wlan("    Name : WLAN\n    Zustand : verbunden\n") is None   # localized


def test_parse_netsh_uses_first_interface_only():
    two = NETSH_CONNECTED + NETSH_CONNECTED.replace("Wi-Fi", "Wi-Fi 2").replace("HomeNet", "Other")
    assert hw.parse_netsh_wlan(two).ssid == "HomeNet"


# ── Adapter selection ───────────────────────────────────────────────
@pytest.mark.parametrize("name,kind", [
    ("Wi-Fi", "Wi-Fi"), ("WLAN", "Wi-Fi"), ("wlp3s0", "Wi-Fi"), ("Wireless Network Connection", "Wi-Fi"),
    ("Ethernet", "Ethernet"), ("Ethernet 2", "Ethernet"), ("eth0", "Ethernet"),
    ("enp0s3", "Ethernet"), ("Local Area Connection", "Ethernet"), ("Cellular", "Network")])
def test_classify_adapter(name, kind):
    assert hw.classify_adapter(name) == kind


def test_virtual_adapters_are_ignored():
    for name in ("vEthernet (WSL)", "Loopback Pseudo-Interface 1", "lo", "docker0",
                 "VMware Network Adapter VMnet8", "Bluetooth Network Connection", "br-1234"):
        assert hw.is_virtual_adapter(name), name
    assert not hw.is_virtual_adapter("Wi-Fi") and not hw.is_virtual_adapter("Ethernet")


def test_pick_adapter():
    C = hw.AdapterCandidate
    cands = [C("Loopback Pseudo-Interface 1", True, True, 10**9), C("vEthernet (WSL)", True, True, 10**9),
             C("Ethernet", False, True, 5), C("Wi-Fi", True, True, 100), C("Ethernet 2", True, False, 999)]
    assert hw.pick_adapter(cands) == "Wi-Fi"                 # only real, up, with an IPv4 address
    both = [C("Ethernet", True, True, 500), C("Wi-Fi", True, True, 100)]
    assert hw.pick_adapter(both) == "Ethernet"               # busiest wins
    assert hw.pick_adapter([C("Ethernet", True, True, 0), C("Wi-Fi", True, True, 0)]) == "Wi-Fi"
    assert hw.pick_adapter([C("Ethernet", False, True, 0)]) is None
    assert hw.pick_adapter([]) is None
    assert hw.pick_adapter([C("Ethernet", True, False, 1)]) == "Ethernet"   # up, no IPv4 yet


# ── Disk collector ──────────────────────────────────────────────────
class Clock:
    def __init__(self, *times):
        self.times = list(times)

    def __call__(self):
        return self.times.pop(0)


Linux = namedtuple("Linux", "read_count write_count read_bytes write_bytes read_time write_time busy_time")
Windows = namedtuple("Windows", "read_count write_count read_bytes write_bytes read_time write_time")


def disk_with(monkeypatch, counters, times, tmp_path):
    c = hw.DiskCollector(path=str(tmp_path), clock=Clock(*times))
    feed = list(counters)
    monkeypatch.setattr(c, "_read_counters", lambda: feed.pop(0))
    return c


def test_disk_rates_with_linux_busy_time(monkeypatch, tmp_path):
    c = disk_with(monkeypatch, [Linux(0, 0, 0, 0, 0, 0, 0),
                                Linux(10, 10, 2_000_000, 1_000_000, 100, 300, 500)],
                  [0.0, 2.0], tmp_path)
    assert c.sample().source == hw.LIVE                     # first sample: nothing to diff yet
    s = c.sample()
    assert s.read_bps == 1_000_000 and s.write_bps == 500_000       # bytes / 2 s
    assert s.active_percent == 25.0                                 # 500 ms busy of 2000 ms
    assert s.response_ms == 20.0                                    # 400 ms over 20 operations
    assert s.capacity_bytes > 0 and s.used_bytes > 0 and s.source == hw.LIVE


def test_disk_active_time_from_io_time_on_windows_style_counters(monkeypatch, tmp_path):
    c = disk_with(monkeypatch, [Windows(0, 0, 0, 0, 0, 0), Windows(4, 0, 0, 0, 400, 0)],
                  [0.0, 2.0], tmp_path)
    c.sample()
    s = c.sample()
    assert s.active_percent == 20.0 and s.response_ms == 100.0      # 400/2000 ; 400 ms / 4 ops


def test_disk_active_time_is_capped_and_never_negative(monkeypatch, tmp_path):
    c = disk_with(monkeypatch, [Linux(0, 0, 0, 0, 0, 0, 0), Linux(1, 1, 0, 0, 0, 0, 99_999),
                                Linux(0, 0, 0, 0, 0, 0, 0)], [0.0, 1.0, 2.0], tmp_path)
    c.sample()
    assert c.sample().active_percent == 100.0
    s = c.sample()                                          # counters went backwards (wrap/reset)
    assert s.active_percent == 0.0 and s.read_bps == 0.0


def test_disk_without_counters_is_simulated_off_windows_and_unavailable_on_windows(
        monkeypatch, tmp_path):
    c = hw.DiskCollector(path=str(tmp_path))
    monkeypatch.setattr(c, "_read_counters", lambda: None)
    monkeypatch.setattr(hw, "IS_WINDOWS", False)
    s = c.sample()
    assert s.source == hw.SIMULATED and 0 <= s.active_percent <= 100
    monkeypatch.setattr(hw, "IS_WINDOWS", True)
    s = c.sample()
    assert s.source == hw.UNAVAILABLE and s.active_percent == 0 and s.read_bps == 0


def test_disk_without_psutil(monkeypatch, tmp_path):
    monkeypatch.setattr(hw, "psutil", None)
    monkeypatch.setattr(hw, "IS_WINDOWS", True)
    assert hw.DiskCollector(path=str(tmp_path)).sample().source == hw.UNAVAILABLE


# ── Network collector ───────────────────────────────────────────────
St = namedtuple("St", "isup speed")
Addr = namedtuple("Addr", "family address")
Io = namedtuple("Io", "bytes_sent bytes_recv")


def provider_for(frames):
    frames = list(frames)
    return lambda: frames.pop(0)


def frame(wifi_io, eth_io=(0, 0)):
    stats = {"Loopback Pseudo-Interface 1": St(True, 0), "vEthernet (WSL)": St(True, 10000),
             "Wi-Fi": St(True, 866), "Ethernet": St(False, 0)}
    addrs = {"Loopback Pseudo-Interface 1": [Addr(socket.AF_INET, "127.0.0.1")],
             "vEthernet (WSL)": [Addr(socket.AF_INET, "172.20.0.1")],
             "Wi-Fi": [Addr(socket.AF_INET6, "fe80::1%12"), Addr(socket.AF_INET, "192.168.1.23")],
             "Ethernet": [Addr(socket.AF_INET, "169.254.3.4")]}
    io = {"Loopback Pseudo-Interface 1": Io(10**9, 10**9), "vEthernet (WSL)": Io(10**9, 10**9),
          "Wi-Fi": Io(*wifi_io), "Ethernet": Io(*eth_io)}
    return stats, addrs, io


def test_network_rates_and_addresses():
    n = hw.NetworkCollector(provider_for([frame((1000, 5000)), frame((51_000, 255_000))]),
                            clock=Clock(0.0, 2.0))
    first = n.sample()
    assert first.adapter == "Wi-Fi" and first.kind == "Wi-Fi" and first.send_bps == 0
    s = n.sample()
    assert s.recv_bps == 1_000_000 and s.send_bps == 200_000       # (bytes x 8) / 2 s
    assert s.ipv4 == "192.168.1.23" and s.ipv6 == "fe80::1"        # IPv6 scope id removed
    assert s.link_mbps == 866 and s.connected and s.source == hw.LIVE


def test_network_merges_wifi_details_only_for_wifi():
    info = hw.WifiInfo("Wi-Fi", "MediaTek card", True, "HomeNet", "802.11ax", 80, 866.0, 573.0)
    n = hw.NetworkCollector(provider_for([frame((0, 0)), frame((0, 0))]), clock=Clock(0.0, 1.0))
    n.set_wifi_info(info)
    s = n.sample()
    assert (s.ssid, s.signal_percent, s.radio, s.description) == (
        "HomeNet", 80, "802.11ax", "MediaTek card")
    assert n.wants_wifi_info
    n.set_wifi_info(hw.WifiInfo("Wi-Fi", "", False, "", "", None, None, None))
    s = n.sample()
    assert s.ssid == "" and s.signal_percent is None                # disconnected: no stale SSID


def test_network_counter_reset_does_not_go_negative():
    n = hw.NetworkCollector(provider_for([frame((9000, 9000)), frame((100, 100))]),
                            clock=Clock(0.0, 1.0))
    n.sample()
    s = n.sample()
    assert s.send_bps == 0 and s.recv_bps == 0


def test_network_without_adapter_or_provider(monkeypatch):
    down = ({"Ethernet": St(False, 0)}, {}, {})
    assert hw.NetworkCollector(provider_for([down])).sample().adapter == ""
    monkeypatch.setattr(hw, "IS_WINDOWS", False)
    assert hw.NetworkCollector(provider=None).sample().source in (hw.LIVE, hw.SIMULATED)
    c = hw.NetworkCollector(lambda: (_ for _ in ()).throw(RuntimeError("boom")))
    assert c.sample().source == hw.SIMULATED
    monkeypatch.setattr(hw, "IS_WINDOWS", True)
    assert c.sample().source == hw.UNAVAILABLE


# ── GPU counters ────────────────────────────────────────────────────
HEADER = ['(PDH-CSV 4.0)',
          r'\\PC\GPU Engine(pid_10_luid_0x0_0xA_phys_0_eng_0_engtype_3D)\Utilization Percentage',
          r'\\PC\GPU Engine(pid_20_luid_0x0_0xA_phys_0_eng_0_engtype_3D)\Utilization Percentage',
          r'\\PC\GPU Engine(pid_10_luid_0x0_0xA_phys_0_eng_1_engtype_Copy)\Utilization Percentage',
          r'\\PC\GPU Adapter Memory(luid_0x0_0xA_phys_0)\Dedicated Usage',
          r'\\PC\GPU Adapter Memory(luid_0x0_0xA_phys_0)\Shared Usage',
          r'\\PC\Processor(_Total)\% Idle Time']


def test_gpu_header_parsing():
    meta = hw.parse_typeperf_header(HEADER)
    assert meta[0] == ("GPU Engine", "pid_10_luid_0x0_0xA_phys_0_eng_0_engtype_3D", "Utilization Percentage")
    assert meta[3][0] == "GPU Adapter Memory" and meta[3][2] == "Dedicated Usage"
    assert hw.parse_typeperf_header(["(PDH-CSV 4.0)", "garbage"]) == [None]


def test_gpu_aggregation_sums_per_engine_type_then_takes_busiest():
    header = hw.parse_typeperf_header(HEADER)
    s = hw.aggregate_gpu_row(header, ["t", "30", "25", "70", "1048576", "2097152", "99"])
    assert s.engines == {"3D": 55.0, "Copy": 70.0}          # processes added together per engine
    assert s.utilization == 70.0                            # the busiest engine, as Task Manager does
    assert s.dedicated_used == 1048576 and s.shared_used == 2097152


def test_gpu_aggregation_edge_cases():
    header = hw.parse_typeperf_header(HEADER)
    assert hw.aggregate_gpu_row(header, ["t", "80", "70", "0", "0", "0", "0"]).utilization == 100.0
    s = hw.aggregate_gpu_row(header, ["t", "", " ", "x", "5", "-", "1"])      # unreadable cells
    assert s.utilization == 0.0 and s.engines == {} and s.dedicated_used == 5.0
    assert hw.aggregate_gpu_row([], ["t"]).utilization == 0.0


class FakeWinreg:
    HKEY_LOCAL_MACHINE = object()

    class Key:
        def __init__(self, values=None, children=None):
            self.values, self.children = values or {}, children or {}

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def __init__(self, root):
        self.root = root

    def OpenKey(self, parent, sub):
        if parent is self.HKEY_LOCAL_MACHINE:
            return self.root
        if sub in parent.children:
            return parent.children[sub]
        raise OSError(sub)

    def QueryValueEx(self, key, name):
        if name in key.values:
            return key.values[name], 1
        raise OSError(name)


def test_read_gpu_info_from_registry(monkeypatch):
    K = FakeWinreg.Key
    root = K(children={
        "0000": K({"DriverDesc": "AMD Radeon(TM) Graphics", "DriverVersion": "31.0.21924.61",
                   "DriverDate": "11-14-2023", "HardwareInformation.qwMemorySize": 536870912}),
        "0001": K({"DriverDesc": "Microsoft Basic Display Adapter"}),
        "0003": K({"DriverDesc": "NVIDIA GeForce RTX",
                   "HardwareInformation.MemorySize": (2 * 1024 ** 3).to_bytes(4, "little")}),
        "0004": K({}),                                           # no description: skipped
    })
    monkeypatch.setattr(hw, "winreg", FakeWinreg(root))
    gpus = hw.read_gpu_info()
    assert [g.name for g in gpus] == ["AMD Radeon(TM) Graphics", "NVIDIA GeForce RTX"]
    assert gpus[0].driver_version == "31.0.21924.61" and gpus[0].dedicated_bytes == 536870912
    assert gpus[1].dedicated_bytes == 2 * 1024 ** 3            # 4-byte binary form


def test_read_gpu_info_without_registry(monkeypatch):
    monkeypatch.setattr(hw, "winreg", None)
    assert hw.read_gpu_info() == []
    monkeypatch.setattr(hw, "winreg", FakeWinreg(None))
    monkeypatch.setattr(FakeWinreg, "OpenKey", lambda self, p, s: (_ for _ in ()).throw(OSError()))
    assert hw.read_gpu_info() == []


# ── Streaming real subprocesses ─────────────────────────────────────
TYPEPERF_LIKE = textwrap.dedent(r'''
    import sys, time
    print('"(PDH-CSV 4.0)","\\\\PC\\GPU Engine(pid_1_luid_0_phys_0_eng_0_engtype_3D)\\Utilization Percentage",'
          '"\\\\PC\\GPU Adapter Memory(luid_0_phys_0)\\Dedicated Usage"', flush=True)
    print('"The command completed successfully."', flush=True)
    print('"11/26/2026 12:00:00.000","42.5","1048576"', flush=True)
    if len(sys.argv) > 1 and sys.argv[1] == "hang":
        time.sleep(60)
''')


def script(tmp_path, body=TYPEPERF_LIKE):
    f = tmp_path / "fake_typeperf.py"
    f.write_text(body)
    return str(f)


def test_stream_parses_rows_and_relaunches_after_a_limited_run(qtbot, tmp_path):
    stream = hw.GpuCounterStream(program=sys.executable, args=[script(tmp_path)])
    got = []
    stream.sample.connect(got.append)
    stream.start()
    qtbot.waitUntil(lambda: len(got) >= 2, timeout=8000)    # second sample = relaunched process
    stream.stop()
    assert got[0].utilization == 42.5 and got[0].dedicated_used == 1048576
    assert not stream.is_running


def test_stream_stop_kills_a_running_process(qtbot, tmp_path):
    stream = hw.GpuCounterStream(program=sys.executable, args=[script(tmp_path), "hang"])
    got = []
    stream.sample.connect(got.append)
    stream.start()
    qtbot.waitUntil(lambda: bool(got), timeout=8000)
    assert stream.is_running
    stream.stop()
    assert not stream.is_running


def test_stream_reports_failure_instead_of_relaunching_forever(qtbot, tmp_path):
    silent = script(tmp_path, "print('Error: No valid counters.')")
    stream = hw.GpuCounterStream(program=sys.executable, args=[silent])
    with qtbot.waitSignal(stream.failed, timeout=8000) as sig:
        stream.start()
    assert "no GPU data" in sig.args[0] and not stream.is_running


def test_stream_reports_missing_program(qtbot):
    stream = hw.GpuCounterStream(program="definitely-not-a-real-program-xyz", args=[])
    with qtbot.waitSignal(stream.failed, timeout=8000) as sig:
        stream.start()
    assert "could not be started" in sig.args[0]


def test_wifi_fetcher_runs_a_process_and_parses_output(qtbot, tmp_path):
    f = tmp_path / "fake_netsh.py"
    f.write_text("import sys\nsys.stdout.write(" + repr(NETSH_CONNECTED) + ")\n")
    fetcher = hw.WifiInfoFetcher(program=sys.executable, args=[str(f)])
    with qtbot.waitSignal(fetcher.updated, timeout=8000) as sig:
        fetcher.refresh(force=True)
    assert sig.args[0].ssid == "HomeNet" and sig.args[0].signal_percent == 91


def test_wifi_fetcher_is_a_no_op_off_windows_and_reports_start_failure(qtbot, monkeypatch):
    monkeypatch.setattr(hw, "IS_WINDOWS", False)
    f = hw.WifiInfoFetcher(program="definitely-not-a-real-program-xyz")
    f.refresh()
    assert f._process is None                               # nothing launched off Windows
    with qtbot.waitSignal(f.updated, timeout=8000) as sig:
        f.refresh(force=True)
    assert sig.args[0] is None


class FakeStream(QObject):
    sample = Signal(object)

    def __init__(self):
        super().__init__()
        self.started = self.stopped = 0

    def start(self):
        self.started += 1

    def stop(self):
        self.stopped += 1


def test_gpu_collector_live_stale_and_fallbacks(qtbot, monkeypatch):
    clock = Clock(10.0, 11.0, 12.0, 40.0, 41.0)    # sample arrives at t=10; stats read at 11, 12, 40, 41
    info = hw.GpuInfo("AMD Radeon(TM) Graphics", "31.0.1", "11-14-2023", 512 * 1024 ** 2)
    stream = FakeStream()
    c = hw.GpuCollector(stream=stream, info=info, clock=clock)
    stream.sample.emit(hw.GpuSample(37.0, {"3D": 37.0, "Copy": 5.0}, 1000.0, 2000.0))
    s = c.sample(8 * 1024 ** 3)                                         # t=1
    assert s.source == hw.LIVE and s.utilization == 37.0 and s.busiest_engine == "3D"
    assert s.shared_total == 4 * 1024 ** 3 and s.dedicated_total == 512 * 1024 ** 2
    assert (s.name, s.driver_version) == ("AMD Radeon(TM) Graphics", "31.0.1")
    monkeypatch.setattr(hw, "IS_WINDOWS", True)
    assert c.sample(8 * 1024 ** 3).source == hw.LIVE                    # t=2: still fresh (5 s)
    stale = c.sample(8 * 1024 ** 3)                                     # t=30: stale on Windows
    assert stale.source == hw.UNAVAILABLE and stale.utilization == 0.0
    monkeypatch.setattr(hw, "IS_WINDOWS", False)
    sim = c.sample(8 * 1024 ** 3)                                       # t=31
    assert sim.source == hw.SIMULATED and 0 <= sim.utilization <= 100
    c.start()
    c.stop()
    assert (stream.started, stream.stopped) == (1, 1)


# ── SystemMonitor and the page ──────────────────────────────────────
def test_monitor_collects_hardware_histories(qtbot, monkeypatch):
    from services.system_monitor import SystemMonitor
    monkeypatch.setattr(hw, "IS_WINDOWS", False)
    m = SystemMonitor()
    for _ in range(3):
        m.refresh()
    for h in (m.disk_active_history, m.disk_read_history, m.disk_write_history,
              m.net_send_history, m.net_recv_history, m.gpu_util_history, m.gpu_memory_history):
        assert len(h) == 60
    assert m.gpu_stats.source == hw.SIMULATED and m.disk_stats.label


def test_one_failing_collector_does_not_break_the_others(qtbot, monkeypatch):
    from services.system_monitor import SystemMonitor
    monkeypatch.setattr(hw, "IS_WINDOWS", False)
    m = SystemMonitor()
    monkeypatch.setattr(m.disk, "sample", lambda: (_ for _ in ()).throw(RuntimeError("disk down")))
    net_calls = []
    real_net = m.network.sample
    monkeypatch.setattr(m.network, "sample", lambda: net_calls.append(1) or real_net())
    gpu_before = m.gpu_stats
    m.refresh()                                              # must not raise
    assert net_calls == [1]                                  # still sampled after the disk failure
    assert m.gpu_stats is not gpu_before                     # and the GPU too


@pytest.fixture
def page(qtbot, monkeypatch):
    monkeypatch.setattr(hw, "IS_WINDOWS", False)
    from ui.pages.task_manager import TaskManagerPage
    p = TaskManagerPage()
    qtbot.addWidget(p)
    p.show()
    return p


def test_page_has_five_selectable_views(page):
    assert len(page.perf_cards) == 5 and page.perf_stack.count() == 5
    for i, card in enumerate(page.perf_cards):
        card.clicked.emit()
        assert page.perf_stack.currentIndex() == i
        assert [c._is_active for c in page.perf_cards] == [j == i for j in range(5)]


def test_page_fills_disk_network_and_gpu_views(page):
    for _ in range(3):
        page.monitor.refresh()
    page._on_monitor_update()
    d, n, g = page.hw_disk, page.hw_net, page.hw_gpu
    assert d["figs"][0].text().endswith("%") and d["figs"][2].text().endswith("/s")
    assert d["details"][3].text() in ("Live", "Simulated (not running on Windows)")
    assert d["max"][0].text() == "100%" and page.card_disk.lbl_value.text().endswith("%")
    assert page.card_net.lbl_value.text().startswith("S: ") and n["max"][0].text().endswith("bps")
    assert n["title"].text() in ("Wi-Fi", "Ethernet", "Network")
    assert g["details"][3].text().startswith("Simulated") and g["figs"][0].text().endswith("%")
    assert page.card_gpu.lbl_sub.text() == "Simulated GPU" and not page.card_gpu.lbl_sub.isHidden()


def test_page_shows_dashes_not_numbers_when_a_source_is_unavailable(page):
    m = page.monitor
    m.disk_stats = hw.DiskStats(label="C:", source=hw.UNAVAILABLE)
    m.network_stats = hw.NetworkStats(source=hw.UNAVAILABLE)
    m.gpu_stats = hw.GpuStats(name="AMD Radeon", source=hw.UNAVAILABLE)
    page._update_hardware_views()
    assert page.hw_disk["figs"][0].text() == "-" and page.card_disk.lbl_value.text() == "-"
    assert page.hw_disk["details"][3].text().startswith("Unavailable")
    assert page.card_net.lbl_value.text() == "-" and page.hw_net["figs"][1].text() == "-"
    assert page.hw_gpu["figs"][0].text() == "-" and page.card_gpu.lbl_value.text() == "-"
    assert page.hw_gpu["details"][3].text().startswith("Unavailable")


def test_graph_draws_two_series_in_both_sizes_without_text(qtbot):
    from visualization.performance_graph import PerformanceGraph
    for mini in (True, False):
        g = PerformanceGraph(mode="network", is_mini=mini, min_height=100)
        qtbot.addWidget(g)
        g.resize(300, 150)
        g.set_data([1, 2, 3], 10.0)
        g.set_secondary([3, 2, 1])
        assert not g.grab().isNull()
        g.set_secondary(None)
        assert not g.grab().isNull()


# ── Gaps found by mutation testing: exact thresholds, non-zero starts, repeated timestamps ──
def test_format_thresholds_are_inclusive():
    assert hw.format_bits(1e6) == "1.0 Mbps" and hw.format_bits(1e9) == "1.0 Gbps"
    assert hw.format_bits_pair(1e6, 0) == "S: 1.0  R: 0.0 Mbps"
    assert hw.format_bits_pair(1e9, 0) == "S: 1.0  R: 0.0 Gbps"
    assert hw.format_bytes_rate(1024 ** 2) == "1.0 MB/s" and hw.format_bytes_rate(1024 ** 3) == "1.0 GB/s"
    assert hw.format_size(1024 ** 3) == "1.0 GB" and hw.format_size(1024 ** 4) == "1.00 TB"
    assert hw.format_size(10 * 1024 ** 3) == "10 GB" and hw.format_size(9.99 * 1024 ** 3) == "10.0 GB"


def test_default_system_path(monkeypatch):
    monkeypatch.setattr(hw, "IS_WINDOWS", True)
    monkeypatch.setenv("SystemDrive", "D:")
    assert hw.default_system_path() == "D:\\"
    monkeypatch.setattr(hw, "IS_WINDOWS", False)
    assert hw.default_system_path() == "/"


def test_disk_rates_use_the_elapsed_time_between_samples(monkeypatch, tmp_path):
    # non-zero starting counters and clock: a wrong sign or a missing subtraction shows up
    c = disk_with(monkeypatch, [Windows(5, 5, 1000, 1000, 10, 20), Windows(25, 15, 6000, 3000, 110, 220)],
                  [100.0, 105.0], tmp_path)
    c.sample()
    s = c.sample()
    assert s.read_bps == 1000 and s.write_bps == 400                  # 5000 / 5 s, 2000 / 5 s
    assert s.active_percent == 6.0                                    # (100 + 200) ms of 5000 ms
    assert s.response_ms == 10.0                                      # 300 ms over 30 operations


def test_disk_repeated_timestamp_does_not_divide_by_zero(monkeypatch, tmp_path):
    c = disk_with(monkeypatch, [Linux(0, 0, 0, 0, 0, 0, 0), Linux(1, 1, 5, 5, 1, 1, 1)],
                  [7.0, 7.0], tmp_path)
    c.sample()
    s = c.sample()
    assert s.source == hw.LIVE and s.read_bps == 0 and s.active_percent == 0


def test_network_rates_use_the_elapsed_time_between_samples():
    n = hw.NetworkCollector(provider_for([frame((1000, 1000)), frame((3000, 6000))]),
                            clock=Clock(50.0, 52.0))
    n.sample()
    s = n.sample()
    assert s.send_bps == 8000 and s.recv_bps == 20000                 # (2000 / 2 s) x 8, (5000 / 2 s) x 8


def test_network_repeated_timestamp_does_not_divide_by_zero():
    n = hw.NetworkCollector(provider_for([frame((0, 0)), frame((10, 10))]), clock=Clock(3.0, 3.0))
    n.sample()
    s = n.sample()
    assert s.send_bps == 0 and s.recv_bps == 0


def test_network_ignores_link_local_addresses_and_ranks_by_total_traffic():
    only_link_local = ({"Ethernet": St(True, 100), "Wi-Fi": St(True, 100)},
                       {"Ethernet": [Addr(socket.AF_INET, "169.254.9.9")],
                        "Wi-Fi": [Addr(socket.AF_INET, "192.168.1.5")]},
                       {"Ethernet": Io(10**6, 10**6), "Wi-Fi": Io(1, 1)})
    assert hw.NetworkCollector(provider_for([only_link_local])).sample().adapter == "Wi-Fi"
    totals = ({"Ethernet": St(True, 100), "Wi-Fi": St(True, 100)},
              {"Ethernet": [Addr(socket.AF_INET, "10.0.0.2")], "Wi-Fi": [Addr(socket.AF_INET, "10.0.0.3")]},
              {"Ethernet": Io(150, 10), "Wi-Fi": Io(100, 100)})     # 160 total vs 200 (not 140 vs 0)
    assert hw.NetworkCollector(provider_for([totals])).sample().adapter == "Wi-Fi"


def test_stream_default_arguments_limit_the_run():
    args = hw.GpuCounterStream()._args
    assert args[:3] == hw.GPU_COUNTERS and args[3:] == ["-si", "1", "-sc", "45"]
    assert hw.GpuCounterStream(sample_count=7)._args[-1] == "7"


def test_stream_accepts_a_single_counter_header(qtbot, tmp_path):
    one = script(tmp_path, textwrap.dedent(r'''
        print('"(PDH-CSV 4.0)","\\\\PC\\GPU Adapter Memory(luid_0)\\Dedicated Usage"', flush=True)
        print('"11/26/2026 12:00:00.000","2048"', flush=True)
    '''))
    stream = hw.GpuCounterStream(program=sys.executable, args=[one])
    got = []
    stream.sample.connect(got.append)
    stream.start()
    qtbot.waitUntil(lambda: bool(got), timeout=8000)
    stream.stop()
    assert got[0].dedicated_used == 2048


def test_gpu_sample_goes_stale_exactly_after_the_limit():
    clock = Clock(10.0, 15.0, 15.001)
    stream = FakeStream()
    c = hw.GpuCollector(stream=stream, info=hw.GpuInfo(), stale_after=5.0, clock=clock)
    stream.sample.emit(hw.GpuSample(50.0))
    assert c.sample().source == hw.LIVE                   # 5.0 s old: still fresh
    assert c.sample().source != hw.LIVE                   # 5.001 s old: stale


def test_wifi_fetcher_respects_its_minimum_interval(qtbot, tmp_path, monkeypatch):
    monkeypatch.setattr(hw, "IS_WINDOWS", True)
    f = tmp_path / "fake_netsh.py"
    f.write_text("print('State : connected')\n")
    fetcher = hw.WifiInfoFetcher(program=sys.executable, args=[str(f)], min_interval=1000.0)
    with qtbot.waitSignal(fetcher.updated, timeout=8000):
        fetcher.refresh()
    fetcher.refresh()                                     # too soon: must not start another run
    assert fetcher._process is None
    fetcher.refresh(force=True)                           # force overrides the interval
    assert fetcher._process is not None
    qtbot.waitUntil(lambda: fetcher._process is None, timeout=8000)


def test_deleted_task_manager_page_does_not_break_later_theme_switches(qtbot):
    # Regression: lambdas connected to theme_signals outlived their widgets, so the next theme
    # switch raised "Internal C++ object already deleted".
    from shiboken6 import delete

    from styles.theme import apply_theme
    from ui.pages.task_manager import TaskManagerPage
    page = TaskManagerPage()
    page.show()
    delete(page)
    try:
        apply_theme(False)
        apply_theme(True)                # an exception in a slot fails the test via pytest-qt
    finally:
        apply_theme(True)