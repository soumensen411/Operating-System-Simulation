import time
from PySide6.QtWidgets import QHBoxLayout, QStackedWidget, QTableWidgetItem, QVBoxLayout, QWidget
from qfluentwidgets import (BodyLabel, ComboBox, InfoBar, InfoBarPosition, LineEdit,
                            PrimaryPushButton, SubtitleLabel, TableWidget)
from ui.components.spin_box import SpinBox
from algorithms.memory.allocation import STRATEGIES, allocate
from algorithms.memory.page_replacement import ALGORITHMS, simulate_pages
from algorithms.memory.paging import paging
from algorithms.memory.segmentation import segmentation
from services.history_service import get_history
from services.playback_controller import PlaybackController
from styles import colors
from ui.components.scroll_page import make_scrollable
from ui.components.simulation_controls import SimulationControls
from visualization.memory_visualizer import FrameView, MemoryBar

TECHNIQUES = ["Memory allocation", "Paging", "Segmentation", "Page replacement"]


def ints(text: str, what: str) -> list[int]:
    try:
        values = [int(x) for x in text.replace(",", " ").split()]
    except ValueError:
        raise ValueError(f"{what}: enter whole numbers separated by spaces.")
    if not values:
        raise ValueError(f"{what}: this field is empty.")
    return values


