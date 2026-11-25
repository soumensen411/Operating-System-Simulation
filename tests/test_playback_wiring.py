"""Every page with a playback bar must enable it after a run (regression: Sync and Disk didn't)."""
import pytest
from PySide6.QtCore import QTimer

from ui.components.transport_bar import TransportBar
from ui.pages.bankers_algorithm import BankersPage
from ui.pages.cpu_scheduling import CpuSchedulingPage
from ui.pages.disk_scheduling import DiskSchedulingPage
from ui.pages.file_system import FileSystemPage
from ui.pages.synchronization import SyncPage

PAGES = [CpuSchedulingPage, BankersPage, DiskSchedulingPage, SyncPage, FileSystemPage]


@pytest.mark.parametrize("page_cls", PAGES, ids=lambda c: c.__name__)
def test_transport_enabled_after_run(qtbot, page_cls):
    page = page_cls()
    qtbot.addWidget(page)
    page.run()
    bars = page.findChildren(TransportBar)
    assert bars, "page has no playback bar"
    for bar in bars:
        assert bar.play_btn.isEnabled() and bar.next_btn.isEnabled() and bar.reset_btn.isEnabled()
        assert bar.step_label.text().startswith("Step 1 of")


@pytest.mark.parametrize("page_cls", [DiskSchedulingPage, SyncPage], ids=lambda c: c.__name__)
def test_step_and_reset_drive_the_page(qtbot, page_cls):
    page = page_cls()
    qtbot.addWidget(page)
    page.run()
    bar = page.findChildren(TransportBar)[0]
    total = len(page.result.steps)
    bar.next_btn.click()
    assert page.ctrl.index == 1 and bar.step_label.text() == f"Step 2 of {total}"
    bar.prev_btn.click()
    bar.next_btn.click()
    bar.next_btn.click()
    bar.reset_btn.click()
    assert page.ctrl.index == 0 and bar.step_label.text() == f"Step 1 of {total}"
    bar.play_btn.click()
    assert page.ctrl._timer.isActive()
    bar.play_btn.click()
    assert not page.ctrl._timer.isActive()
    for _ in range(21):                      # rapid toggling must leave exactly one timer
        bar.play_btn.click()
    assert page.ctrl._timer.isActive() and len(page.ctrl.findChildren(QTimer)) == 1
    bar.reset_btn.click()
    assert not page.ctrl._timer.isActive() and page.ctrl.index == 0


def test_sync_page_runs_every_technique_without_error(qtbot):
    page = SyncPage()
    qtbot.addWidget(page)
    assert page.technique.count() >= 4
    for i in range(page.technique.count()):
        page.technique.setCurrentIndex(i)
        page.run()
        assert page.result is not None and page.result.steps


def test_disk_head_limit_follows_disk_size_and_reset_restores_sample(qtbot):
    page = DiskSchedulingPage()
    qtbot.addWidget(page)
    page.disk_size_spin.setValue(10)
    assert page.head_spin.value() <= 9
    page._reset_sample()
    assert (page.disk_size_spin.value(), page.head_spin.value()) == (200, 53)
