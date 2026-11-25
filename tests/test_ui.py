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
    assert page.metrics.text("total") == "2"
    assert page.metrics.text("top") == "FCFS"
    assert page.metrics.text("modules") == "1 of 2"
    assert page.metrics.note("total") == "2 today"
    assert len(page.trace._runs) == 2 and page.trace._lanes == ["CPU Scheduling", "Disk Scheduling"]
    svc.clear()
    page.refresh()
    assert page.metrics.text("total") == "0" and page.metrics.text("top") == "-"
    assert page.trace._runs == [] and not page.lower.isVisibleTo(page)


def test_dashboard_lists_all_nine_modules(qapp, tmp_path, monkeypatch):
    import services.history_service as hs
    from ui.dashboard import MODULE_META, DashboardPage

    monkeypatch.setattr(hs, "_instance", hs.HistoryService(tmp_path / "d.db"))
    titles = list(MODULE_META)
    assert len(titles) == 9
    page = DashboardPage([(t, lambda: None) for t in titles])
    page.refresh()
    assert page.metrics.text("modules") == "9 of 9"
    assert set(page._rows) == set(titles)


def test_dashboard_theme_selector_switches_the_application_theme(qapp):
    from styles.theme import apply_theme, is_dark_theme
    from ui.dashboard import DashboardPage

    original_theme = is_dark_theme()
    apply_theme(original_theme)
    page = DashboardPage([])
    try:
        page.theme_selector.setCurrentText("Light")
        assert not is_dark_theme()
        assert "#F7F8FA" in qapp.styleSheet()

        page.theme_selector.setCurrentText("Dark")
        assert is_dark_theme()
        assert "#101010" in qapp.styleSheet()
    finally:
        apply_theme(original_theme)


def test_theme_toggle_controls_and_white_theme(qapp):
    from styles.theme import apply_theme, is_dark_theme
    from ui.main_window import MainWindow
    from ui.pages.settings import SettingsPage

    original_theme = is_dark_theme()
    apply_theme(True)
    win = MainWindow()
    settings = SettingsPage()
    qapp.processEvents()

    try:
        # 1. Test MainWindow title bar toggle switch
        assert win.theme_switch.isChecked() is True
        win.theme_switch.setChecked(False)
        qapp.processEvents()
        assert not is_dark_theme()
        assert "White" in win.navigationInterface.widget("theme_toggle").text()
        assert settings.theme_switch.isChecked() is False

        # 2. Test SettingsPage toggle switch
        settings.theme_switch.setChecked(True)
        qapp.processEvents()
        assert is_dark_theme()
        assert win.theme_switch.isChecked() is True
        assert "Dark" in win.navigationInterface.widget("theme_toggle").text()

        # 3. Test MainWindow sidebar toggle button
        win._toggle_theme()
        qapp.processEvents()
        assert not is_dark_theme()
        assert win.theme_switch.isChecked() is False
        assert settings.theme_switch.isChecked() is False

        # Switch back to dark
        win._toggle_theme()
        qapp.processEvents()
        assert is_dark_theme()
    finally:
        win.close()
        settings.close()
        apply_theme(original_theme)



def test_cpu_figures_and_timeline_follow_the_run(qapp):
    page = CpuSchedulingPage()
    page.algo.setCurrentText("SRTF")
    page.run()
    assert page.fig["avg_waiting"].value.text() == "3.00"
    assert page.fig["avg_turnaround"].value.text() == "7.00"
    assert page.result_table.rowCount() == 4


def test_new_pages_run_and_record_history(qapp, tmp_path, monkeypatch):
    import services.history_service as hs
    from ui.pages.algorithm_comparison import AlgorithmComparisonPage
    from ui.pages.file_system import FileSystemPage
    from ui.pages.protection_security import ProtectionSecurityPage

    svc = hs.HistoryService(tmp_path / "n.db")
    monkeypatch.setattr(hs, "_instance", svc)

    fs = FileSystemPage()
    fs.run()
    assert fs.result is not None and fs.transport is not None
    assert len(fs.result.steps) == 7

    sec = ProtectionSecurityPage()
    sec.run_matrix()
    sec.check_perms()
    sec.pw.setText("Zx9!qLm2#Vb8")
    sec.hash_it()

    cmp_page = AlgorithmComparisonPage()
    cmp_page.run_cpu()
    cmp_page.run_pages()
    cmp_page.run_disk()

    modules = dict(svc.module_usage())
    assert modules == {"File System": 1, "Protection & Security": 3, "Algorithm Comparison": 3}


def test_bad_input_does_not_record(qapp, tmp_path, monkeypatch):
    import services.history_service as hs
    from ui.pages.file_system import FileSystemPage

    svc = hs.HistoryService(tmp_path / "b.db")
    monkeypatch.setattr(hs, "_instance", svc)
    fs = FileSystemPage()
    fs.ops.setText("explode everything")
    fs.run()
    assert svc.total() == 0 and fs.result is None
