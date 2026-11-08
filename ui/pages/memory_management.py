"""Memory management page: allocation, paging, segmentation and page replacement."""
from __future__ import annotations

import time

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QSizePolicy, QStackedWidget, QVBoxLayout, QWidget
from qfluentwidgets import InfoBar, InfoBarPosition

from algorithms.memory.allocation import STRATEGIES, allocate
from algorithms.memory.page_replacement import ALGORITHMS, simulate_pages
from algorithms.memory.paging import paging
from algorithms.memory.segmentation import segmentation
from services.history_service import get_history
from services.playback_controller import PlaybackController
from styles import design as T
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
from visualization.memory_visualizer import FrameView, MemoryBar

TECHNIQUES = ["Allocation", "Paging", "Segmentation", "Page replacement"]


def ints(text: str, what: str) -> list[int]:
    try:
        values = [int(x) for x in text.replace(",", " ").split()]
    except ValueError:
        raise ValueError(f"{what}: enter whole numbers separated by spaces")
    if not values:
        raise ValueError(f"{what}: this field is empty")
    return values


def field(caption: str, widget: QWidget) -> QVBoxLayout:
    box = QVBoxLayout()
    box.setSpacing(4)
    box.addWidget(label(caption, "caption"))
    box.addWidget(widget)
    return box


def inputs_row(*items, action: QWidget | None = None) -> QHBoxLayout:
    row = QHBoxLayout()
    row.setSpacing(16)
    for it in items:
        row.addLayout(it)
        row.setAlignment(it, Qt.AlignTop)
    row.addStretch()
    if action is not None:
        row.addWidget(action, 0, Qt.AlignBottom)
    return row


def block(title: str, *widgets: QWidget) -> QWidget:
    frame, lay = panel()
    frame.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)   # never grow past its content
    lay.addWidget(label(title, "sectionTitle"))
    for w in widgets:
        lay.addWidget(w)
    return frame


