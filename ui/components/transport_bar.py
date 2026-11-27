"""Reset / previous / play / next plus a speed slider, bound to a PlaybackController."""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import QHBoxLayout, QLabel, QSlider, QToolButton, QWidget

from services.playback_controller import PlaybackController
from styles import design as T
from styles.theme import theme_signals


def make_icon(kind: str, color: str, disabled: str | None = None, px: int = 16) -> QIcon:
    disabled = disabled or T.TEXT3
    icon = QIcon()
    for mode, col in ((QIcon.Normal, color), (QIcon.Disabled, disabled)):
        pm = QPixmap(px * 2, px * 2)
        pm.setDevicePixelRatio(2)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(px / 16.0, px / 16.0)
        c = QColor(col)
        p.setPen(Qt.NoPen)
        p.setBrush(c)
        if kind == "play":
            p.drawPolygon(QPolygonF([QPointF(4.5, 2.5), QPointF(13, 8), QPointF(4.5, 13.5)]))
        elif kind == "pause":
            p.drawRoundedRect(QRectF(3.5, 2.5, 3, 11), 1, 1)
            p.drawRoundedRect(QRectF(9.5, 2.5, 3, 11), 1, 1)
        elif kind == "reset":
            p.drawRoundedRect(QRectF(3, 3, 2, 10), 1, 1)
            p.drawPolygon(QPolygonF([QPointF(13, 3), QPointF(13, 13), QPointF(6.5, 8)]))
        else:                                              # chevrons
            pen = QPen(c, 1.75)
            pen.setCapStyle(Qt.RoundCap)
            pen.setJoinStyle(Qt.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            xs = (10, 5.5, 10) if kind == "prev" else (6, 10.5, 6)
            pts = [QPointF(xs[0], 3.5), QPointF(xs[1], 8), QPointF(xs[2], 12.5)]
            p.drawPolyline(QPolygonF(pts))
        p.end()
        icon.addPixmap(pm, mode)
    return icon


class TransportBar(QWidget):
    def __init__(self, ctrl: PlaybackController, parent=None):
        super().__init__(parent)
        self.ctrl, self._total, self._playing = ctrl, 0, False
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        def button(kind: str, tip: str, name: str = "tbtn") -> QToolButton:
            b = QToolButton()
            b.setObjectName(name)
            b.setIcon(make_icon(kind, T.ON_AMBER if name == "play" else T.TEXT2))
            b.setIconSize(QSize(16, 16))
            b.setFixedSize(32, 32)
            b.setToolTip(tip)
            b.setCursor(Qt.PointingHandCursor)
            lay.addWidget(b)
            return b

        self.reset_btn = button("reset", "Back to start")
        self.prev_btn = button("prev", "Previous step")
        self.play_btn = button("play", "Play", "play")
        self.next_btn = button("next", "Next step")
        self._icons = {k: make_icon(k, T.ON_AMBER) for k in ("play", "pause")}

        lay.addSpacing(8)
        self.step_label = QLabel("Step -")
        self.step_label.setFont(T.mono_font(12, medium=False))
        self.step_label.setStyleSheet(f"color:{T.TEXT3};")
        lay.addWidget(self.step_label)
        lay.addStretch()
        speed_caption = QLabel("Speed")
        speed_caption.setObjectName("caption")
        lay.addWidget(speed_caption)
        self.speed = QSlider(Qt.Horizontal)
        self.speed.setRange(1, 10)
        self.speed.setValue(2)
        self.speed.setFixedWidth(120)
        lay.addWidget(self.speed)
        self.speed_label = QLabel("1.0×")
        self.speed_label.setFont(T.mono_font(12, medium=False))
        self.speed_label.setStyleSheet(f"color:{T.TEXT2};")
        self.speed_label.setFixedWidth(36)
        lay.addWidget(self.speed_label)

        self.play_btn.clicked.connect(self._toggle)
        self.prev_btn.clicked.connect(ctrl.prev)
        self.next_btn.clicked.connect(ctrl.next)
        self.reset_btn.clicked.connect(ctrl.reset)
        self.speed.valueChanged.connect(self._on_speed)
        ctrl.step_changed.connect(self._on_step)
        ctrl.state_changed.connect(self._on_state)
        theme_signals.changed.connect(self._on_theme_changed)
        ctrl.set_speed(1.0)
        self.set_total(0)

    def _on_theme_changed(self, _dark: bool) -> None:
        self.step_label.setStyleSheet(f"color:{T.TEXT3};")
        self.speed_label.setStyleSheet(f"color:{T.TEXT2};")
        self._icons = {k: make_icon(k, T.ON_AMBER) for k in ("play", "pause")}
        self.reset_btn.setIcon(make_icon("reset", T.TEXT2))
        self.prev_btn.setIcon(make_icon("prev", T.TEXT2))
        self.next_btn.setIcon(make_icon("next", T.TEXT2))
        self._on_state(self._playing)

    def set_total(self, n: int) -> None:
        self._total = n
        for b in (self.reset_btn, self.prev_btn, self.play_btn, self.next_btn):
            b.setEnabled(n > 0)
        self._on_step(self.ctrl.index)

    def _toggle(self) -> None:
        self.ctrl.pause() if self._playing else self.ctrl.play()

    def _on_state(self, playing: bool) -> None:
        self._playing = playing
        self.play_btn.setIcon(self._icons["pause" if playing else "play"])
        self.play_btn.setToolTip("Pause" if playing else "Play")

    def _on_step(self, i: int) -> None:
        text = f"Step {i + 1} of {self._total}" if self._total else "Step -"
        self.step_label.setText(text)

    def _on_speed(self, v: int) -> None:
        self.ctrl.set_speed(v / 2)
        self.speed_label.setText(f"{v / 2:.1f}×")
