"""Animations must fit inside the playback step; decorative timers must not run off-screen."""
import pytest
from PySide6.QtCore import QTimer

from services.playback_controller import PlaybackController, fit_animation_ms
from ui.pages.cpu_scheduling import CpuSchedulingPage
from ui.pages.disk_scheduling import DiskSchedulingPage
from ui.pages.synchronization import SyncPage


@pytest.mark.parametrize("interval,longest,expected", [
    (900, 350, 350),     # 1x: full-length animation
    (180, 350, 144),     # 5x: must finish before the next step at 180 ms
    (180, 180, 144),
    (50, 350, 60),       # never shorter than 60 ms
])
def test_fit_animation_ms(interval, longest, expected):
    assert fit_animation_ms(interval, longest) == expected


def test_controller_announces_interval(qapp):
    c = PlaybackController()
    seen = []
    c.interval_changed.connect(seen.append)
    c.set_speed(5.0)
    c.set_speed(0.5)
    assert seen == [180, 1800] and c.interval == 1800


@pytest.mark.parametrize("speed", [0.5, 1.0, 5.0])
def test_disk_and_cpu_animations_finish_within_a_step(qtbot, speed):
    disk, cpu = DiskSchedulingPage(), CpuSchedulingPage()
    for page in (disk, cpu):
        qtbot.addWidget(page)
        page.ctrl.set_speed(speed)
    assert disk.visualizer._head_anim.duration() <= disk.ctrl.interval
    assert cpu.timeline._anim.duration() <= cpu.ctrl.interval


def test_pulse_timer_runs_only_while_visible_and_playing(qtbot):
    for cls in (DiskSchedulingPage, SyncPage):
        page = cls()
        qtbot.addWidget(page)
        timer = page.visualizer._timer
        assert isinstance(timer, QTimer) and not timer.isActive()      # not shown yet
        page.show()
        page.run()
        assert not timer.isActive()                  # visible but paused: no 30 Hz repaints
        page.ctrl.play()
        assert timer.isActive()
        page.ctrl.pause()
        assert not timer.isActive()
        page.ctrl.play()
        page.hide()
        assert not timer.isActive()                  # playing but off-screen
        page.show()
        assert timer.isActive()                      # resumes when shown again
        page.ctrl.pause()
