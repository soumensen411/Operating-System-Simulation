"""Reusable play/pause/step controller. Knows only 'N steps, current index'."""
from PySide6.QtCore import QObject, QTimer, Signal


def fit_animation_ms(step_interval: int, longest: int) -> int:
    """Duration for a per-step animation: at most `longest`, and finished before the next step."""
    return max(60, min(longest, int(step_interval * 0.8)))


class PlaybackController(QObject):
    step_changed = Signal(int)      # new index
    state_changed = Signal(bool)    # True = playing
    interval_changed = Signal(int)  # ms between steps; animations should fit inside it

    def __init__(self, parent=None):
        super().__init__(parent)
        self._count, self._index = 0, 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.next)
        self.set_speed(1.0)

    def load(self, count: int) -> None:
        self.pause()
        self._count, self._index = count, 0
        self.step_changed.emit(0)

    @property
    def index(self) -> int:
        return self._index

    @property
    def interval(self) -> int:
        return self._timer.interval()

    def set_speed(self, factor: float) -> None:
        self._timer.setInterval(max(50, int(900 / max(factor, 0.1))))
        self.interval_changed.emit(self._timer.interval())

    def play(self) -> None:
        if self._count == 0:
            return
        if self._index >= self._count - 1:
            self._index = 0
            self.step_changed.emit(0)
        self._timer.start()
        self.state_changed.emit(True)

    def pause(self) -> None:
        self._timer.stop()
        self.state_changed.emit(False)

    def next(self) -> None:
        if self._index < self._count - 1:
            self._index += 1
            self.step_changed.emit(self._index)
        else:
            self.pause()

    def prev(self) -> None:
        if self._index > 0:
            self._index -= 1
            self.step_changed.emit(self._index)

    def reset(self) -> None:
        self.pause()
        self._index = 0
        self.step_changed.emit(0)