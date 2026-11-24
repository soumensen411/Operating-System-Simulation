"""Algorithm comparison page: run every algorithm of a module on one input and rank them."""
from __future__ import annotations

import time

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QSizePolicy,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import InfoBar, InfoBarPosition

from core.models import Process
from services.comparison_service import (
    Comparison,
    compare_cpu,
    compare_disk,
    compare_pages,
)
from services.export_service import export_comparison
from services.history_service import get_history
from styles import design as T
from ui.components.form import field, inputs_row, ints
from ui.components.page_shell import PageShell
from ui.components.segmented import Segmented
from ui.components.spin_field import SpinField
from ui.components.widgets import (
    button,
    fit_table,
    label,
    make_table,
    panel,
    table_item,
    text_input,
)

TABS = ("CPU scheduling", "Page replacement", "Disk head movement")
SAMPLE_PROCS = "P1 0 7 2; P2 2 4 1; P3 4 1 3; P4 5 4 2; P5 6 3 1"
SAMPLE_REFS = "7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1"
SAMPLE_DISK = "98 183 37 122 14 124 65 67"
ROW_H = 34


class RankBars(QWidget):
    """One horizontal bar per algorithm, best first. The best value is amber."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._rows: list[tuple[str, float, str, bool]] = []
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setFixedHeight(ROW_H)

    def set_rows(self, rows: list[tuple[str, float, str, bool]]) -> None:
        self._rows = rows
        self.setFixedHeight(max(1, len(rows)) * ROW_H)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not self._rows:
            return
        top = max(v for _, v, _, _ in self._rows) or 1.0
        name_w, val_w = 120, 96
        track_w = max(40, self.width() - name_w - val_w - 24)
        for i, (name, value, text, best) in enumerate(self._rows):
            y = i * ROW_H
            p.setFont(T.ui_font(13, medium=best))
            p.setPen(QColor(T.TEXT if best else T.TEXT2))
            p.drawText(QRectF(0, y, name_w, ROW_H), Qt.AlignVCenter | Qt.AlignLeft, name)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(T.INSET))
            p.drawRoundedRect(QRectF(name_w, y + 10, track_w, 14), 7, 7)
            bar = QColor(T.AMBER) if best else QColor(T.TEXT2)
            if not best:
                bar.setAlpha(110)
            p.setBrush(bar)
            p.drawRoundedRect(QRectF(name_w, y + 10, max(10.0, track_w * value / top), 14), 7, 7)
            p.setFont(T.mono_font(13))
            p.setPen(QColor(T.AMBER if best else T.TEXT))
            p.drawText(QRectF(name_w + track_w + 12, y, val_w, ROW_H),
                       Qt.AlignVCenter | Qt.AlignRight, text)


class ComparisonView(QWidget):
    """Metric picker, ranked bars, full table and CSV export for one Comparison."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.comparison: Comparison | None = None
        self._labels: list[str] = []
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(16)
        self.metric = Segmented([], max_per_row=6)
        self.bars = RankBars()
        self.hint = label("", "caption")
        self.export_btn = button("Export CSV", height=32)
        top, tl = panel()
        head = QHBoxLayout()
        head.addWidget(label("Ranking", "sectionTitle"))
        head.addStretch()
        head.addWidget(self.export_btn)
        tl.addLayout(head)
        for w in (self.metric, self.bars, self.hint):
            tl.addWidget(w)
        lay.addWidget(top)

        self.table = make_table(["Algorithm"])
        tbl, bl = panel()
        bl.addWidget(label("All metrics", "sectionTitle"))
        bl.addWidget(self.table)
        bl.addWidget(label("Amber marks the best value in each column. Ties share it",
                           "caption"))
        lay.addWidget(tbl)
        self.metric.currentIndexChanged.connect(self._draw_bars)
        self.export_btn.clicked.connect(self._export)

    def set_comparison(self, c: Comparison) -> None:
        keep = self.metric.currentIndex()
        labels = [col.label for col in c.columns]
        if labels != self._labels:
            self.metric.blockSignals(True)
            self.metric.clear()
            self.metric.addItems(labels)
            self.metric.blockSignals(False)
            self._labels, keep = labels, 0
        self.comparison = c
        self.metric.setCurrentIndex(max(0, keep))
        self._fill_table(c)
        self._draw_bars()

    @staticmethod
    def _winners(c: Comparison, key: str) -> set[str]:
        """Best algorithms for a column; none when every algorithm ties."""
        best = c.best(key)
        return set() if len(best) == len(c.rows) else best

    def _fill_table(self, c: Comparison) -> None:
        cols = c.columns
        t = self.table
        t.setColumnCount(len(cols) + 1)
        for k, name in enumerate(["Algorithm"] + [x.label for x in cols]):
            item = QTableWidgetItem(name)
            item.setTextAlignment((Qt.AlignLeft if k == 0 else Qt.AlignRight) | Qt.AlignVCenter)
            t.setHorizontalHeaderItem(k, item)
        t.setRowCount(len(c.rows))
        best = {col.key: self._winners(c, col.key) for col in cols}
        for r, (name, vals) in enumerate(c.rows):
            t.setItem(r, 0, table_item(name, Qt.AlignLeft, mono=False))
            for k, col in enumerate(cols, start=1):
                it = table_item(f"{vals[col.key]:.{col.decimals}f}")
                if name in best[col.key]:
                    it.setForeground(QColor(T.AMBER))
                t.setItem(r, k, it)
        fit_table(t)

    def _draw_bars(self, *_args) -> None:
        c = self.comparison
        if not c:
            return
        col = c.columns[max(0, self.metric.currentIndex())]
        ordered = sorted(c.rows, key=lambda r: r[1][col.key], reverse=not col.lower_is_better)
        best = self._winners(c, col.key)
        self.bars.set_rows([(n, v[col.key], f"{v[col.key]:.{col.decimals}f}", n in best)
                            for n, v in ordered])
        self.hint.setText("Lower is better" if col.lower_is_better else "Higher is better")

    def _export(self) -> None:
        if not self.comparison:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Export comparison", f"{self.comparison.title.lower().replace(' ', '_')}.csv",
            "CSV files (*.csv)")
        if not path:
            return
        try:
            export_comparison(path, self.comparison)
        except OSError as e:
            InfoBar.error("Export failed", str(e), duration=4000,
                          position=InfoBarPosition.TOP, parent=self.window())
            return
        InfoBar.success("Exported", path, duration=3000,
                        position=InfoBarPosition.TOP, parent=self.window())


