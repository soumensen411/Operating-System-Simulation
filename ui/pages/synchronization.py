"""Process Synchronization page — animated state visualizer with step-by-step playback."""
from __future__ import annotations

import time

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QHBoxLayout, QWidget
from qfluentwidgets import (
    ComboBox,
    InfoBar,
    InfoBarPosition,
)

from algorithms.synchronization import (
    critical_section,
    producer_consumer,
    readers_writers,
    semaphore,
)
from services.history_service import get_history
from services.playback_controller import PlaybackController
from styles import colors
from ui.components.page_shell import PageShell
from ui.components.simulation_controls import SimulationControls
from ui.components.spin_box import SpinBox
from ui.components.widgets import button, divider, label, panel, text_input

TECHNIQUES = ["Semaphore", "Producer-Consumer", "Readers-Writers", "Peterson's Solution"]

SAMPLES = {
    "Semaphore": "P1:wait P2:wait P1:signal P3:wait P2:signal P3:signal",
    "Producer-Consumer": "P P C P C C P P C",
    "Readers-Writers": "R:1 R:2 W:3 R:4 W:5",
    "Peterson's Solution": "P0:enter P1:enter P0:exit P1:exit",
}


class SyncStateVisualizer(QWidget):
    """Animated visualization of synchronization state (semaphore, buffer, CS)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(260)
        self._step = None
        self._technique = "Semaphore"
        self._pulse = 0.0
        self._pulse_dir = 1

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

    def _tick(self):
        self._pulse += 0.04 * self._pulse_dir
        if self._pulse >= 1.0:
            self._pulse, self._pulse_dir = 1.0, -1
        elif self._pulse <= 0.0:
            self._pulse, self._pulse_dir = 0.0, 1
        if self._step:
            self.update()

    def set_technique(self, tech: str):
        self._technique = tech
        self.update()

    def set_step(self, step):
        self._step = step
        self.update()

    def clear(self):
        self._step = None
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()

        bg = QLinearGradient(0, 0, w, h)
        bg.setColorAt(0, QColor(colors.BG2))
        bg.setColorAt(1, QColor(colors.BG))
        p.fillRect(self.rect(), bg)

        if not self._step:
            p.setPen(QColor(colors.TEXT_MUTED))
            p.setFont(QFont("Segoe UI", 11))
            p.drawText(self.rect(), Qt.AlignCenter, "▶  Run a simulation to see the state visualization")
            return

        step = self._step
        tech = self._technique

        if tech == "Semaphore":
            self._paint_semaphore(p, w, h, step)
        elif tech == "Producer-Consumer":
            self._paint_producer_consumer(p, w, h, step)
        elif tech == "Readers-Writers":
            self._paint_readers_writers(p, w, h, step)
        elif tech == "Peterson's Solution":
            self._paint_petersons(p, w, h, step)

    def _draw_card(self, p, x, y, w, h, label, value, accent_color):
        """Draw a glassmorphic info card."""
        rect = QRectF(x, y, w, h)
        p.setPen(QPen(QColor(accent_color), 1))
        bg = QColor(accent_color)
        bg.setAlpha(20)
        p.setBrush(bg)
        p.drawRoundedRect(rect, 12, 12)

        p.setPen(QColor(colors.TEXT2))
        p.setFont(QFont("Segoe UI", 9))
        p.drawText(QRectF(x + 10, y + 6, w - 20, 16), Qt.AlignLeft, label)

        p.setPen(QColor(colors.TEXT))
        p.setFont(QFont("Segoe UI", 16, QFont.Bold))
        p.drawText(QRectF(x + 10, y + 24, w - 20, 30), Qt.AlignLeft | Qt.AlignVCenter, str(value))

    def _draw_glow_circle(self, p, cx, cy, radius, color_hex, label):
        """Draw a glowing circle with label."""
        glow_c = QColor(color_hex)
        glow_c.setAlpha(int(30 + 30 * self._pulse))
        p.setPen(Qt.NoPen)
        p.setBrush(glow_c)
        p.drawEllipse(QRectF(cx - radius * 1.5, cy - radius * 1.5, radius * 3, radius * 3))

        p.setBrush(QColor(color_hex))
        p.drawEllipse(QRectF(cx - radius, cy - radius, radius * 2, radius * 2))

        p.setPen(QColor(colors.TEXT))
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.drawText(QRectF(cx - 30, cy - 8, 60, 16), Qt.AlignCenter, label)

    def _paint_semaphore(self, p, w, h, step):
        p.setPen(QColor(colors.TEXT2))
        p.setFont(QFont("Segoe UI", 9, QFont.DemiBold))
        p.drawText(QRectF(20, 8, w, 20), Qt.AlignLeft, "SEMAPHORE STATE")

        # Semaphore value
        val = step.semaphore_value if step.semaphore_value is not None else 0
        color = colors.SUCCESS if val > 0 else (colors.WARNING if val == 0 else colors.ERROR)
        self._draw_card(p, 30, 40, 140, 65, "Semaphore", str(val), color)

        # Active thread
        active = step.active_thread or "—"
        self._draw_card(p, 190, 40, 140, 65, "Active Thread", active, colors.ACCENT)

        # Blocked queue
        blocked = step.blocked_queue
        self._draw_card(p, 350, 40, 200, 65, "Blocked Queue",
                        ", ".join(blocked) if blocked else "(empty)", colors.ACCENT2)

        # Visual: circles for blocked processes
        start_x = 30
        cy = 150
        for i, pid in enumerate(blocked):
            self._draw_glow_circle(p, start_x + i * 60 + 25, cy, 18, colors.ERROR, pid)

        # Action text
        p.setPen(QColor(colors.TEXT))
        p.setFont(QFont("Segoe UI", 11))
        p.drawText(QRectF(20, h - 50, w - 40, 30), Qt.AlignLeft | Qt.AlignVCenter,
                   f"t={step.time}:  {step.action}")

    def _paint_producer_consumer(self, p, w, h, step):
        p.setPen(QColor(colors.TEXT2))
        p.setFont(QFont("Segoe UI", 9, QFont.DemiBold))
        p.drawText(QRectF(20, 8, w, 20), Qt.AlignLeft, "PRODUCER-CONSUMER (BOUNDED BUFFER)")

        buf_size = step.buffer_size or 5
        buf = step.buffer or ()

        # Buffer visualization - slots
        slot_w = min(80, (w - 80) / max(1, buf_size))
        buf_y = 60
        slot_h = 50

        for i in range(buf_size):
            x = 30 + i * (slot_w + 6)
            rect = QRectF(x, buf_y, slot_w, slot_h)
            if i < len(buf):
                # Filled slot
                p.setPen(QPen(QColor(colors.ACCENT), 1.5))
                fill = QColor(colors.ACCENT)
                fill.setAlpha(40)
                p.setBrush(fill)
                p.drawRoundedRect(rect, 8, 8)
                p.setPen(QColor(colors.TEXT))
                p.setFont(QFont("Segoe UI", 8))
                label = buf[i] if len(buf[i]) < 10 else buf[i][:8] + "…"
                p.drawText(rect, Qt.AlignCenter, label)
            else:
                # Empty slot
                p.setPen(QPen(QColor(colors.IDLE), 1))
                p.setBrush(QColor(colors.IDLE))
                p.drawRoundedRect(rect, 8, 8)
                p.setPen(QColor(colors.TEXT_MUTED))
                p.setFont(QFont("Segoe UI", 8))
                p.drawText(rect, Qt.AlignCenter, "empty")

        # Semaphore cards
        empty_v = step.empty_sem if step.empty_sem is not None else 0
        full_v = step.full_sem if step.full_sem is not None else 0
        self._draw_card(p, 30, 130, 130, 55, "Empty Slots", str(empty_v), colors.SUCCESS)
        self._draw_card(p, 180, 130, 130, 55, "Full Slots", str(full_v), colors.WARNING)
        self._draw_card(p, 330, 130, 150, 55, "Active",
                        step.active_thread or "—", colors.ACCENT)

        # Action text
        p.setPen(QColor(colors.TEXT))
        p.setFont(QFont("Segoe UI", 11))
        p.drawText(QRectF(20, h - 50, w - 40, 30), Qt.AlignLeft | Qt.AlignVCenter,
                   f"t={step.time}:  {step.action}")

    def _paint_readers_writers(self, p, w, h, step):
        p.setPen(QColor(colors.TEXT2))
        p.setFont(QFont("Segoe UI", 9, QFont.DemiBold))
        p.drawText(QRectF(20, 8, w, 20), Qt.AlignLeft, "READERS-WRITERS STATE")

        # State cards
        rc = step.read_count if step.read_count is not None else 0
        rw = "LOCKED" if step.rw_mutex_locked else "FREE"
        rw_color = colors.ERROR if step.rw_mutex_locked else colors.SUCCESS

        self._draw_card(p, 30, 40, 130, 60, "Read Count", str(rc), colors.ACCENT)
        self._draw_card(p, 180, 40, 150, 60, "rw_mutex", rw, rw_color)

        # Active readers
        readers = step.active_readers or ()
        writers = step.active_writers or ()
        waiting_list = step.waiting or ()

        cy = 140
        p.setPen(QColor(colors.TEXT2))
        p.setFont(QFont("Segoe UI", 9))
        p.drawText(QRectF(20, cy - 18, 200, 16), Qt.AlignLeft, "Active Readers:")
        for i, r in enumerate(readers):
            self._draw_glow_circle(p, 40 + i * 55, cy + 20, 16, colors.ACCENT, r)

        p.drawText(QRectF(20, cy + 52, 200, 16), Qt.AlignLeft, "Active Writers:")
        for i, wr in enumerate(writers):
            self._draw_glow_circle(p, 40 + i * 55, cy + 90, 16, colors.ERROR, wr)

        if waiting_list:
            p.drawText(QRectF(w // 2, cy - 18, 200, 16), Qt.AlignLeft, "Waiting:")
            for i, wt in enumerate(waiting_list):
                self._draw_glow_circle(p, w // 2 + 20 + i * 55, cy + 20, 16, colors.WARNING, wt)

        p.setPen(QColor(colors.TEXT))
        p.setFont(QFont("Segoe UI", 11))
        p.drawText(QRectF(20, h - 50, w - 40, 30), Qt.AlignLeft | Qt.AlignVCenter,
                   f"t={step.time}:  {step.action}")

    def _paint_petersons(self, p, w, h, step):
        p.setPen(QColor(colors.TEXT2))
        p.setFont(QFont("Segoe UI", 9, QFont.DemiBold))
        p.drawText(QRectF(20, 8, w, 20), Qt.AlignLeft, "PETERSON'S SOLUTION — MUTUAL EXCLUSION")

        flags = step.flag or (False, False)
        turn = step.turn if step.turn is not None else 0
        in_cs = step.in_cs
        waiting_list = step.waiting or ()

        # Process circles
        for i, pid in enumerate(["P0", "P1"]):
            cx = 100 + i * 200
            cy = 90
            is_in_cs = (in_cs == pid)
            is_waiting = pid in waiting_list
            flag_val = flags[i] if i < len(flags) else False

            color = colors.SUCCESS if is_in_cs else (colors.WARNING if is_waiting else colors.IDLE)
            self._draw_glow_circle(p, cx, cy, 28, color, pid)

            # Status below
            status = "IN CS" if is_in_cs else ("WAITING" if is_waiting else "IDLE")
            p.setPen(QColor(color))
            p.setFont(QFont("Segoe UI", 9, QFont.Bold))
            p.drawText(QRectF(cx - 40, cy + 35, 80, 16), Qt.AlignCenter, status)

            # Flag value
            p.setPen(QColor(colors.TEXT2))
            p.setFont(QFont("Segoe UI", 9))
            p.drawText(QRectF(cx - 40, cy + 52, 80, 16), Qt.AlignCenter,
                       f"flag[{i}]={flag_val}")

        # Turn indicator
        self._draw_card(p, w // 2 - 60, 160, 120, 55, "Turn", f"P{turn}", colors.ACCENT)

        # CS box
        cs_x, cs_y = w // 2 - 80, 50
        cs_rect = QRectF(cs_x, cs_y, 160, 40)
        cs_color = colors.SUCCESS if in_cs else colors.IDLE
        p.setPen(QPen(QColor(cs_color), 1.5))
        bg_cs = QColor(cs_color)
        bg_cs.setAlpha(25)
        p.setBrush(bg_cs)
        p.drawRoundedRect(cs_rect, 10, 10)
        p.setPen(QColor(colors.TEXT))
        p.setFont(QFont("Segoe UI", 10, QFont.Bold))
        cs_text = f"CS: {in_cs}" if in_cs else "CS: (empty)"
        p.drawText(cs_rect, Qt.AlignCenter, cs_text)

        p.setPen(QColor(colors.TEXT))
        p.setFont(QFont("Segoe UI", 11))
        p.drawText(QRectF(20, h - 50, w - 40, 30), Qt.AlignLeft | Qt.AlignVCenter,
                   f"t={step.time}:  {step.action}")


class SyncPage(PageShell):
    def __init__(self, parent=None):
        super().__init__(
            "sync", "Process synchronization",
            "Step through semaphores, producer-consumer, readers-writers and Peterson's "
            "algorithm as scripted sequences (not real threads)", parent=parent)
        self.result = None
        self.ctrl = PlaybackController(self)
        root = self.content

        # Configuration
        card, cl = panel()
        cl.addWidget(label("Configuration", "sectionTitle"))

        bar = QHBoxLayout()
        bar.setSpacing(12)
        self.technique = ComboBox()
        self.technique.addItems(TECHNIQUES)
        self.technique.setFixedWidth(220)

        self.param_spin = SpinBox(1, 20, 1)
        self.param_label = label("Initial value", "caption")
        self.buf_spin = SpinBox(1, 20, 3)
        self.buf_label = label("Buffer size", "caption")

        run_btn = button("Run simulation", "primary", 36)
        reset_btn = button("Reset sample")

        for w in (label("Technique", "caption"), self.technique,
                  self.param_label, self.param_spin, self.buf_label, self.buf_spin):
            bar.addWidget(w)
        bar.addStretch()
        bar.addWidget(reset_btn)
        bar.addWidget(run_btn)
        cl.addLayout(bar)

        input_row = QHBoxLayout()
        input_row.setSpacing(12)
        self.input_label = label("Operations", "caption")
        self.input_edit = text_input(SAMPLES["Semaphore"])
        input_row.addWidget(self.input_label)
        input_row.addWidget(self.input_edit, 1)
        cl.addLayout(input_row)

        self.hint_label = label("", "caption")
        cl.addWidget(self.hint_label)
        root.addWidget(card)

        # Visualization
        vis_card, vis_lay = panel()
        vis_lay.addWidget(label("State", "sectionTitle"))
        self.visualizer = SyncStateVisualizer()
        vis_lay.addWidget(self.visualizer)
        self.status_label = label("Press 'Run simulation' to start.", "caption")
        vis_lay.addWidget(self.status_label)
        vis_lay.addWidget(divider())
        self.transport = SimulationControls(self.ctrl)
        vis_lay.addWidget(self.transport)
        root.addWidget(vis_card)

        # Summary
        desc_card, desc_lay = panel()
        desc_lay.addWidget(label("Result", "sectionTitle"))
        self.desc_label = label("-")
        self.desc_label.setWordWrap(True)
        desc_lay.addWidget(self.desc_label)
        root.addWidget(desc_card)
        root.addStretch()

        # Connections
        run_btn.clicked.connect(self.run)
        reset_btn.clicked.connect(self._reset_sample)
        self.technique.currentTextChanged.connect(self._on_technique_changed)
        self.ctrl.step_changed.connect(self._show_step)
        self.ctrl.state_changed.connect(self.visualizer.set_playing)

        self._on_technique_changed(self.technique.currentText())

    def _on_technique_changed(self, tech):
        is_sem = tech == "Semaphore"
        is_pc = tech == "Producer-Consumer"
        is_rw = tech == "Readers-Writers"
        is_pet = tech == "Peterson's Solution"

        self.param_label.setVisible(is_sem)
        self.param_spin.setVisible(is_sem)
        self.buf_label.setVisible(is_pc)
        self.buf_spin.setVisible(is_pc)

        self.input_edit.setText(SAMPLES.get(tech, ""))
        self.visualizer.set_technique(tech)
        self.visualizer.clear()

        if is_sem:
            self.hint_label.setText("Format: P1:wait P2:wait P1:signal  (process:operation)")
        elif is_pc:
            self.hint_label.setText("Format: P P C P C C  (P=produce, C=consume)")
        elif is_rw:
            self.hint_label.setText("Format: R:1 R:2 W:3  (R/W:arrival_time)")
        elif is_pet:
            self.hint_label.setText("Format: P0:enter P1:enter P0:exit  (P0/P1:enter/exit)")

    def _reset_sample(self):
        tech = self.technique.currentText()
        self.input_edit.setText(SAMPLES.get(tech, ""))
        self.param_spin.setValue(1)
        self.buf_spin.setValue(3)

    def _parse_input(self):
        tech = self.technique.currentText()
        text = self.input_edit.text().strip()
        if not text:
            raise ValueError("Input is empty.")

        if tech == "Semaphore":
            ops = []
            for token in text.split():
                parts = token.split(":")
                if len(parts) != 2:
                    raise ValueError(f"Bad token '{token}'. Use format: P1:wait")
                ops.append((parts[0], parts[1]))
            return ops

        elif tech == "Producer-Consumer":
            seq = []
            for token in text.split():
                t = token.strip().upper()
                if t not in ("P", "C"):
                    raise ValueError(f"Bad token '{token}'. Use P or C.")
                seq.append(t)
            return seq

        elif tech == "Readers-Writers":
            events = []
            for token in text.split():
                parts = token.split(":")
                if len(parts) != 2:
                    raise ValueError(f"Bad token '{token}'. Use format: R:1")
                events.append((parts[0].upper(), int(parts[1])))
            return events

        elif tech == "Peterson's Solution":
            ops = []
            for token in text.split():
                parts = token.split(":")
                if len(parts) != 2:
                    raise ValueError(f"Bad token '{token}'. Use format: P0:enter")
                ops.append((parts[0], parts[1]))
            return ops

    def run(self):
        tech = self.technique.currentText()
        try:
            parsed = self._parse_input()
        except ValueError as e:
            InfoBar.error("Invalid input", str(e), duration=4000,
                          position=InfoBarPosition.TOP, parent=self.window())
            return

        try:
            t0 = time.perf_counter()
            if tech == "Semaphore":
                self.result = semaphore.simulate(self.param_spin.value(), parsed)
            elif tech == "Producer-Consumer":
                self.result = producer_consumer.simulate(self.buf_spin.value(), parsed)
            elif tech == "Readers-Writers":
                self.result = readers_writers.simulate(parsed)
            elif tech == "Peterson's Solution":
                self.result = critical_section.simulate(parsed)
            ms = (time.perf_counter() - t0) * 1000
        except (ValueError, Exception) as e:
            InfoBar.error("Simulation error", str(e), duration=4000,
                          position=InfoBarPosition.TOP, parent=self.window())
            return

        get_history().record(
            "Synchronization", self.result.algorithm,
            {}, self.result.metrics, ms)

        self.ctrl.load(len(self.result.steps))
        self.transport.set_total(len(self.result.steps))
        self.desc_label.setText(self.result.description)
        self._show_step(0)

    def _show_step(self, i):
        if not self.result or not self.result.steps:
            return
        step = self.result.steps[i]
        self.visualizer.set_step(step)
        self.status_label.setText(
            f"Step {i + 1}/{len(self.result.steps)}  │  {step.action}"
        )
