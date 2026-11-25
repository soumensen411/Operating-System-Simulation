"""Playback controller: stepping, bounds, rapid input and timer hygiene."""
import pytest
from PySide6.QtCore import QTimer

from services.playback_controller import PlaybackController


@pytest.fixture(autouse=True)
def _app(qapp):
    """QTimer needs a live QCoreApplication."""


def make(count=5):
    c = PlaybackController()
    c.load(count)
    return c


def test_next_prev_stay_in_bounds():
    c = make(3)
    c.prev()
    assert c.index == 0
    for _ in range(10):
        c.next()
    assert c.index == 2


def test_rapid_play_clicks_keep_a_single_timer():
    c = make()
    for _ in range(50):
        c.play()
    assert len(c.findChildren(QTimer)) == 1 and c._timer.isActive()
    c.pause()
    assert not c._timer.isActive()


def test_play_runs_to_the_end_then_stops(qtbot):
    c = make(4)
    c.set_speed(5.0)               # 180 ms interval
    c.play()
    qtbot.waitUntil(lambda: c.index == 3, timeout=3000)
    qtbot.waitUntil(lambda: not c._timer.isActive(), timeout=1000)


def test_play_at_end_restarts_from_the_beginning():
    c = make(3)
    c.next()
    c.next()
    seen = []
    c.step_changed.connect(seen.append)
    c.play()
    assert seen == [0] and c.index == 0
    c.pause()


def test_reset_while_playing_stops_and_rewinds():
    c = make()
    c.play()
    c.next()
    c.next()
    c.reset()
    assert c.index == 0 and not c._timer.isActive()


def test_load_new_run_while_playing_stops_old_timer():
    c = make(10)
    c.play()
    c.next()
    c.load(2)
    assert c.index == 0 and not c._timer.isActive()
    assert c.index == 0


def test_play_with_nothing_loaded_is_a_noop():
    c = PlaybackController()
    c.play()
    assert not c._timer.isActive()


def test_speed_is_clamped_and_never_divides_by_zero():
    c = make()
    c.set_speed(0)
    assert c._timer.interval() >= 50
    c.set_speed(5.0)
    assert c._timer.interval() == 180
    c.set_speed(0.5)
    assert c._timer.interval() == 1800


def test_state_signal_reflects_play_pause():
    c = make()
    states = []
    c.state_changed.connect(states.append)
    c.play()
    c.pause()
    assert states == [True, False]
