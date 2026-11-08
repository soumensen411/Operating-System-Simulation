import pytest
from PySide6.QtWidgets import QApplication
from services.system_monitor import SystemMonitor
from visualization.performance_graph import PerformanceGraph
from ui.components.process_table import ProcessTable
from ui.components.performance_card import PerformanceSidebarCard
from ui.pages.task_manager import TaskManagerPage


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication(["", "-platform", "offscreen"])
    return app


def test_system_monitor_metrics(qapp):
    sm = SystemMonitor()
    assert len(sm.cpu_history) == 60
    assert len(sm.memory_history) == 60
    assert sm.current_cpu_percent >= 0.0
    assert sm.memory_load_percent >= 0.0
    assert sm.total_memory_bytes > 0
    assert sm.available_memory_bytes > 0
    assert sm.used_memory_bytes > 0
    assert len(sm.cpu_model) > 0

    uptime = sm.get_uptime_string()
    assert ":" in uptime

    # Process operations
    procs = sm.get_processes()
    assert len(procs) >= 10

    # Add process
    new_pid = sm.add_process("TestProcess.exe", cpu=25.0, memory_mb=256.0)
    proc_dict = {p.pid: p for p in sm.get_processes()}
    assert new_pid in proc_dict
    assert proc_dict[new_pid].name == "TestProcess.exe"
    assert abs(proc_dict[new_pid].cpu_percent - 25.0) < 1.0
    assert abs(proc_dict[new_pid].memory_mb - 256.0) < 1.0

    # Toggle efficiency mode
    new_status = sm.toggle_efficiency_mode(new_pid)
    assert new_status == "Efficiency mode"
    assert sm.get_processes()
    proc_dict = {p.pid: p for p in sm.get_processes()}
    assert proc_dict[new_pid].status == "Efficiency mode"

    # Terminate process
    assert sm.terminate_process(new_pid) is True
    proc_dict_after = {p.pid: p for p in sm.get_processes()}
    assert new_pid not in proc_dict_after


def test_performance_graphs_rendering(qapp):
    # Full CPU Graph
    g_cpu = PerformanceGraph(mode="cpu")
    g_cpu.resize(600, 300)
    g_cpu.set_data([5.0, 10.0, 15.0, 8.0, 12.0], max_val=100.0)
    g_cpu.show()
    qapp.processEvents()
    g_cpu.repaint()

    # Full Memory Graph
    g_mem = PerformanceGraph(mode="memory")
    g_mem.resize(600, 300)
    g_mem.set_data([4.0, 4.2, 4.4, 4.3], max_val=8.0)
    g_mem.show()
    qapp.processEvents()
    g_mem.repaint()

    # Mini sparkline
    g_mini = PerformanceGraph(mode="cpu", is_mini=True)
    g_mini.set_data([1.0, 2.0, 3.0], max_val=100.0)
    g_mini.show()
    qapp.processEvents()
    g_mini.repaint()


def test_process_table_sorting_and_filtering(qapp):
    table = ProcessTable()
    table.resize(800, 400)
    sm = SystemMonitor()
    procs = sm.get_processes()

    table.update_data(procs)
    table.update_header_totals(sm.current_cpu_percent, sm.memory_load_percent)
    assert table.rowCount() == len(procs)

    # Filter test
    table.set_filter("Explorer")
    assert table.rowCount() >= 1
    assert "Explorer" in table.item(0, 0).text()

    # Reset filter
    table.set_filter("")
    assert table.rowCount() == len(procs)


def test_task_manager_page(qapp):
    page = TaskManagerPage()
    page.resize(1000, 700)
    page.show()
    qapp.processEvents()

    # Processes tab
    assert page.tab_stack.currentIndex() == 0
    assert page.table.rowCount() > 0

    # Switch to Performance tab
    page.pivot.setCurrentIndex(1)          # the segmented control switches the tab
    qapp.processEvents()
    assert page.tab_stack.currentIndex() == 1

    # Switch between CPU and Memory
    page._select_perf_view(1) # Memory
    assert page.perf_stack.currentIndex() == 1
    page._select_perf_view(0) # CPU
    assert page.perf_stack.currentIndex() == 0

    # Add task via monitor
    initial_count = page.table.rowCount()
    pid = page.monitor.add_process("WorkerUnitTest.exe", cpu=30.0, memory_mb=400.0)
    page._on_monitor_update()
    qapp.processEvents()
    assert page.table.rowCount() == initial_count + 1

    # End task
    page.monitor.terminate_process(pid)
    page._on_monitor_update()
    qapp.processEvents()
    assert page.table.rowCount() == initial_count
