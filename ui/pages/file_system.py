"""File system page: block allocation maps and the directory tree, one operation per step."""
from __future__ import annotations

import time
from html import escape

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QLabel, QSizePolicy, QVBoxLayout, QWidget
from qfluentwidgets import InfoBar, InfoBarPosition

from algorithms.filesystem import METHODS, build_tree, format_blocks, parse_ops, simulate_fs
from algorithms.filesystem.allocation import INDEX_CAPACITY, FsResult
from services.history_service import get_history
from services.playback_controller import PlaybackController
from styles import colors
from styles import design as T
from ui.components.form import field, inputs_row
from ui.components.page_shell import PageShell
from ui.components.segmented import Segmented
from ui.components.spin_field import SpinField
from ui.components.transport_bar import TransportBar
from ui.components.widgets import (
    Figure,
    FigureGrid,
    ResponsiveGrid,
    button,
    divider,
    fit_table,
    label,
    make_table,
    panel,
    table_item,
    text_input,
)

SAMPLE_OPS = ("create /home/a.txt 5; create /home/b.txt 3; create /etc/c.conf 6; "
              "delete /home/b.txt; create /var/d.log 7; read /var/d.log; read /home/a.txt")
SAMPLE_BLOCKS = 20
CELL, GAP = 32, 4

METHOD_NOTE = {
    "Contiguous": "Each file is one run of neighbouring blocks. Fast to read, but free space "
                  "breaks into holes that big files cannot use",
    "Linked": "Each block points to the next. Any free block can be used, but reading "
              "means following pointers one by one",
    "Indexed": f"An index block lists the file's blocks (up to {INDEX_CAPACITY} per index "
               "block). Any block is reachable directly, at the cost of index blocks",
}


