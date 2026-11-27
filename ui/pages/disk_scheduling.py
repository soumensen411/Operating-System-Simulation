"""Disk Scheduling page — animated seek head visualizer with step-by-step playback."""
from __future__ import annotations

import time

from PySide6.QtCore import Property, QPointF, QPropertyAnimation, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QHBoxLayout, QWidget
from qfluentwidgets import (
    ComboBox,
    InfoBar,
    InfoBarPosition,
)

from algorithms.disk import ALGORITHMS, simulate_disk
from services.history_service import get_history
from services.playback_controller import PlaybackController, fit_animation_ms
from styles import colors
from ui.components.page_shell import PageShell
from ui.components.simulation_controls import SimulationControls
from ui.components.spin_box import SpinBox
from ui.components.stat_card import StatCard
from ui.components.widgets import button, divider, label, panel, text_input


class DiskArmVisualizer(QWidget):
    """Animated disk arm sweep — shows head moving across tracks."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(320)
        self._result = None
        self._step_idx = -1
        self._head_x = 0.0
        self._pulse = 0.0
        self._pulse_dir = 1

        self._head_anim = QPropertyAnimation(self, b"head_pos")
        self._head_anim.setDuration(350)

        self._on_screen = self._playing = False
        self._timer = QTimer(self)          # decorative pulse: see _sync_pulse
        self._timer.timeout.connect(self._tick)

    def showEvent(self, e):
        super().showEvent(e)
        self._on_screen = True
        self._sync_pulse()

    def hideEvent(self, e):
        super().hideEvent(e)
        self._on_screen = False
        self._sync_pulse()

    def set_playing(self, playing: bool) -> None:
        self._playing = playing
        self._sync_pulse()

    def _sync_pulse(self) -> None:
        """Animate the glow only while visible and playing; otherwise hold a steady glow.

        A paused page used to repaint its whole canvas 33 times a second for nothing.
        """
        if self._on_screen and self._playing:
            if not self._timer.isActive():
                self._timer.start(30)
        else:
            self._timer.stop()
            self._pulse = 0.6
            self.update()

    def set_step_interval(self, ms: int) -> None:
        self._head_anim.setDuration(fit_animation_ms(ms, 350))

    def _get_head(self):
        return self._head_x

    def _set_head(self, v):
        self._head_x = v
        self.update()

    head_pos = Property(float, _get_head, _set_head)

    def _tick(self):
        self._pulse += 0.04 * self._pulse_dir
        if self._pulse >= 1.0:
            self._pulse, self._pulse_dir = 1.0, -1
        elif self._pulse <= 0.0:
            self._pulse, self._pulse_dir = 0.0, 1
        if self._result:
            self.update()

    def set_result(self, result, disk_size=200):
        self._result = result
        self._disk_size = disk_size
        self._step_idx = -1
        if result:
            self.set_step(0)
        else:
            self._head_x = 0
            self.update()

    def set_step(self, idx):
        if not self._result or idx < 0 or idx >= len(self._result.steps):
            return
        self._step_idx = idx
        step = self._result.steps[idx]
        target_x = float(step.target)

        self._head_anim.stop()
        self._head_anim.setStartValue(self._head_x)
        self._head_anim.setEndValue(target_x)
        self._head_anim.start()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()

        # Background
        bg = QLinearGradient(0, 0, w, h)
        bg.setColorAt(0, QColor(colors.BG2))
        bg.setColorAt(1, QColor(colors.BG))
        p.fillRect(self.rect(), bg)

        if not self._result:
            p.setPen(QColor(colors.TEXT_MUTED))
            p.setFont(QFont("Segoe UI", 11))
            p.drawText(self.rect(), Qt.AlignCenter, "▶  Run a simulation to see the disk arm sweep")
            return

        margin_l, margin_r = 60, 30
        track_y_start = 50
        track_y_end = h - 40
        track_w = w - margin_l - margin_r
        disk_size = self._disk_size

        # Title
        p.setPen(QColor(colors.TEXT2))
        p.setFont(QFont("Segoe UI", 9, QFont.DemiBold))
        p.drawText(QRectF(margin_l, 8, track_w, 22), Qt.AlignLeft | Qt.AlignVCenter, "DISK ARM SWEEP")

        # Draw track ruler at top
        p.setFont(QFont("Segoe UI", 8))
        ruler_y = track_y_start - 10
        for tick in range(0, disk_size, max(1, disk_size // 10)):
            tx = margin_l + (tick / disk_size) * track_w
            p.setPen(QPen(QColor(colors.TEXT_MUTED), 0.5))
            p.drawLine(int(tx), int(ruler_y), int(tx), int(ruler_y + 6))
            p.setPen(QColor(colors.TEXT_MUTED))
            p.drawText(QRectF(tx - 16, ruler_y - 16, 32, 14), Qt.AlignCenter, str(tick))

        # Draw all request points as dots
        steps = self._result.steps
        all_requests = set()
        if steps:
            all_requests = set(self._result.sequence)

        for track in all_requests:
            tx = margin_l + (track / disk_size) * track_w
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(colors.IDLE))
            p.drawEllipse(QPointF(tx, ruler_y + 12), 3, 3)

        # Draw the seek path as connected line segments
        if self._step_idx >= 0:
            p.setFont(QFont("Segoe UI", 9))
            path_points = []
            # Start from initial head
            if steps:
                first_head = steps[0].head_pos
                path_points.append(first_head)

            for i in range(min(self._step_idx + 1, len(steps))):
                path_points.append(steps[i].target)

            # Draw path segments vertically (time goes down)
            if len(path_points) >= 2:
                num_segs = len(path_points) - 1
                y_step = (track_y_end - track_y_start) / max(1, len(steps))

                for si in range(num_segs):
                    x1 = margin_l + (path_points[si] / disk_size) * track_w
                    x2 = margin_l + (path_points[si + 1] / disk_size) * track_w
                    y1 = track_y_start + si * y_step
                    y2 = track_y_start + (si + 1) * y_step

                    is_current = (si == self._step_idx)
                    if is_current:
                        pen = QPen(QColor(colors.ACCENT), 2.5)
                    elif si < self._step_idx:
                        pen = QPen(QColor(colors.ACCENT2), 1.5)
                    else:
                        pen = QPen(QColor(colors.IDLE), 1)
                    p.setPen(pen)
                    p.drawLine(int(x1), int(y1), int(x2), int(y2))

                    # Draw node circles
                    if si == 0:
                        # Start point
                        p.setPen(Qt.NoPen)
                        p.setBrush(QColor(colors.SUCCESS))
                        p.drawEllipse(QPointF(x1, y1), 5, 5)
                        p.setPen(QColor(colors.TEXT2))
                        p.drawText(QRectF(x1 + 8, y1 - 8, 50, 16), Qt.AlignLeft, str(path_points[si]))

                    # Target point
                    color = colors.ACCENT if is_current else colors.ACCENT2_LIGHT
                    p.setPen(Qt.NoPen)
                    p.setBrush(QColor(color))
                    radius = 6 if is_current else 4
                    p.drawEllipse(QPointF(x2, y2), radius, radius)

                    if is_current:
                        # Glow around current
                        glow_c = QColor(colors.ACCENT)
                        glow_c.setAlpha(int(40 + 30 * self._pulse))
                        p.setBrush(glow_c)
                        p.drawEllipse(QPointF(x2, y2), 10, 10)
                        p.setBrush(QColor(color))
                        p.drawEllipse(QPointF(x2, y2), 6, 6)

                    # Track label
                    p.setPen(QColor(colors.TEXT))
                    p.setFont(QFont("Segoe UI", 8))
                    p.drawText(QRectF(x2 + 8, y2 - 8, 50, 16), Qt.AlignLeft, str(path_points[si + 1]))

            # Current head position indicator (animated)
            head_x = margin_l + (self._head_x / disk_size) * track_w
            head_y = track_y_start + self._step_idx * y_step if self._step_idx < len(steps) else track_y_end

            # Head triangle
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(colors.ACCENT))
            tri = QPolygonF([
                QPointF(head_x, ruler_y + 18),
                QPointF(head_x - 5, ruler_y + 25),
                QPointF(head_x + 5, ruler_y + 25),
            ])
            p.drawPolygon(tri)


class DiskSchedulingPage(PageShell):
    def __init__(self, parent=None):
        super().__init__(
            "disk", "Disk scheduling",
            "Compare FCFS, SSTF, SCAN, C-SCAN, LOOK and C-LOOK on the same request queue",
            parent=parent)
        self.result = None
        self.ctrl = PlaybackController(self)
        root = self.content

        # Configuration
        card, cl = panel()
        cl.addWidget(label("Configuration", "sectionTitle"))

        bar = QHBoxLayout()
        bar.setSpacing(12)
        self.algo = ComboBox()
        self.algo.addItems(list(ALGORITHMS))
        self.head_spin = SpinBox(0, 199, 53)
        self.disk_size_spin = SpinBox(10, 10000, 200)
        self.requests_edit = text_input("98 183 37 122 14 124 65 67", width=None)
        self.direction = ComboBox()
        self.direction.addItems(["right", "left"])
        self.direction.setFixedWidth(90)

        run_btn = button("Run simulation", "primary", 36)
        reset_btn = button("Reset sample")

        for w in (label("Algorithm", "caption"), self.algo,
                  label("Head", "caption"), self.head_spin,
                  label("Disk size", "caption"), self.disk_size_spin,
                  label("Direction", "caption"), self.direction):
            bar.addWidget(w)
        bar.addStretch()
        bar.addWidget(reset_btn)
        bar.addWidget(run_btn)
        cl.addLayout(bar)

        req_row = QHBoxLayout()
        req_row.setSpacing(12)
        req_row.addWidget(label("Requests", "caption"))
        req_row.addWidget(self.requests_edit, 1)
        cl.addLayout(req_row)
        cl.addWidget(label("Track numbers separated by spaces; each must be between 0 and "
                           "disk size - 1.", "caption"))
        root.addWidget(card)

        # Visualization
        vis_card, vis_lay = panel()
        vis_lay.addWidget(label("Head movement", "sectionTitle"))
        self.visualizer = DiskArmVisualizer()
        vis_lay.addWidget(self.visualizer)
        self.status_label = label("Press 'Run simulation' to start.", "caption")
        vis_lay.addWidget(self.status_label)
        vis_lay.addWidget(divider())
        self.transport = SimulationControls(self.ctrl)
        vis_lay.addWidget(self.transport)
        root.addWidget(vis_card)

        # Metrics
        metric_card, metric_lay = panel()
        metric_lay.addWidget(label("Performance", "sectionTitle"))
        stats_row = QHBoxLayout()
        self.stat_total = StatCard("Total Seek Distance")
        self.stat_avg = StatCard("Avg Seek Distance")
        self.stat_count = StatCard("Total Requests")
        for sc in (self.stat_total, self.stat_avg, self.stat_count):
            stats_row.addWidget(sc)
        metric_lay.addLayout(stats_row)
        root.addWidget(metric_card)
        root.addStretch()

        # Connections
        run_btn.clicked.connect(self.run)
        reset_btn.clicked.connect(self._reset_sample)
        self.ctrl.step_changed.connect(self._show_step)
        self.ctrl.interval_changed.connect(self.visualizer.set_step_interval)
        self.ctrl.state_changed.connect(self.visualizer.set_playing)
        self.visualizer.set_step_interval(self.ctrl.interval)
        self.disk_size_spin.valueChanged.connect(self._sync_head_limit)

    def _sync_head_limit(self, size: int) -> None:
        """The head must stay on the disk: keep its maximum at disk size - 1."""
        self.head_spin.setRange(0, size - 1)

    def _reset_sample(self):
        self.requests_edit.setText("98 183 37 122 14 124 65 67")
        self.disk_size_spin.setValue(200)      # first: it limits the head's maximum
        self.head_spin.setValue(53)
        self.algo.setCurrentText("FCFS")
        self.direction.setCurrentText("right")

    def run(self):
        try:
            text = self.requests_edit.text().replace(",", " ")
            requests = [int(x) for x in text.split() if x.strip()]
            if not requests:
                raise ValueError("Enter at least one request.")
        except ValueError as e:
            InfoBar.error("Invalid input", str(e), duration=4000,
                          position=InfoBarPosition.TOP, parent=self.window())
            return

        head = self.head_spin.value()
        disk_size = self.disk_size_spin.value()
        algo = self.algo.currentText()
        direction = self.direction.currentText()

        try:
            t0 = time.perf_counter()
            self.result = simulate_disk(requests, head, algo,
                                        direction=direction, disk_size=disk_size)
            ms = (time.perf_counter() - t0) * 1000
        except ValueError as e:
            InfoBar.error("Error", str(e), duration=4000,
                          position=InfoBarPosition.TOP, parent=self.window())
            return

        get_history().record(
            "Disk Scheduling", self.result.algorithm,
            {"requests": requests, "head": head, "disk_size": disk_size,
             "direction": direction},
            {"total_seek": self.result.total_seek, "avg_seek": self.result.avg_seek},
            ms)

        self.visualizer.set_result(self.result, disk_size)
        self.ctrl.load(len(self.result.steps))
        self.transport.set_total(len(self.result.steps))

        self.stat_total.set_value(str(self.result.total_seek))
        self.stat_avg.set_value(f"{self.result.avg_seek:.2f}")
        self.stat_count.set_value(str(len(requests)))

        self._show_step(0)

    def _show_step(self, i):
        if not self.result or not self.result.steps:
            return
        step = self.result.steps[i]
        self.visualizer.set_step(i)
        served = ", ".join(str(t) for t in step.served[-3:]) if step.served else "none"
        self.status_label.setText(
            f"Step {i + 1}/{len(self.result.steps)}  │  "
            f"Head: {step.head_pos} → {step.target}  │  "
            f"Seek: {step.seek}  │  "
            f"Pending: {len(step.pending)}  │  "
            f"Recent: {served}"
        )