def parse_processes(text: str) -> list[Process]:
    procs = []
    for raw in text.replace(",", " ").split(";"):
        parts = raw.split()
        if not parts:
            continue
        if len(parts) != 4:
            raise ValueError(f"'{raw.strip()}': use <name> <arrival> <burst> <priority>")
        try:
            arrival, burst, prio = (int(x) for x in parts[1:])
        except ValueError:
            raise ValueError(f"'{raw.strip()}': arrival, burst and priority must be whole "
                             "numbers") from None
        if burst < 1 or arrival < 0:
            raise ValueError(f"'{raw.strip()}': burst must be at least 1, arrival at least 0")
        procs.append(Process(parts[0], arrival, burst, prio))
    if not procs:
        raise ValueError("Enter at least one process")
    return procs


class AlgorithmComparisonPage(PageShell):
    def __init__(self, parent=None):
        super().__init__("algorithmComparison", "Algorithm comparison",
                         "Run every algorithm of a module on the same input and rank them",
                         parent=parent)
        self.tabs = Segmented(TABS)
        self.header_row.addWidget(self.tabs, 0, Qt.AlignBottom)
        self.panes = [self._cpu_pane(), self._page_pane(), self._disk_pane()]
        for pane in self.panes:
            self.content.addWidget(pane)
        self.content.addStretch()
        self.tabs.currentIndexChanged.connect(self._switch)
        self._switch(0)
        self.run_cpu(record=False)
        self.run_pages(record=False)
        self.run_disk(record=False)

    def _switch(self, i: int) -> None:
        for k, pane in enumerate(self.panes):
            pane.setVisible(k == i)

    def _error(self, msg: str) -> None:
        InfoBar.error("Invalid input", msg, duration=4000,
                      position=InfoBarPosition.TOP, parent=self.window())

    @staticmethod
    def _pane(inputs: QWidget, view: ComparisonView) -> QWidget:
        box = QWidget()
        lay = QVBoxLayout(box)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(16)
        lay.addWidget(inputs)
        lay.addWidget(view)
        return box

    def _record(self, algorithm: str, inputs: dict, c: Comparison, ms: float) -> None:
        get_history().record("Algorithm Comparison", algorithm, inputs,
                             {"algorithms": float(len(c.rows))}, ms)

    # CPU
    def _cpu_pane(self) -> QWidget:
        self.cpu_procs = text_input(SAMPLE_PROCS, width=520)
        self.cpu_q = SpinField(1, 50, 2)
        self.cpu_btn = button("Compare", "primary", 36)
        self.cpu_view = ComparisonView()
        inp, il = panel()
        il.addLayout(inputs_row(
            field("Processes: <name> <arrival> <burst> <priority>, separated by ;",
                  self.cpu_procs),
            field("Round Robin quantum", self.cpu_q), action=self.cpu_btn))
        self.cpu_btn.clicked.connect(self.run_cpu)
        return self._pane(inp, self.cpu_view)

    def run_cpu(self, record: bool = True) -> None:
        try:
            procs = parse_processes(self.cpu_procs.text())
            t0 = time.perf_counter()
            c = compare_cpu(procs, self.cpu_q.value())
            ms = (time.perf_counter() - t0) * 1000
        except ValueError as e:
            self._error(str(e))
            return
        self.cpu_view.set_comparison(c)
        if record is not False:
            self._record("CPU comparison", {"processes": self.cpu_procs.text(),
                                            "quantum": self.cpu_q.value()}, c, ms)

    # Pages
    def _page_pane(self) -> QWidget:
        self.pg_refs = text_input(SAMPLE_REFS, width=520)
        self.pg_frames = SpinField(1, 16, 3)
        self.pg_btn = button("Compare", "primary", 36)
        self.pg_view = ComparisonView()
        inp, il = panel()
        il.addLayout(inputs_row(field("Page reference string", self.pg_refs),
                                field("Frames", self.pg_frames), action=self.pg_btn))
        self.pg_btn.clicked.connect(self.run_pages)
        return self._pane(inp, self.pg_view)

    def run_pages(self, record: bool = True) -> None:
        try:
            refs = ints(self.pg_refs.text(), "Reference string")
            if min(refs) < 0:
                raise ValueError("Reference string: pages cannot be negative")
            t0 = time.perf_counter()
            c = compare_pages(refs, self.pg_frames.value())
            ms = (time.perf_counter() - t0) * 1000
        except ValueError as e:
            self._error(str(e))
            return
        self.pg_view.set_comparison(c)
        if record is not False:
            self._record("Page comparison", {"refs": refs, "frames": self.pg_frames.value()},
                         c, ms)

    # Disk
    def _disk_pane(self) -> QWidget:
        self.dk_reqs = text_input(SAMPLE_DISK, width=420)
        self.dk_head = SpinField(0, 9999, 53)
        self.dk_size = SpinField(10, 10000, 200)
        self.dk_dir = Segmented(["right", "left"])
        self.dk_btn = button("Compare", "primary", 36)
        self.dk_view = ComparisonView()
        inp, il = panel()
        il.addLayout(inputs_row(field("Track requests", self.dk_reqs),
                                field("Head start", self.dk_head),
                                field("Disk tracks", self.dk_size),
                                field("Direction", self.dk_dir), action=self.dk_btn))
        self.dk_btn.clicked.connect(self.run_disk)
        return self._pane(inp, self.dk_view)

    def run_disk(self, record: bool = True) -> None:
        try:
            reqs = ints(self.dk_reqs.text(), "Track requests")
            size, head = self.dk_size.value(), self.dk_head.value()
            if min(reqs) < 0 or max(reqs) >= size or head >= size:
                raise ValueError(f"Tracks must be between 0 and {size - 1}")
            t0 = time.perf_counter()
            c = compare_disk(reqs, head, size, self.dk_dir.currentText() or "right")
            ms = (time.perf_counter() - t0) * 1000
        except ValueError as e:
            self._error(str(e))
            return
        self.dk_view.set_comparison(c)
        if record is not False:
            self._record("Disk comparison", {"requests": reqs, "head": head, "size": size},
                         c, ms)
