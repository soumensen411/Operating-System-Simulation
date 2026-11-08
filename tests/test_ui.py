import pytest
from PySide6.QtWidgets import QApplication
from ui.pages.cpu_scheduling import CpuSchedulingPage
from ui.pages.bankers_algorithm import BankersPage
from visualization.resource_graph import ResourceGraph
from ui.dashboard import DashboardPage
from ui.components.module_card import ModuleNavCard
from ui.pages.disk_scheduling import DiskSchedulingPage
from ui.pages.synchronization import SyncPage
from qfluentwidgets import FluentIcon as FIF


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_cpu_scheduling_ui(qapp):
    page = CpuSchedulingPage()
    page.resize(900, 700)
    page.show()
    qapp.processEvents()

    # Test initial algorithm state
    assert page.algo.currentText() == "FCFS"
    assert page.quantum.isHidden()
    assert page.preempt.isHidden()

    # Test Round Robin mode and Quantum input field visibility & layout
    page.algo.setCurrentText("RR")
    assert not page.quantum.isHidden()
    assert page.preempt.isHidden()
    page.quantum.setValue(4)
    qapp.processEvents()
    assert page.quantum.lineEdit().geometry().width() >= 24
    assert page.quantum.lineEdit().text() == "4"

    # Test Priority mode
    page.algo.setCurrentText("Priority")
    assert page.quantum.isHidden()
    assert not page.preempt.isHidden()

    # Test simulation run
    page.algo.setCurrentText("FCFS")
    page.run()
    assert page.result is not None
    assert page.result_table.rowCount() == 4
    assert page.fig["avg_waiting"].value.text() != "-"

    # Test step walkthrough
    for step_idx in range(len(page.result.steps)):
        page._show_step(step_idx)
    assert page.strip.step is page.result.steps[-1]


def test_bankers_algorithm_ui(qapp):
    page = BankersPage()
    page.resize(900, 700)
    page.show()
    qapp.processEvents()

    # Initial state
    assert page.n_spin.value() == 5
    assert page.m_spin.value() == 3

    # Test spin input fields visibility & text display
    qapp.processEvents()
    assert page.n_spin.lineEdit().geometry().width() >= 24
    assert page.m_spin.lineEdit().geometry().width() >= 24
    assert page.n_spin.lineEdit().text() == "5"
    assert page.m_spin.lineEdit().text() == "3"

    # Safety check run
    page.run()
    assert page.result is not None
    assert page.result.safe is True
    assert len(page.result.steps) > 0

    # Step walkthrough
    for step_idx in range(len(page.result.steps)):
        page._show_step(step_idx)
    assert "STATUS: SAFE" in page.status_banner.text()
    assert page.graph._status == "safe"

    # Request test
    page.req_pid.setCurrentIndex(1)
    page.req_edit.setText("1 0 2")
    page.submit_request()
    assert "granted" in page.req_label.text().lower() or "safe" in page.req_label.text().lower()

    # Test mode switching to Single-Instance (RAG Deadlock Cycle)
    page.mode_combo.setCurrentIndex(1)
    qapp.processEvents()
    assert page.n_spin.value() == 2
    assert page.m_spin.value() == 2
    assert page.graph._has_cycle() is True
    assert page.result is not None
    assert page.result.safe is False
    for step_idx in range(len(page.result.steps)):
        page._show_step(step_idx)
    assert "UNSAFE" in page.status_banner.text() or "DEADLOCK" in page.status_banner.text()
    assert page.graph._status == "deadlock"

    # Switch back to Multi-Instance
    page.mode_combo.setCurrentIndex(0)
    qapp.processEvents()
    assert page.n_spin.value() == 5
    assert page.m_spin.value() == 3
    assert page.result.safe is True


def test_resource_graph_diagram(qapp):
    rg = ResourceGraph()
    rg.resize(800, 480)
    # 2x2 deadlock cycle matching the textbook diagram:
    # P1 holds R1, waits for R2
    # P2 holds R2, waits for R1
    alloc = [[1, 0], [0, 1]]
    need = [[0, 1], [1, 0]]
    rg.set_state(alloc, need, [0, 0])
    assert rg._has_cycle() is True
    rg.show()
    qapp.processEvents()
    rg.repaint()


def test_multi_instance_rag(qapp):
    rg = ResourceGraph()
    rg.resize(900, 520)
    # Multi-instance system with 10 instances of R1, 5 of R2, 7 of R3
    alloc = [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]]
    need = [[7, 4, 3], [1, 2, 2], [6, 0, 0], [0, 1, 1], [4, 3, 1]]
    avail = [3, 3, 2]
    rg.set_state(alloc, need, avail)
    totals = rg._get_resource_totals()
    assert totals == [10, 5, 7]
    assert any(t > 1 for t in totals)
    rg.set_status("safe")
    rg.show()
    qapp.processEvents()
    rg.repaint()


def test_dashboard_glassmorphism(qapp):
    clicked_targets = []
    nav = [
        ("Task Manager", lambda: clicked_targets.append("Task Manager")),
        ("CPU Scheduling", lambda: clicked_targets.append("CPU Scheduling")),
        ("Banker's Algorithm", lambda: clicked_targets.append("Banker's Algorithm")),
    ]
    dash = DashboardPage(nav)
    dash.resize(1000, 800)
    dash.show()
    qapp.processEvents()

    assert dash.c_modules._value.text() == "7"

    # Test clicking a ModuleNavCard
    called = []
    card = ModuleNavCard(
        title="Test Module",
        category="Test Category",
        description="Test description",
        icon=FIF.SPEED_HIGH,
        on_click=lambda: called.append(True),
    )
    card.on_click()
    assert len(called) == 1


def test_disk_scheduling_ui(qapp):
    page = DiskSchedulingPage()
    page.resize(900, 700)
    page.show()
    qapp.processEvents()

    assert page.algo.currentText() == "FCFS"
    assert page.head_spin.value() == 53

    # Run simulation
    page.run()
    assert page.result is not None
    assert page.result.total_seek > 0
    assert len(page.result.steps) > 0
    assert page.stat_total._value.text() != "-"

    # Test playback walkthrough
    for i in range(len(page.result.steps)):
        page._show_step(i)
    assert "Step " in page.status_label.text()

    # Test SSTF
    page.algo.setCurrentText("SSTF")
    page.run()
    assert page.result.algorithm == "SSTF"


def test_synchronization_ui(qapp):
    page = SyncPage()
    page.resize(900, 700)
    page.show()
    qapp.processEvents()

    assert page.technique.currentText() == "Semaphore"

    # Run Semaphore simulation
    page.run()
    assert page.result is not None
    assert len(page.result.steps) > 0

    # Step through
    for i in range(len(page.result.steps)):
        page._show_step(i)
    assert "Step " in page.status_label.text()

    # Test Producer-Consumer
    page.technique.setCurrentText("Producer-Consumer")
    qapp.processEvents()
    page.run()
    assert page.result.algorithm.startswith("Producer-Consumer")


