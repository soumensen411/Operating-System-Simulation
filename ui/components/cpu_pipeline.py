"""Interactive CPU Core and Ready Queue Pipeline visualizer.
Shows real-time process flow: Ready Queue -> CPU Execution Core -> Completed.
"""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QWidget

from core.models import CpuStep
from styles import colors


class CpuCorePipeline(QWidget):
    """Visualizes the CPU Core status, Ready Queue chips, and Completed list."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(125)
        self._step: CpuStep | None = None
        self._colors: dict[str, str] = {}
        self._pulse = 0.0
        self._pulse_dir = 1.0

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(35)

    def _tick(self):
        self._pulse += 0.05 * self._pulse_dir
        if self._pulse >= 1.0:
            self._pulse = 1.0
            self._pulse_dir = -1.0
        elif self._pulse <= 0.0:
            self._pulse = 0.0
            self._pulse_dir = 1.0
        if self._step and self._step.running:
            self.update()

    def set_colors(self, col_map: dict[str, str]):
        self._colors = dict(col_map)
        self.update()

    def set_step(self, step: CpuStep | None):
        self._step = step
        self.update()

    def clear(self):
        self._step = None
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()

        # Background
        bg = QLinearGradient(0, 0, w, h)
        bg.setColorAt(0, QColor(colors.BG2))
        bg.setColorAt(1, QColor(colors.BG))
        p.fillRect(self.rect(), bg)

        if not self._step:
            p.setPen(QColor(colors.TEXT_MUTED))
            p.setFont(QFont("Segoe UI", 10))
            p.drawText(self.rect(), Qt.AlignCenter, "Ready queue and CPU core status will appear during playback")
            return

        step = self._step
        p.setFont(QFont("Segoe UI", 9))

        # -------------------------------------------------------------
        # 1. Left Section: Ready Queue (max width ~ w * 0.55)
        # -------------------------------------------------------------
        queue_w = max(240, int(w * 0.52))
        p.setPen(QColor(colors.TEXT2))
        p.setFont(QFont("Segoe UI", 8, QFont.DemiBold))
        p.drawText(QRectF(14, 8, queue_w, 18), Qt.AlignLeft, f"READY QUEUE ({len(step.ready_queue)} waiting)")

        chip_y = 32
        chip_h = 44
        chip_w = 78
        chip_gap = 8
        cur_x = 14

        if not step.ready_queue:
            p.setPen(QColor(colors.TEXT_MUTED))
            p.setFont(QFont("Segoe UI", 9))
            p.drawText(QRectF(14, chip_y, 140, chip_h), Qt.AlignVCenter | Qt.AlignLeft, "(Queue is empty)")
        else:
            # Draw chips in queue order
            for idx, pid in enumerate(step.ready_queue):
                if cur_x + chip_w > queue_w - 20:
                    # Overflow indicator
                    p.setPen(QColor(colors.TEXT_MUTED))
                    p.setFont(QFont("Segoe UI", 9, QFont.Bold))
                    p.drawText(QRectF(cur_x, chip_y, 30, chip_h), Qt.AlignCenter, f"+{len(step.ready_queue) - idx}")
                    break

                rem = step.remaining.get(pid, 0)
                col_hex = self._colors.get(pid, colors.ACCENT)
                c = QColor(col_hex)

                # Chip container
                chip_rect = QRectF(cur_x, chip_y, chip_w, chip_h)
                p.setPen(QPen(c, 1.2))
                bg_chip = QColor(c)
                bg_chip.setAlpha(35)
                p.setBrush(bg_chip)
                p.drawRoundedRect(chip_rect, 8, 8)

                # Process badge
                p.setPen(QColor(colors.TEXT))
                p.setFont(QFont("Segoe UI", 10, QFont.Bold))
                p.drawText(QRectF(cur_x, chip_y + 4, chip_w, 18), Qt.AlignCenter, pid)

                # Remaining burst
                p.setPen(QColor(colors.TEXT2))
                p.setFont(QFont("Segoe UI", 8))
                p.drawText(QRectF(cur_x, chip_y + 22, chip_w, 16), Qt.AlignCenter, f"rem: {rem}")

                cur_x += chip_w + chip_gap

        # Flow Arrow: Ready Queue -> CPU Core
        arrow_x = queue_w + 6
        p.setPen(QPen(QColor(colors.ACCENT), 2))
        p.drawLine(int(arrow_x), int(chip_y + chip_h / 2), int(arrow_x + 18), int(chip_y + chip_h / 2))
        p.setBrush(QColor(colors.ACCENT))
        p.drawPolygon([
            QPointF(arrow_x + 22, chip_y + chip_h / 2),
            QPointF(arrow_x + 15, chip_y + chip_h / 2 - 5),
            QPointF(arrow_x + 15, chip_y + chip_h / 2 + 5),
        ])

        # -------------------------------------------------------------
        # 2. Middle Section: CPU Core Engine
        # -------------------------------------------------------------
        core_x = arrow_x + 30
        core_w = 145
        core_h = 76
        core_y = 18
        core_rect = QRectF(core_x, core_y, core_w, core_h)

        running_pid = step.running
        is_running = (running_pid is not None)
        is_context_sw = step.context_switch

        if is_context_sw:
            core_col = QColor(colors.WARNING)
            status_txt = "CONTEXT SWITCH"
        elif is_running:
            core_col = QColor(self._colors.get(running_pid, colors.ACCENT))
            status_txt = f"EXECUTING {running_pid}"
        else:
            core_col = QColor(colors.IDLE)
            status_txt = "CORE IDLE"

        # Outer pulsing glow if active
        if is_running or is_context_sw:
            glow = QRadialGradient(core_x + core_w / 2, core_y + core_h / 2, core_w * 0.7)
            gc = QColor(core_col)
            gc.setAlpha(int(35 + 35 * self._pulse))
            glow.setColorAt(0, gc)
            glow.setColorAt(1, QColor(0, 0, 0, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(glow)
            p.drawRoundedRect(core_rect.adjusted(-6, -6, 6, 6), 14, 14)

        # Core Body
        p.setPen(QPen(core_col, 2.0 if is_running else 1.0))
        core_grad = QLinearGradient(core_x, core_y, core_x, core_y + core_h)
        bg_c = QColor(core_col)
        bg_c.setAlpha(45 if is_running else 20)
        core_grad.setColorAt(0, bg_c)
        core_grad.setColorAt(1, QColor(colors.BG2))
        p.setBrush(core_grad)
        p.drawRoundedRect(core_rect, 10, 10)

        # CPU Icon & Core label
        p.setPen(QColor(colors.TEXT2))
        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        p.drawText(QRectF(core_x + 8, core_y + 6, core_w - 16, 16), Qt.AlignLeft, "⚡ CPU CORE 0")

        # Running process title
        p.setFont(QFont("Segoe UI", 12, QFont.Bold))
        p.setPen(QColor(colors.TEXT if is_running else colors.TEXT_MUTED))
        p.drawText(QRectF(core_x, core_y + 24, core_w, 24), Qt.AlignCenter, running_pid or "Idle")

        # Sub-status
        p.setFont(QFont("Segoe UI", 8, QFont.DemiBold))
        p.setPen(core_col if is_running else QColor(colors.TEXT_MUTED))
        p.drawText(QRectF(core_x, core_y + 50, core_w, 18), Qt.AlignCenter, status_txt)

        # -------------------------------------------------------------
        # 3. Right Section: Completed Processes
        # -------------------------------------------------------------
        comp_x = core_x + core_w + 24
        comp_w = max(100, w - comp_x - 14)
        p.setPen(QColor(colors.TEXT2))
        p.setFont(QFont("Segoe UI", 8, QFont.DemiBold))
        p.drawText(QRectF(comp_x, 8, comp_w, 18), Qt.AlignLeft, f"COMPLETED ({len(step.completed)})")

        if not step.completed:
            p.setPen(QColor(colors.TEXT_MUTED))
            p.setFont(QFont("Segoe UI", 8))
            p.drawText(QRectF(comp_x, chip_y, comp_w, chip_h), Qt.AlignVCenter | Qt.AlignLeft, "None yet")
        else:
            cx = comp_x
            for cpid in step.completed:
                if cx + 46 > w - 10:
                    break
                p.setPen(QPen(QColor(colors.SUCCESS), 1.0))
                bg_comp = QColor(colors.SUCCESS)
                bg_comp.setAlpha(30)
                p.setBrush(bg_comp)
                p.drawRoundedRect(QRectF(cx, chip_y + 6, 44, 28), 6, 6)
                p.setPen(QColor(colors.SUCCESS))
                p.setFont(QFont("Segoe UI", 8, QFont.Bold))
                p.drawText(QRectF(cx, chip_y + 6, 44, 28), Qt.AlignCenter, f"{cpid} ✓")
                cx += 48