class MemoryPage(PageShell):
    def __init__(self, parent=None):
        super().__init__("memory", "Memory management",
                         "Allocation, paging, segmentation and page replacement", parent=parent)
        self.technique = Segmented(TECHNIQUES)
        self.header_row.addWidget(self.technique, 0, Qt.AlignBottom)
        self.stack = QStackedWidget()
        for build in (self._build_alloc, self._build_paging, self._build_seg, self._build_pages):
            self.stack.addWidget(build())
        self.content.addWidget(self.stack)
        self.content.addStretch()
        self.technique.currentIndexChanged.connect(self.stack.setCurrentIndex)

    def _error(self, msg: str) -> None:
        InfoBar.error("Invalid input", msg, duration=4000,
                      position=InfoBarPosition.TOP, parent=self.window())

    @staticmethod
    def _page() -> tuple[QWidget, QVBoxLayout]:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(16)
        return w, lay

    # ======================= Allocation =======================
    def _build_alloc(self) -> QWidget:
        w, lay = self._page()
        self.a_holes = text_input("100 500 200 300 600", width=260)
        self.a_procs = text_input("212 417 112 426", width=220)
        self.a_strategy = Segmented(STRATEGIES)
        run = button("Run allocation", "primary", 36)
        inp, il = panel()
        il.addLayout(inputs_row(field("Free holes", self.a_holes),
                                field("Process sizes, named P1, P2, ...", self.a_procs),
                                field("Strategy", self.a_strategy), action=run))
        lay.addWidget(inp)

        self.a_bar = MemoryBar()
        self.a_ctrl = PlaybackController(self)
        self.a_transport = TransportBar(self.a_ctrl)
        self.a_note = label("Press Run allocation")
        self.a_note.setWordWrap(True)
        stage, sl = panel()
        sl.addWidget(label("Memory map", "sectionTitle"))
        for x in (self.a_bar, self.a_note, divider(), self.a_transport):
            sl.addWidget(x)
        lay.addWidget(stage)

        self.a_fig = {k: Figure(t) for k, t in (("util", "Utilization"), ("free", "Free memory"),
                                                ("hole", "Largest hole"), ("failed", "Not placed"))}
        figs, fl = panel()
        fl.addWidget(FigureGrid(list(self.a_fig.values())))
        lay.addWidget(figs)
        self.a_res, self.a_initial = None, []
        run.clicked.connect(self.run_alloc)
        self.a_ctrl.step_changed.connect(self._alloc_step)
        lay.addStretch()
        return w

    def run_alloc(self) -> None:
        try:
            holes = ints(self.a_holes.text(), "Free holes")
            sizes = ints(self.a_procs.text(), "Process sizes")
            procs = [(f"P{i + 1}", s) for i, s in enumerate(sizes)]
            t0 = time.perf_counter()
            res = allocate(holes, procs, self.a_strategy.currentText())
            ms = (time.perf_counter() - t0) * 1000
        except ValueError as e:
            self._error(str(e))
            return
        pos, self.a_initial = 0, []
        for h in holes:
            self.a_initial.append((pos, h, None))
            pos += h
        self.a_res = res
        failed = [p for p, a in res.allocation.items() if a is None]
        self.a_fig["util"].set(f"{res.utilization:.1f}", "%")
        self.a_fig["free"].set(str(res.free_total))
        self.a_fig["hole"].set(str(res.largest_hole))
        self.a_fig["failed"].set(", ".join(failed) or "none")
        get_history().record(
            "Memory Management", res.strategy, {"holes": holes, "processes": procs},
            {"utilization": res.utilization, "unplaced": float(len(failed))}, ms)
        self.a_transport.set_total(len(res.steps) + 1)
        self.a_ctrl.load(len(res.steps) + 1)        # step 0 = initial memory

    def _alloc_step(self, i: int) -> None:
        if not self.a_res:
            return
        if i == 0:
            self.a_bar.set_blocks(self.a_initial)
            self.a_note.setText("Initial memory: free holes. Adjacent holes stay separate")
            return
        s = self.a_res.steps[i - 1]
        self.a_bar.set_blocks([(b.start, b.size, b.pid) for b in s.layout],
                              s.pid if s.start is not None else None)
        self.a_note.setText(s.note)

    # ============================ Paging ============================
    def _build_paging(self) -> QWidget:
        w, lay = self._page()
        self.g_size = SpinField(1, 100000, 13)
        self.g_page = SpinField(1, 10000, 4)
        self.g_frames = SpinField(1, 64, 8)
        self.g_occ = text_input("1 2", width=140)
        run = button("Build page table", "primary", 36)
        inp, il = panel()
        il.addLayout(inputs_row(field("Process size", self.g_size), field("Page size", self.g_page),
                                field("Total frames", self.g_frames),
                                field("Frames already used", self.g_occ), action=run))
        lay.addWidget(inp)

        self.g_pt, self.g_ft = make_table(["Page", "Frame"]), make_table(["Frame", "Contents"])
        tables = [block("Page table", self.g_pt), block("Frame table", self.g_ft)]
        lay.addWidget(ResponsiveGrid(tables, min_item_width=300, align_top=True))
        self.g_fig = {k: Figure(t) for k, t in (
            ("pages", "Pages"), ("frag", "Internal fragmentation"), ("util", "Frames in use"))}
        figs, fl = panel()
        fl.addWidget(FigureGrid(list(self.g_fig.values())))
        lay.addWidget(figs)

        self.g_addr = text_input("10", width=100)
        tr = button("Translate")
        self.g_out = label("")
        trp, tl = panel()
        tl.addWidget(label("Address translation", "sectionTitle"))
        tl.addLayout(inputs_row(field("Logical address", self.g_addr), action=tr))
        tl.addWidget(self.g_out)
        lay.addWidget(trp)
        self.g_res = None
        run.clicked.connect(self.run_paging)
        tr.clicked.connect(self.translate_paging)
        lay.addStretch()
        return w

    def run_paging(self) -> None:
        try:
            occ = (frozenset(ints(self.g_occ.text(), "Used frames"))
                   if self.g_occ.text().strip() else frozenset())
            t0 = time.perf_counter()
            r = paging(self.g_size.value(), self.g_page.value(), self.g_frames.value(), occ)
            ms = (time.perf_counter() - t0) * 1000
        except ValueError as e:
            self._error(str(e))
            return
        self.g_res = r
        self._fill(self.g_pt, [[p, f] for p, f in r.page_table.items()])
        self._fill(self.g_ft, [[i, c or "free"] for i, c in enumerate(r.frame_table)])
        self.g_fig["pages"].set(str(r.num_pages))
        self.g_fig["frag"].set(str(r.internal_fragmentation))
        self.g_fig["util"].set(f"{r.utilization:.1f}", "%")
        self.g_out.setText("")
        get_history().record("Memory Management", "Paging",
                             {"process_size": r.process_size, "page_size": r.page_size,
                              "frames": self.g_frames.value(), "occupied": sorted(occ)},
                             {"internal_fragmentation": float(r.internal_fragmentation),
                              "utilization": r.utilization}, ms)

    @staticmethod
    def _fill(table, rows: list[list]) -> None:
        table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, v in enumerate(row):
                table.setItem(r, c, table_item(v, Qt.AlignLeft))
        fit_table(table, 10)

    def translate_paging(self) -> None:
        if not self.g_res:
            self._error("Build the page table first")
            return
        try:
            logical = int(self.g_addr.text())
            phys = self.g_res.translate(logical)
        except ValueError as e:
            self.g_out.setStyleSheet(f"color: {T.ERROR};")
            self.g_out.setText(str(e) if "address" in str(e) else "Enter a whole-number address")
            return
        page, off = divmod(logical, self.g_res.page_size)
        self.g_out.setStyleSheet(f"color: {T.SUCCESS};")
        self.g_out.setText(f"Page {page}, offset {off}  →  frame {self.g_res.page_table[page]}  "
                           f"→  physical address {phys}")

    # ========================== Segmentation ==========================
    def _build_seg(self) -> QWidget:
        w, lay = self._page()
        self.s_mem = SpinField(1, 1000000, 1000)
        self.s_segs = text_input("code:400 data:300 stack:200", width=280)
        self.s_strategy = Segmented(STRATEGIES)
        run = button("Place segments", "primary", 36)
        inp, il = panel()
        il.addLayout(inputs_row(field("Memory size", self.s_mem),
                                field("Segments as name:size", self.s_segs),
                                field("Strategy", self.s_strategy), action=run))
        lay.addWidget(inp)

        self.s_bar = MemoryBar()
        self.s_table = make_table(["Segment", "Base", "Limit"],
                                  [Qt.AlignLeft, Qt.AlignRight, Qt.AlignRight])
        lay.addWidget(block("Memory map", self.s_bar, self.s_table))
        self.s_fig = {k: Figure(t) for k, t in (("util", "Utilization"), ("failed", "Not placed"))}
        figs, fl = panel()
        fl.addWidget(FigureGrid(list(self.s_fig.values())))
        lay.addWidget(figs)

        self.s_name, self.s_off = text_input("data", width=100), text_input("120", width=80)
        tr = button("Translate")
        self.s_out = label("")
        trp, tl = panel()
        tl.addWidget(label("Address translation", "sectionTitle"))
        tl.addLayout(inputs_row(field("Segment", self.s_name), field("Offset", self.s_off),
                                action=tr))
        tl.addWidget(self.s_out)
        lay.addWidget(trp)
        self.s_res = None
        run.clicked.connect(self.run_seg)
        tr.clicked.connect(self.translate_seg)
        lay.addStretch()
        return w

    def run_seg(self) -> None:
        try:
            segs = []
            for tok in self.s_segs.text().split():
                name, size = tok.split(":")
                segs.append((name, int(size)))
            if not segs:
                raise ValueError("Segments: this field is empty")
            t0 = time.perf_counter()
            r = segmentation(self.s_mem.value(), segs, self.s_strategy.currentText())
            ms = (time.perf_counter() - t0) * 1000
        except ValueError as e:
            known = ("Segment", "positive", "unique")
            self._error(str(e) if any(k in str(e) for k in known)
                        else "Segments: use name:size pairs such as code:400 data:300")
            return
        self.s_res = r
        blocks, pos = [], 0
        for name, (base, limit) in sorted(r.segment_table.items(), key=lambda kv: kv[1][0]):
            if base > pos:
                blocks.append((pos, base - pos, None))
            blocks.append((base, limit, name))
            pos = base + limit
        if pos < self.s_mem.value():
            blocks.append((pos, self.s_mem.value() - pos, None))
        self.s_bar.set_blocks(blocks)
        rows = [[n, b, lim] for n, (b, lim) in r.segment_table.items()]
        self.s_table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for c, v in enumerate(row):
                self.s_table.setItem(i, c, table_item(v, Qt.AlignLeft if c == 0 else Qt.AlignRight))
        fit_table(self.s_table, 10)
        self.s_fig["util"].set(f"{r.utilization:.1f}", "%")
        self.s_fig["failed"].set(", ".join(r.unplaced) or "none")
        self.s_out.setText("")
        get_history().record("Memory Management", "Segmentation",
                             {"memory": self.s_mem.value(), "segments": segs},
                             {"utilization": r.utilization, "unplaced": float(len(r.unplaced))}, ms)

    def translate_seg(self) -> None:
        if not self.s_res:
            self._error("Place the segments first")
            return
        try:
            phys = self.s_res.translate(self.s_name.text().strip(), int(self.s_off.text()))
        except ValueError as e:
            self.s_out.setStyleSheet(f"color: {T.ERROR};")
            known = "ault" in str(e) or "not in memory" in str(e)
            self.s_out.setText(str(e) if known else "Enter a whole-number offset")
            return
        self.s_out.setStyleSheet(f"color: {T.SUCCESS};")
        self.s_out.setText(f"Physical address {phys}")

    # ======================== Page replacement ========================
    def _build_pages(self) -> QWidget:
        w, lay = self._page()
        self.p_refs = text_input("7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1", width=420)
        self.p_frames = SpinField(1, 10, 3)
        self.p_algo = Segmented(ALGORITHMS)
        run = button("Run page replacement", "primary", 36)
        inp, il = panel()
        il.addLayout(inputs_row(field("Reference string", self.p_refs),
                                field("Frames", self.p_frames),
                                field("Algorithm", self.p_algo), action=run))
        lay.addWidget(inp)

        self.p_view, self.p_ctrl = FrameView(), PlaybackController(self)
        self.p_transport = TransportBar(self.p_ctrl)
        self.p_note = label("Press Run page replacement")
        stage, sl = panel()
        sl.addWidget(label("Frames over time", "sectionTitle"))
        for x in (self.p_view, self.p_note, divider(), self.p_transport):
            sl.addWidget(x)
        lay.addWidget(stage)

        self.p_fig = {k: Figure(t) for k, t in (
            ("faults", "Page faults"), ("hits", "Page hits"), ("hit", "Hit ratio"),
            ("fault", "Fault ratio"), ("used", "Frames in use at end"))}
        figs, fl = panel()
        fl.addWidget(FigureGrid(list(self.p_fig.values())))
        lay.addWidget(figs)
        self.p_res = None
        run.clicked.connect(self.run_pages)
        self.p_ctrl.step_changed.connect(self._page_step)
        lay.addStretch()
        return w

    def run_pages(self) -> None:
        try:
            refs = ints(self.p_refs.text(), "Reference string")
            t0 = time.perf_counter()
            res = simulate_pages(refs, self.p_frames.value(), self.p_algo.currentText())
            ms = (time.perf_counter() - t0) * 1000
        except ValueError as e:
            self._error(str(e))
            return
        self.p_res = res
        self.p_view.set_data(refs, res.steps)
        used = sum(1 for f in res.steps[-1].frames if f is not None)
        self.p_fig["faults"].set(str(res.faults))
        self.p_fig["hits"].set(str(res.hits))
        self.p_fig["hit"].set(f"{res.hit_ratio * 100:.1f}", "%")
        self.p_fig["fault"].set(f"{res.fault_ratio * 100:.1f}", "%")
        self.p_fig["used"].set(f"{used} of {self.p_frames.value()}")
        get_history().record(
            "Memory Management", res.algorithm, {"refs": refs, "frames": self.p_frames.value()},
            {"faults": float(res.faults), "hits": float(res.hits), "hit_ratio": res.hit_ratio}, ms)
        self.p_transport.set_total(len(res.steps))
        self.p_ctrl.load(len(res.steps))

    def _page_step(self, i: int) -> None:
        if not self.p_res:
            return
        s = self.p_res.steps[i]
        text = f"Reference {i + 1}: page {s.page}, " + ("hit" if s.hit else "page fault")
        if s.replaced is not None:
            text += f", replaced page {s.replaced}"
        self.p_note.setText(text + f".  Faults so far {s.faults}, hits so far {s.hits}")
        self.p_view.set_step(i)
