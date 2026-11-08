"""Work pool: the units the safety check can lend out right now, one row per resource.

Held units are dim, free units (Work) are bright. While a process is under evaluation
the units it would take turn amber, or the row says how many it is short.
"""
from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QSizePolicy, QWidget

from styles import cpu_theme as T
from ui.components.chit import STEP, chit_grid, paint_chit

ROW_PAD = 16          # space between resource rows
HEAD_H = 20           # name + count line
MAX_COLS = 10


class WorkPool(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._names: list[str] = []
        self._totals: list[int] = []
        self._work: list[int] = []
        self._need: list[int] | None = None
        self._who = ""
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        self.setMinimumWidth(200)

    def set_state(self, names: list[str], totals: list[int], work: list[int],
                  need: list[int] | None = None, who: str = "") -> None:
        self._names, self._totals = list(names), list(totals)
        self._work = [min(w, t) for w, t in zip(work, totals)]
        self._need, self._who = (list(need) if need else None), who
        self.setMinimumHeight(self.sizeHint().height())
        self.update()

    def _cols(self) -> int:
        usable = max(STEP, self.width())
        return max(1, min(MAX_COLS, int(usable // STEP)))

    def sizeHint(self) -> QSize:
        cols = self._cols() if self.width() > 0 else MAX_COLS
        h = 0
        for t in self._totals:
            _, rows = chit_grid(t, cols)
            h += HEAD_H + 8 + rows * STEP + ROW_PAD
        return QSize(240, max(h - ROW_PAD, 0))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.setMinimumHeight(self.sizeHint().height())

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not self._totals:
            p.setPen(QColor(T.TEXT3))
            p.setFont(T.ui_font(12))
            p.drawText(self.rect(), Qt.AlignCenter, "No resources")
            return
        cols = self._cols()
        y = 0.0
        for j, total in enumerate(self._totals):
            work = self._work[j] if j < len(self._work) else 0
            need = self._need[j] if self._need and j < len(self._need) else None

            p.setFont(T.mono_font(12))
            p.setPen(QColor(T.TEXT))
            p.drawText(QRectF(0, y, 80, HEAD_H), Qt.AlignLeft | Qt.AlignVCenter, self._names[j])

            if need is None:
                right, colour = f"{work} free", T.TEXT2
            elif need <= work:
                right, colour = f"needs {need} (free {work}) ✓", T.SAFE
            else:
                shortage = need - work
                right, colour = f"needs {need} (+{shortage} short) ✗", T.DANGER
            p.setFont(T.mono_font(12, medium=False))
            p.setPen(QColor(colour))
            p.drawText(QRectF(0, y, self.width(), HEAD_H), Qt.AlignRight | Qt.AlignVCenter, right)

            take = min(need, work) if need is not None else 0
            held = total - work
            for k in range(total):
                col, row = k % cols, k // cols
                if k < held:
                    state = "held"
                elif k - held < take:
                    state = "claim"
                else:
                    state = "ready"
                paint_chit(p, col * STEP, y + HEAD_H + 8 + row * STEP, state)
            _, rows = chit_grid(total, cols)
            y += HEAD_H + 8 + rows * STEP + ROW_PAD
