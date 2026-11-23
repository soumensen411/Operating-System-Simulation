import pytest
from PySide6.QtWidgets import QApplication
from ui.pages.cpu_scheduling import CpuSchedulingPage
from ui.pages.bankers_algorithm import BankersPage
from visualization.resource_graph import ResourceGraph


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
    assert page.status_banner.text().startswith("Safe")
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
    assert page.status_banner.text().startswith("Unsafe")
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


def test_spin_field_and_segmented(qapp):
    from ui.components.segmented import Segmented
    from ui.components.spin_field import SpinField

    spin = SpinField(1, 5, 2)
    spin.show()
    qapp.processEvents()
    assert spin.value() == 2 and spin.lineEdit().geometry().width() >= 24
    spin.plus.click()
    assert spin.value() == 3
    spin.setValue(99)                       # clamped to the range
    assert spin.value() == 5

    seen = []
    seg = Segmented(["A", "B", "C"])
    seg.currentIndexChanged.connect(seen.append)
    assert seg.currentIndex() == 0 and seen == []
    seg.setCurrentIndex(2)
    assert seg.currentText() == "C" and seen == [2]
    seg.clear()
    seg.addItems(["X", "Y"])
    assert seg.currentIndex() == 0 and seg.currentText() == "X"


def test_dashboard_reads_history_and_settings_clears_it(qapp, tmp_path, monkeypatch):
    import services.history_service as hs
    from ui.dashboard import DashboardPage

    svc = hs.HistoryService(tmp_path / "d.db")
    monkeypatch.setattr(hs, "_instance", svc)
    svc.record("CPU Scheduling", "FCFS", {}, {}, 1.0)
    svc.record("CPU Scheduling", "FCFS", {}, {}, 3.0)
    page = DashboardPage([("CPU Scheduling", lambda: None), ("Disk Scheduling", lambda: None)],
                         ready={"CPU Scheduling"})
    page.refresh()
    assert page.fig["total"].value.text() == "2"
    assert page.fig["top"].value.text() == "FCFS"
    assert page.fig["modules"].value.text() == "1 of 2"
    svc.clear()
    page.refresh()
    assert page.fig["total"].value.text() == "0" and page.fig["top"].value.text() == "-"


def test_cpu_figures_and_timeline_follow_the_run(qapp):
    page = CpuSchedulingPage()
    page.algo.setCurrentText("SRTF")
    page.run()
    assert page.fig["avg_waiting"].value.text() == "3.00"
    assert page.fig["avg_turnaround"].value.text() == "7.00"
    assert page.result_table.rowCount() == 4


def test_file_system_ui(qapp):
    from ui.pages.file_system import FileSystemPage

    page = FileSystemPage()
    page.resize(950, 700)
    page.show()
    qapp.processEvents()

    # Verify initial scenario loaded
    assert page.sim.total_blocks == 64
    assert page.dir_table.rowCount() > 0
    assert page.grid_visualizer is not None
    assert "vmlinuz" in page.sim.files

    # Test allocating a new file
    page.input_name.setText("test_file.bin")
    page.spin_size.setValue(3)
    page.combo_method.setCurrentText("Contiguous")
    page.btn_allocate.click()
    qapp.processEvents()
    assert "test_file.bin" in page.sim.files

    # Test clicking block inspector
    start_blk = page.sim.files["test_file.bin"].start_block
    page.grid_visualizer.block_clicked.emit(start_blk)
    assert str(start_blk) in page.block_info_lbl.text()

    # Test defragmentation
    page.btn_defrag.click()
    qapp.processEvents()
    assert len(page.sim.history) > 0
    assert page.sim.history[-1].action == "DEFRAGMENT"

    # Test deleting file
    page._on_delete_file("test_file.bin")
    qapp.processEvents()
    assert "test_file.bin" not in page.sim.files


def test_security_ui(qapp):
    from ui.pages.protection_security import SecurityPage

    page = SecurityPage()
    page.resize(950, 700)
    page.show()
    qapp.processEvents()

    # Initial state
    assert page.matrix_table.rowCount() == len(page.matrix_sim.domains)
    assert page.matrix_table.columnCount() == len(page.matrix_sim.objects)

    # Pivot switching
    page._switch_tab(1)
    assert page.acl_cap_widget.isVisible()
    page._switch_tab(2)
    assert page.rbac_widget.isVisible()
    page._switch_tab(0)
    assert page.matrix_view_widget.isVisible()

    # Test evaluation with Access Matrix: Kernel write on shadow -> Granted
    page.combo_eval_model.setCurrentText("Access Matrix")
    page.combo_subj.setCurrentText("Kernel (D1)")
    page.combo_obj.setCurrentText("/etc/shadow")
    page.combo_op.setCurrentText("Write")
    page.btn_eval.click()
    qapp.processEvents()
    assert "GRANTED" in page.lbl_verdict_badge.text()

    # Guest write on shadow -> Denied
    page.combo_subj.setCurrentText("Guest (D4)")
    page.btn_eval.click()
    qapp.processEvents()
    assert "DENIED" in page.lbl_verdict_badge.text()

    # Test RBAC evaluation: Alice (Admin) write on shadow -> Granted
    page.combo_eval_model.setCurrentText("RBAC")
    page.combo_subj.setCurrentText("Alice")
    page.combo_obj.setCurrentText("/etc/shadow")
    page.combo_op.setCurrentText("Write")
    page.btn_eval.click()
    qapp.processEvents()
    assert "GRANTED" in page.lbl_verdict_badge.text()


def test_algorithm_comparison_ui(qapp):
    from ui.pages.algorithm_comparison import AlgorithmComparisonPage

    page = AlgorithmComparisonPage()
    page.resize(950, 700)
    page.show()
    qapp.processEvents()

    # CPU benchmark
    assert page._current_mode == 0
    assert page.table.rowCount() >= 4
    assert len(page.chart.data) >= 4
    assert page.stat_best.value.text() != "-"

    # Switch to Page Replacement benchmark
    page._switch_benchmark(1)
    qapp.processEvents()
    assert page._current_mode == 1
    assert page.table.rowCount() == 3  # FIFO, LRU, Optimal
    assert len(page.chart.data) == 3

    # Switch to Disk Scheduling benchmark
    page._switch_benchmark(2)
    qapp.processEvents()
    assert page._current_mode == 2
    assert page.table.rowCount() >= 4  # FCFS, SSTF, SCAN, LOOK
    assert len(page.chart.data) >= 4


def test_main_window_integration(qapp):
    from ui.main_window import MainWindow

    win = MainWindow()
    win.resize(1100, 750)
    win.show()
    qapp.processEvents()

    assert len(win.PLANNED) == 0
    # Check that navigation subinterfaces contain all our modules
    names = [win.stackedWidget.widget(i).objectName() for i in range(win.stackedWidget.count())]
    assert "file_system" in names
    assert "protection_security" in names
    assert "algorithm_comparison" in names
    assert "dashboard" in names
    assert "task_manager" in names
    assert "settings" in names
    assert "about" in names
    win.close()