class BlockMap(QWidget):
    """The disk as a grid of blocks. Colour is the owning file, a dot marks index blocks,
    and the outline marks the blocks touched by the current operation."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._total = 0
        self._names: list[str] = []
        self._step = None
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setFixedHeight(CELL + 8)

    def set_layout(self, total: int, names: list[str]) -> None:
        self._total, self._names, self._step = total, names, None
        self._fit()
        self.update()

    def set_step(self, step) -> None:
        self._step = step
        self.update()

    def _cols(self) -> int:
        return max(4, (self.width() + GAP) // (CELL + GAP))

    def _fit(self) -> None:
        rows = -(-self._total // self._cols()) if self._total else 1
        self.setFixedHeight(rows * (CELL + GAP) + 4)

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        self._fit()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not self._total:
            p.setPen(QColor(T.TEXT3))
            p.setFont(T.ui_font(13))
            p.drawText(self.rect(), Qt.AlignCenter, "Run to see the disk")
            return
        step, cols = self._step, self._cols()
        p.setFont(T.mono_font(10, medium=False))
        for b in range(self._total):
            r, c = divmod(b, cols)
            rect = QRectF(c * (CELL + GAP) + 0.5, r * (CELL + GAP) + 0.5, CELL - 1, CELL - 1)
            owner = step.owners[b] if step else None
            is_index = bool(step) and b in step.index_blocks
            if owner is None:
                p.setPen(QPen(QColor(T.LINE), 1))
                p.setBrush(QColor(T.INSET))
                text_col = QColor(T.TEXT3)
            else:
                base = QColor(colors.color_for(self._names.index(owner)))
                if is_index:
                    base.setAlpha(70)
                    p.setPen(QPen(QColor(colors.color_for(self._names.index(owner))), 1))
                    text_col = QColor(T.TEXT)
                else:
                    p.setPen(Qt.NoPen)
                    text_col = QColor(T.ON_AMBER)
                p.setBrush(base)
            p.drawRoundedRect(rect, 6, 6)
            if step and b in step.touched:
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor(T.TEXT), 1.5))
                p.drawRoundedRect(rect.adjusted(-1.5, -1.5, 1.5, 1.5), 7, 7)
            p.setPen(text_col)
            p.drawText(rect, Qt.AlignCenter, "i" if is_index else str(b))


class FileSystemPage(PageShell):
    def __init__(self, parent=None):
        super().__init__("fileSystem", "File system",
                         "Allocate, delete and read files on a block device and see where "
                         "each block lands", parent=parent)
        self.result: FsResult | None = None
        self.ctrl = PlaybackController(self)
        self.method = Segmented(METHODS)
        self.header_row.addWidget(self.method, 0, Qt.AlignBottom)

        self.blocks = SpinField(4, 256, SAMPLE_BLOCKS)
        self.ops = text_input(SAMPLE_OPS, width=520)
        self.run_btn = button("Run simulation", "primary", 36)
        self.reset_btn = button("Reset sample", height=36)
        inp, il = panel()
        il.addLayout(inputs_row(field("Disk blocks", self.blocks),
                                field("Operations: create <path> <blocks>, delete <path>, "
                                      "read <path>, separated by ;", self.ops)))
        row = inputs_row(action=self.run_btn)
        row.insertWidget(0, self.reset_btn)
        il.addLayout(row)
        self.content.addWidget(inp)

        self.map = BlockMap()
        self.legend = QLabel()
        self.legend.setTextFormat(Qt.RichText)
        self.legend.setWordWrap(True)
        self.note = label(METHOD_NOTE[METHODS[0]])
        self.note.setWordWrap(True)
        self.verdict = label("Press Run simulation")
        self.verdict.setWordWrap(True)
        self.transport = TransportBar(self.ctrl)
        stage, sl = panel()
        sl.addWidget(label("Disk blocks", "sectionTitle"))
        for w in (self.map, self.legend, self.verdict, divider(), self.transport):
            sl.addWidget(w)
        sl.addWidget(self.note)
        self.content.addWidget(stage)

        self.fig = {k: Figure(t) for k, t in (
            ("utilization", "Disk in use"), ("external_fragmentation", "External fragmentation"),
            ("largest_free_run", "Largest free run"), ("overhead_blocks", "Index blocks"),
            ("avg_head_jumps", "Head jumps per read"))}
        figs, fl = panel()
        fl.addWidget(FigureGrid(list(self.fig.values())))
        self.content.addWidget(figs)

        self.files = make_table(["File", "Blocks", "Extents"],
                                [Qt.AlignLeft, Qt.AlignLeft, Qt.AlignRight])
        self.tree = QLabel()
        self.tree.setFont(T.mono_font(13, medium=False))
        self.tree.setTextFormat(Qt.RichText)
        self.tree.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        tree_box = QWidget()
        QVBoxLayout(tree_box).setContentsMargins(0, 0, 0, 0)
        tree_box.layout().addWidget(self.tree)
        blocks = [self._block("Files at this step", self.files),
                  self._block("Directory tree", tree_box)]
        self.content.addWidget(ResponsiveGrid(blocks, min_item_width=300, align_top=True))
        self.content.addStretch()

        self.method.currentIndexChanged.connect(self._on_method)
        self.run_btn.clicked.connect(self.run)
        self.reset_btn.clicked.connect(self._reset)
        self.ctrl.step_changed.connect(self._show_step)
        self._names: list[str] = []

    @staticmethod
    def _block(title: str, body: QWidget) -> QWidget:
        frame, lay = panel()
        frame.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        lay.addWidget(label(title, "sectionTitle"))
        lay.addWidget(body)
        return frame

    def _error(self, msg: str) -> None:
        InfoBar.error("Invalid input", msg, duration=4000,
                      position=InfoBarPosition.TOP, parent=self.window())

    def _on_method(self, i: int) -> None:
        self.note.setText(METHOD_NOTE[METHODS[i]])
        self.result = None
        self.ctrl.reset()
        self.transport.set_total(0)
        self.map.set_layout(0, [])
        self.legend.setText("")
        self.verdict.setText("Press Run simulation")
        for f in self.fig.values():
            f.set("-")
        self.files.setRowCount(0)
        fit_table(self.files)
        self.tree.setText("")

    def _reset(self) -> None:
        self.ops.setText(SAMPLE_OPS)
        self.blocks.setValue(SAMPLE_BLOCKS)
        self.method.setCurrentIndex(0)
        self._on_method(0)

    def run(self) -> None:
        try:
            ops = parse_ops(self.ops.text())
            t0 = time.perf_counter()
            res = simulate_fs(self.method.currentText(), self.blocks.value(), ops)
            ms = (time.perf_counter() - t0) * 1000
        except ValueError as e:
            self._error(str(e))
            return
        self.result = res
        self._names = list(dict.fromkeys(n for k, n, _ in ops if k == "create"))
        get_history().record(
            "File System", res.method,
            {"blocks": res.total_blocks, "operations": [list(o) for o in ops]},
            res.metrics, ms)
        m = res.metrics
        self.fig["utilization"].set(f"{m['utilization']:.1f}", "%")
        self.fig["external_fragmentation"].set(f"{m['external_fragmentation']:.1f}", "%")
        self.fig["largest_free_run"].set(f"{m['largest_free_run']:.0f}", "blocks")
        self.fig["overhead_blocks"].set(f"{m['overhead_blocks']:.0f}", "blocks")
        self.fig["avg_head_jumps"].set(f"{m['avg_head_jumps']:.1f}")
        self.map.set_layout(res.total_blocks, self._names)
        self.legend.setText(self._legend_html())
        self.transport.set_total(len(res.steps) + 1)
        self.ctrl.load(len(res.steps) + 1)          # step 0 = empty disk
        self._show_step(0)

    def _legend_html(self) -> str:
        parts = [f'<span style="color:{colors.color_for(i)}">&#9632;</span> '
                 f'<span style="color:{T.TEXT2}">{escape(n)}</span>'
                 for i, n in enumerate(self._names)]
        parts.append(f'<span style="color:{T.TEXT3}">i = index block, outline = touched by '
                     f'this step</span>')
        return "&nbsp;&nbsp;&nbsp;".join(parts)

    def _show_step(self, i: int) -> None:
        res = self.result
        if not res:
            return
        if i == 0:
            self.map.set_step(None)
            self.verdict.setText("Empty disk. Step forward to apply the first operation")
            self._fill_files(())
            return
        s = res.steps[i - 1]
        self.map.set_step(s)
        colour = T.SUCCESS if s.ok else T.ERROR
        self.verdict.setText(f'<span style="color:{colour}">{"OK" if s.ok else "Failed"}</span>'
                             f'&nbsp;&nbsp;<span style="font-family:monospace">'
                             f'{escape(s.op)}</span>&nbsp;&nbsp;{escape(s.note)}')
        self.verdict.setTextFormat(Qt.RichText)
        self._fill_files(s.files)

    def _fill_files(self, files) -> None:
        self.files.setRowCount(len(files))
        for r, f in enumerate(files):
            span = format_blocks(list(f.blocks))
            if f.index_blocks:
                span += f" + index {format_blocks(list(f.index_blocks))}"
            for c, v in enumerate((f.name, span, f.extents)):
                self.files.setItem(r, c, table_item(v, Qt.AlignRight if c == 2 else Qt.AlignLeft))
        fit_table(self.files)
        rows = build_tree([f.name for f in files]) if files else []
        html = "<br>".join(
            f'<span style="color:{T.TEXT if is_dir else T.TEXT2}">'
            f'{"&nbsp;" * (4 * depth)}{escape(name)}</span>' for depth, name, is_dir in rows)
        self.tree.setText(html or f'<span style="color:{T.TEXT3}">No files</span>')
