"""MemoryBar: animated horizontal memory map. FrameView: animated page-replacement grid."""
from __future__ import annotations

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QWidget
from styles import colors


class MemoryBar(QWidget):
    """blocks = [(start, size, label_or_None)], contiguous from address 0."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(110)
        self._blocks: list[tuple[int, int, str | None]] = []
        self._hi: str | None = None

    def set_blocks(self, blocks, highlight: str | None = None) -> None:
        self._blocks, self._hi = list(blocks), highlight
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()

        # Background gradient
        bg = QLinearGradient(0, 0, w, h)
        bg.setColorAt(0, QColor(colors.BG2))
        bg.setColorAt(1, QColor(colors.BG))
        p.fillRect(self.rect(), bg)

        if not self._blocks:
            p.setPen(QColor(colors.TEXT_MUTED))
            p.setFont(QFont("Segoe UI", 11))
            p.drawText(self.rect(), Qt.AlignCenter, "▶  Run to see the memory map")
            return

        total = sum(b[1] for b in self._blocks)
        left, top, bar_h = 16, 20, 50
        scale = (w - 2 * left) / total
        names = sorted({lab for _, _, lab in self._blocks if lab})
        p.setFont(QFont("Segoe UI", 9))

        for start, size, label in self._blocks:
            rect = QRectF(left + start * scale, top, size * scale, bar_h)
            is_highlight = label and label == self._hi

            if label is None:
                # Free block
                p.setPen(QPen(QColor(colors.IDLE), 1))
                p.setBrush(QColor(colors.IDLE))
                p.drawRoundedRect(rect, 4, 4)
                p.setPen(QColor(colors.TEXT_MUTED))
                if rect.width() > 34:
                    p.drawText(rect, Qt.AlignCenter, f"free\n{size}")
            else:
                fill_hex = colors.color_for(names.index(label))
                fill = QColor(fill_hex)

                if is_highlight:
                    # Highlight with glow border
                    grad = QLinearGradient(rect.x(), rect.y(), rect.x() + rect.width(), rect.y() + rect.height())
                    grad.setColorAt(0, fill.lighter(130))
                    grad.setColorAt(1, fill)
                    p.setBrush(grad)
                    p.setPen(QPen(QColor(colors.TEXT), 2.5))
                else:
                    p.setPen(QPen(QColor(colors.BG), 1))
                    p.setBrush(fill)
                p.drawRoundedRect(rect, 4, 4)

                p.setPen(QColor(colors.TEXT))
                if rect.width() > 34:
                    p.drawText(rect, Qt.AlignCenter, label)

            # Address tick
            if rect.width() > 22:
                p.setPen(QColor(colors.TEXT_MUTED))
                p.setFont(QFont("Segoe UI", 7))
                p.drawText(QRectF(rect.x() - 12, top + bar_h + 6, 40, 14), Qt.AlignLeft, str(start))
                p.setFont(QFont("Segoe UI", 9))

        # End address
        p.setPen(QColor(colors.TEXT_MUTED))
        p.setFont(QFont("Segoe UI", 7))
        p.drawText(QRectF(w - 50, top + bar_h + 6, 40, 14), Qt.AlignRight, str(total))


class FrameView(QWidget):
    """Columns = page references, rows = frames; revealed up to the current step."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(210)
        self._refs: list[int] = []
        self._steps = []
        self._frames = 0
        self._upto = 0

    def set_data(self, refs, steps) -> None:
        self._refs, self._steps = list(refs), list(steps)
        self._frames = len(steps[0].frames) if steps else 0
        self._upto = 0
        self.update()

    def set_step(self, i: int) -> None:
        self._upto = i
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()

        bg = QLinearGradient(0, 0, w, h)
        bg.setColorAt(0, QColor(colors.BG2))
        bg.setColorAt(1, QColor(colors.BG))
        p.fillRect(self.rect(), bg)

        if not self._refs:
            p.setPen(QColor(colors.TEXT_MUTED))
            p.setFont(QFont("Segoe UI", 11))
            p.drawText(self.rect(), Qt.AlignCenter, "▶  Run to see the page-replacement grid")
            return

        n, left, ch, top = len(self._refs), 78, 30, 12
        cw = max(14.0, min(44.0, (w - left - 12) / n))
        p.setFont(QFont("Segoe UI", 9 if cw >= 28 else 7))

        def cell(k, row, fill, text, outline=None):
            rect = QRectF(left + k * cw + 1, top + row * (ch + 4), cw - 2, ch)
            if outline:
                p.setPen(QPen(QColor(outline), 2))
            else:
                p.setPen(Qt.NoPen)
            p.setBrush(QColor(fill))
            p.drawRoundedRect(rect, 6, 6)
            p.setPen(QColor(colors.TEXT))
            p.drawText(rect, Qt.AlignCenter, text)

        # Row labels
        p.setPen(QColor(colors.TEXT2))
        labels = ["Reference"] + [f"Frame {r}" for r in range(self._frames)] + ["Result"]
        for row, text in enumerate(labels):
            p.drawText(QRectF(8, top + row * (ch + 4), left - 12, ch), Qt.AlignVCenter | Qt.AlignLeft, text)

        for k, pg in enumerate(self._refs):
            st = self._steps[k] if k <= self._upto else None

            # Reference row header — colored by hit/fault
            if st:
                fill = colors.SUCCESS if st.hit else colors.ERROR
            else:
                fill = colors.CARD_SOLID
            outline = colors.ACCENT if k == self._upto else None
            cell(k, 0, fill, str(pg), outline)

            if not st:
                continue

            # Frame contents
            for r, val in enumerate(st.frames):
                is_new = (val == pg and not st.hit) or (hasattr(st, 'replaced') and val == pg)
                cf = colors.ACCENT_DIM if val == pg else colors.CARD_SOLID
                cell(k, r + 1, cf, str(val) if val is not None else "—",
                     colors.ACCENT if (k == self._upto and val == pg) else None)

            # Result row
            label = "HIT" if st.hit else "FAULT"
            cf = colors.SUCCESS_DIM if st.hit else colors.ERROR_DIM
            cell(k, self._frames + 1, cf, label,
                 colors.SUCCESS if (st.hit and k == self._upto) else (
                     colors.ERROR if (not st.hit and k == self._upto) else None))
