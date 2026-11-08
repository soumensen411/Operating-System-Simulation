"""MemoryBar: horizontal memory map. FrameView: textbook page-replacement grid."""
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

from styles import colors


class MemoryBar(QWidget):
    """blocks = [(start, size, label_or_None)], contiguous from address 0."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(95)
        self._blocks: list[tuple[int, int, str | None]] = []
        self._hi: str | None = None

    def set_blocks(self, blocks, highlight: str | None = None) -> None:
        self._blocks, self._hi = list(blocks), highlight
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor(colors.BG2))
        if not self._blocks:
            p.setPen(QColor(colors.TEXT2))
            p.drawText(self.rect(), Qt.AlignCenter, "Run to see the memory map")
            return
        total = sum(b[1] for b in self._blocks)
        left, top, h = 12, 14, 46
        scale = (self.width() - 2 * left) / total
        names = sorted({lab for _, _, lab in self._blocks if lab})
        p.setFont(QFont("Segoe UI", 9))
        for start, size, label in self._blocks:
            rect = QRectF(left + start * scale, top, size * scale, h)
            fill = colors.IDLE if label is None else colors.color_for(names.index(label))
            p.setPen(QPen(QColor(colors.TEXT), 2) if label and label == self._hi else QPen(QColor(colors.BG), 1))
            p.setBrush(QColor(fill))
            p.drawRect(rect)
            p.setPen(QColor(colors.TEXT))
            if rect.width() > 34:
                p.drawText(rect, Qt.AlignCenter, label if label else f"free\n{size}")
            if rect.width() > 22:
                p.setPen(QColor(colors.TEXT2))
                p.drawText(QRectF(rect.x() - 12, top + h + 4, 40, 16), Qt.AlignLeft, str(start))
        p.setPen(QColor(colors.TEXT2))
        p.drawText(QRectF(self.width() - 60, top + h + 4, 48, 16), Qt.AlignRight, str(total))


class FrameView(QWidget):
    """Columns = page references, rows = frames; revealed up to the current step."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(190)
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
        p.fillRect(self.rect(), QColor(colors.BG2))
        if not self._refs:
            p.setPen(QColor(colors.TEXT2))
            p.drawText(self.rect(), Qt.AlignCenter, "Run to see the page-replacement grid")
            return
        n, left, ch, top = len(self._refs), 78, 30, 12
        cw = max(14.0, min(44.0, (self.width() - left - 12) / n))
        p.setFont(QFont("Segoe UI", 9 if cw >= 28 else 7))

        def cell(k, row, fill, text, outline=None):
            rect = QRectF(left + k * cw + 1, top + row * (ch + 4), cw - 2, ch)
            p.setPen(QPen(QColor(outline), 2) if outline else Qt.NoPen)
            p.setBrush(QColor(fill))
            p.drawRoundedRect(rect, 5, 5)
            p.setPen(QColor(colors.TEXT))
            p.drawText(rect, Qt.AlignCenter, text)

        p.setPen(QColor(colors.TEXT2))
        labels = ["Reference"] + [f"Frame {r}" for r in range(self._frames)] + ["Result"]
        for row, text in enumerate(labels):
            p.drawText(QRectF(8, top + row * (ch + 4), left - 12, ch), Qt.AlignVCenter | Qt.AlignLeft, text)

        for k, pg in enumerate(self._refs):
            st = self._steps[k] if k <= self._upto else None
            fill = (colors.SUCCESS_DIM if st.hit else colors.ERROR_DIM) if st else colors.CARD
            cell(k, 0, fill, str(pg), colors.WARNING if k == self._upto else None)
            if not st:
                continue
            for r in range(self._frames):
                v = st.frames[r]
                prev = self._steps[k - 1].frames[r] if k > 0 else None
                changed = (not st.hit) and v is not None and v != prev
                cell(k, r + 1, colors.CARD, "" if v is None else str(v), colors.AMBER if changed else None)
            cell(k, self._frames + 1, colors.SUCCESS_DIM if st.hit else colors.ERROR_DIM, "H" if st.hit else "F")