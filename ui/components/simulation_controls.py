from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QWidget
from qfluentwidgets import BodyLabel, PrimaryPushButton, PushButton, Slider

from services.playback_controller import PlaybackController


class SimulationControls(QWidget):
    """Play/Pause, Prev, Next, Reset and a speed slider bound to a controller."""

    def __init__(self, ctrl: PlaybackController, parent=None):
        super().__init__(parent)
        self.ctrl = ctrl
        self.play_btn = PrimaryPushButton("Play")
        prev_btn, next_btn, reset_btn = PushButton("Previous"), PushButton("Next"), PushButton("Reset")
        self.speed = Slider(Qt.Horizontal)
        self.speed.setRange(1, 10)
        self.speed.setValue(2)
        self.speed.setFixedWidth(140)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        for w in (self.play_btn, prev_btn, next_btn, reset_btn, BodyLabel("Speed"), self.speed):
            lay.addWidget(w)
        lay.addStretch()

        self.play_btn.clicked.connect(self._toggle)
        prev_btn.clicked.connect(ctrl.prev)
        next_btn.clicked.connect(ctrl.next)
        reset_btn.clicked.connect(ctrl.reset)
        self.speed.valueChanged.connect(lambda v: ctrl.set_speed(v / 2))
        ctrl.state_changed.connect(self._on_state)
        self._playing = False
        ctrl.set_speed(1.0)

    def _toggle(self) -> None:
        self.ctrl.pause() if self._playing else self.ctrl.play()

    def _on_state(self, playing: bool) -> None:
        self._playing = playing
        self.play_btn.setText("Pause" if playing else "Play")