def fill_table(table: TableWidget, headers: list[str], rows: list[list]) -> None:
    table.setColumnCount(len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setRowCount(len(rows))
    table.verticalHeader().hide()
    for r, row in enumerate(rows):
        for c, v in enumerate(row):
            table.setItem(r, c, QTableWidgetItem(str(v)))


def row_of(*widgets) -> QHBoxLayout:
    lay = QHBoxLayout()
    for w in widgets:
        lay.addWidget(BodyLabel(w) if isinstance(w, str) else w)
    lay.addStretch()
    return lay


class MemoryPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("memory")
        root = make_scrollable(self, "memory")
        root.addWidget(SubtitleLabel("Memory Management"))
        self.technique = ComboBox()
        self.technique.addItems(TECHNIQUES)
        root.addLayout(row_of("Technique", self.technique))
        self.stack = QStackedWidget()
        for build in (self._build_alloc, self._build_paging, self._build_seg, self._build_pages):
            self.stack.addWidget(build())
        root.addWidget(self.stack)
        root.addStretch()
        self.technique.currentIndexChanged.connect(self.stack.setCurrentIndex)

    def _error(self, msg: str) -> None:
        InfoBar.error("Invalid input", msg, duration=4000,
                      position=InfoBarPosition.TOP, parent=self.window())

    @staticmethod
    def _panel() -> tuple[QWidget, QVBoxLayout]:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        return w, lay

    @staticmethod
    def _text(initial: str, width: int = 300) -> LineEdit:
        e = LineEdit()
        e.setText(initial)
        e.setMinimumWidth(width)
        return e

    @staticmethod
    def _spin(lo: int, hi: int, value: int) -> SpinBox:
        s = SpinBox()
        s.setRange(lo, hi)
        s.setValue(value)
        return s

    # ======================= Memory allocation =======================
    def _build_alloc(self) -> QWidget:
        w, lay = self._panel()
        self.a_holes, self.a_procs = self._text("100 500 200 300 600"), self._text("212 417 112 426")
        self.a_strategy = ComboBox()
        self.a_strategy.addItems(STRATEGIES)
        run = PrimaryPushButton("Run allocation")
        lay.addLayout(row_of("Free holes", self.a_holes, "Process sizes (P1, P2, ...)", self.a_procs))
        lay.addLayout(row_of("Strategy", self.a_strategy, run))
        self.a_bar = MemoryBar()
        self.a_ctrl = PlaybackController(self)
        self.a_note, self.a_stats = BodyLabel("Press 'Run allocation'."), BodyLabel("")
        self.a_note.setWordWrap(True)
        for x in (self.a_bar, self.a_note, SimulationControls(self.a_ctrl), self.a_stats):
            lay.addWidget(x)
        self.a_res, self.a_initial = None, []
        run.clicked.connect(self.run_alloc)
        self.a_ctrl.step_changed.connect(self._alloc_step)
        return w

    def run_alloc(self) -> None:
        try:
            holes = ints(self.a_holes.text(), "Free holes")
            procs = [(f"P{i + 1}", s) for i, s in enumerate(ints(self.a_procs.text(), "Process sizes"))]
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
        self.a_stats.setText(f"Utilization {res.utilization:.1f}%   Free memory {res.free_total}   "
                             f"Largest hole {res.largest_hole}   Not placed: {', '.join(failed) or 'none'}")
        get_history().record("Memory Management", res.strategy, {"holes": holes, "processes": procs},
                             {"utilization": res.utilization, "unplaced": float(len(failed))}, ms)
        self.a_ctrl.load(len(res.steps) + 1)        # step 0 = initial memory

    def _alloc_step(self, i: int) -> None:
        if not self.a_res:
            return
        if i == 0:
            self.a_bar.set_blocks(self.a_initial)
            self.a_note.setText("Initial memory: free holes (adjacent holes stay separate partitions).")
            return
        s = self.a_res.steps[i - 1]
        self.a_bar.set_blocks([(b.start, b.size, b.pid) for b in s.layout], s.pid if s.start is not None else None)
        self.a_note.setText(s.note)

    # ============================ Paging ============================
    def _build_paging(self) -> QWidget:
        w, lay = self._panel()
        self.g_size, self.g_page, self.g_frames = self._spin(1, 100000, 13), self._spin(1, 10000, 4), self._spin(1, 64, 8)
        self.g_occ = self._text("1 2", 160)
        run = PrimaryPushButton("Build page table")
        lay.addLayout(row_of("Process size", self.g_size, "Page size", self.g_page, "Total frames", self.g_frames))
        lay.addLayout(row_of("Frames already used (optional)", self.g_occ, run))
        tables = QHBoxLayout()
        self.g_pt, self.g_ft = TableWidget(), TableWidget()
        for title, t in (("Page table", self.g_pt), ("Frame table", self.g_ft)):
            box = QVBoxLayout()
            box.addWidget(BodyLabel(title))
            t.setMinimumHeight(220)
            box.addWidget(t)
            tables.addLayout(box)
        lay.addLayout(tables)
        self.g_stats = BodyLabel("")
        self.g_addr = self._text("10", 100)
        tr = PrimaryPushButton("Translate")
        self.g_out = BodyLabel("")
        for x in (self.g_stats,):
            lay.addWidget(x)
        lay.addLayout(row_of("Logical address", self.g_addr, tr, self.g_out))
        self.g_res = None
        run.clicked.connect(self.run_paging)
        tr.clicked.connect(self.translate_paging)
        return w

    def run_paging(self) -> None:
        try:
            occ = frozenset(ints(self.g_occ.text(), "Used frames")) if self.g_occ.text().strip() else frozenset()
            t0 = time.perf_counter()
            r = paging(self.g_size.value(), self.g_page.value(), self.g_frames.value(), occ)
            ms = (time.perf_counter() - t0) * 1000
        except ValueError as e:
            self._error(str(e))
            return
        self.g_res = r
        fill_table(self.g_pt, ["Page", "Frame"], [[p, f] for p, f in r.page_table.items()])
        fill_table(self.g_ft, ["Frame", "Contents"], [[i, c or "free"] for i, c in enumerate(r.frame_table)])
        self.g_stats.setText(f"{r.num_pages} pages   Internal fragmentation {r.internal_fragmentation}   "
                             f"Frames in use {r.utilization:.1f}%")
        self.g_out.setText("")
        get_history().record("Memory Management", "Paging",
                             {"process_size": r.process_size, "page_size": r.page_size,
                              "frames": self.g_frames.value(), "occupied": sorted(occ)},
                             {"internal_fragmentation": float(r.internal_fragmentation),
                              "utilization": r.utilization}, ms)

    def translate_paging(self) -> None:
        if not self.g_res:
            self._error("Build the page table first.")
            return
        try:
            logical = int(self.g_addr.text())
            phys = self.g_res.translate(logical)
        except ValueError as e:
            self._error(str(e) if "address" in str(e) else "Enter a whole-number logical address.")
            return
        page, off = divmod(logical, self.g_res.page_size)
        self.g_out.setText(f"page {page}, offset {off}  →  frame {self.g_res.page_table[page]}  →  physical address {phys}")

    # ========================== Segmentation ==========================
    def _build_seg(self) -> QWidget:
        w, lay = self._panel()
        self.s_mem = self._spin(1, 1000000, 1000)
        self.s_segs = self._text("code:400 data:300 stack:200", 320)
        self.s_strategy = ComboBox()
        self.s_strategy.addItems(STRATEGIES)
        run = PrimaryPushButton("Place segments")
        lay.addLayout(row_of("Memory size", self.s_mem, "Segments (name:size)", self.s_segs))
        lay.addLayout(row_of("Strategy", self.s_strategy, run))
        self.s_bar, self.s_table, self.s_stats = MemoryBar(), TableWidget(), BodyLabel("")
        self.s_table.setMinimumHeight(170)
        for x in (self.s_bar, self.s_table, self.s_stats):
            lay.addWidget(x)
        self.s_name, self.s_off = self._text("data", 100), self._text("120", 80)
        tr = PrimaryPushButton("Translate")
        self.s_out = BodyLabel("")
        lay.addLayout(row_of("Segment", self.s_name, "Offset", self.s_off, tr, self.s_out))
        self.s_res = None
        run.clicked.connect(self.run_seg)
        tr.clicked.connect(self.translate_seg)
        return w

    def run_seg(self) -> None:
        try:
            segs = []
            for tok in self.s_segs.text().split():
                name, size = tok.split(":")
                segs.append((name, int(size)))
            if not segs:
                raise ValueError("Segments: this field is empty.")
            t0 = time.perf_counter()
            r = segmentation(self.s_mem.value(), segs, self.s_strategy.currentText())
            ms = (time.perf_counter() - t0) * 1000
        except ValueError as e:
            self._error(str(e) if "Segment" in str(e) or "positive" in str(e) or "unique" in str(e)
                        else "Segments: use name:size pairs such as code:400 data:300.")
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
        fill_table(self.s_table, ["Segment", "Base", "Limit"],
                   [[n, b, l] for n, (b, l) in r.segment_table.items()])
        self.s_stats.setText(f"Utilization {r.utilization:.1f}%   Not placed: {', '.join(r.unplaced) or 'none'}")
        self.s_out.setText("")
        get_history().record("Memory Management", "Segmentation", {"memory": self.s_mem.value(), "segments": segs},
                             {"utilization": r.utilization, "unplaced": float(len(r.unplaced))}, ms)

    def translate_seg(self) -> None:
        if not self.s_res:
            self._error("Place the segments first.")
            return
        try:
            phys = self.s_res.translate(self.s_name.text().strip(), int(self.s_off.text()))
        except ValueError as e:
            self.s_out.setStyleSheet(f"color:{colors.ERROR};")
            self.s_out.setText(str(e) if "ault" in str(e) or "not in memory" in str(e) else "Enter a whole-number offset.")
            return
        self.s_out.setStyleSheet(f"color:{colors.SUCCESS};")
        self.s_out.setText(f"physical address {phys}")

    # ======================== Page replacement ========================
    def _build_pages(self) -> QWidget:
        w, lay = self._panel()
        self.p_refs = self._text("7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1", 420)
        self.p_frames = self._spin(1, 10, 3)
        self.p_algo = ComboBox()
        self.p_algo.addItems(ALGORITHMS)
        run = PrimaryPushButton("Run page replacement")
        lay.addLayout(row_of("Reference string", self.p_refs))
        lay.addLayout(row_of("Frames", self.p_frames, "Algorithm", self.p_algo, run))
        self.p_view, self.p_ctrl = FrameView(), PlaybackController(self)
        self.p_note, self.p_stats = BodyLabel("Press 'Run page replacement'."), BodyLabel("")
        for x in (self.p_view, self.p_note, SimulationControls(self.p_ctrl), self.p_stats):
            lay.addWidget(x)
        self.p_res = None
        run.clicked.connect(self.run_pages)
        self.p_ctrl.step_changed.connect(self._page_step)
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
        self.p_stats.setText(f"Total page faults {res.faults}   Page hits {res.hits}   "
                             f"Hit ratio {res.hit_ratio:.1%}   Fault ratio {res.fault_ratio:.1%}   "
                             f"Frames in use at end {used}/{self.p_frames.value()}")
        get_history().record("Memory Management", res.algorithm,
                             {"refs": refs, "frames": self.p_frames.value()},
                             {"faults": float(res.faults), "hits": float(res.hits), "hit_ratio": res.hit_ratio}, ms)
        self.p_ctrl.load(len(res.steps))

    def _page_step(self, i: int) -> None:
        if not self.p_res:
            return
        s = self.p_res.steps[i]
        text = f"Reference {i + 1}: page {s.page} → " + ("HIT" if s.hit else "PAGE FAULT")
        if s.replaced is not None:
            text += f" (replaced page {s.replaced})"
        self.p_note.setText(text + f"     Faults so far {s.faults}   Hits so far {s.hits}")
        self.p_view.set_step(i)