"""Banker's algorithm page: inputs on the left, walkthrough, matrices and graph on the right."""
from __future__ import annotations

import time

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QVBoxLayout
from qfluentwidgets import InfoBar, InfoBarPosition

from algorithms.bankers.safety import check_safety, fmt_seq, request_resources
from services.history_service import get_history
from services.playback_controller import PlaybackController
from styles import design as T
from ui.components.matrix_table import MatrixTable
from ui.components.page_shell import PageShell
from ui.components.segmented import Segmented
from ui.components.spin_field import SpinField
from ui.components.transport_bar import TransportBar
from ui.components.widgets import button, divider, label, panel, text_input
from visualization.resource_graph import ResourceGraph

MULTI_SAMPLE = dict(
    alloc=[[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]],
    maxi=[[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]],
    avail=[3, 3, 2],
)

# Classic single-instance deadlock cycle (P1 holds R1, waits for R2; P2 holds R2, waits for R1)
SINGLE_SAMPLE = dict(alloc=[[1, 0], [0, 1]], maxi=[[1, 1], [1, 1]], avail=[0, 0])

SAMPLE = MULTI_SAMPLE
RAIL_W = 288


def _spin_row(caption: str, spin: SpinField) -> QHBoxLayout:
    row = QHBoxLayout()
    row.addWidget(label(caption, "caption"))
    row.addStretch()
    row.addWidget(spin)
    return row


class BankersPage(PageShell):
    def __init__(self, parent=None):
        super().__init__("bankers", "Banker's algorithm",
                         "Check whether a state is safe, then test resource requests",
                         parent=parent)
        self.result = None
        self.ctrl = PlaybackController(self)

        body = QHBoxLayout()
        body.setSpacing(16)
        body.addWidget(self._build_rail(), 0, Qt.AlignTop)
        body.addLayout(self._build_stage(), 1)
        self.content.addLayout(body)
        self.content.addStretch()

        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        self.n_spin.valueChanged.connect(self._apply_size)
        self.m_spin.valueChanged.connect(self._apply_size)
        for t in (self.t_alloc, self.t_max, self.t_avail):
            t.itemChanged.connect(self._refresh_need)
        self.sample_btn.clicked.connect(self._on_load_sample_clicked)
        self.run_btn.clicked.connect(lambda: self.run(auto_play=True))
        self.submit_btn.clicked.connect(self.submit_request)
        self.ctrl.step_changed.connect(self._show_step)

        self._load_sample(MULTI_SAMPLE)
        self.run(auto_play=False)

    # ---- layout ----
    def _build_rail(self):
        rail, lay = panel()
        rail.setFixedWidth(RAIL_W)
        lay.setSpacing(8)

        lay.addWidget(label("System", "sectionTitle"))
        self.mode_combo = Segmented(["Multi-instance", "Deadlock cycle"])
        lay.addWidget(self.mode_combo)
        self.n_spin, self.m_spin = SpinField(1, 8, 5), SpinField(1, 6, 3)
        lay.addLayout(_spin_row("Processes", self.n_spin))
        lay.addLayout(_spin_row("Resource types", self.m_spin))
        self.sample_btn = button("Reset sample")
        self.run_btn = button("Check safety", "primary", 40)
        lay.addWidget(self.sample_btn)
        lay.addWidget(self.run_btn)

        lay.addSpacing(8)
        lay.addWidget(divider())
        lay.addSpacing(8)
        lay.addWidget(label("Resource request", "sectionTitle"))
        lay.addWidget(label("Process", "caption"))
        self.req_pid = Segmented(max_per_row=5)
        lay.addWidget(self.req_pid)
        lay.addWidget(label("Request vector", "caption"))
        self.req_edit = text_input()
        lay.addWidget(self.req_edit)
        self.submit_btn = button("Submit request")
        lay.addWidget(self.submit_btn)
        return rail

    def _build_stage(self) -> QVBoxLayout:
        stage = QVBoxLayout()
        stage.setSpacing(16)

        walk, wl = panel()
        wl.addWidget(label("Walkthrough", "sectionTitle"))
        self.status_banner = label("")
        self.status_banner.setFont(T.ui_font(16, medium=True))
        self.work_label = label("")
        self.seq_label = label("")
        for lab in (self.work_label, self.seq_label):
            lab.setFont(T.mono_font(13, medium=False))
        self.note_label = label("")
        self.note_label.setWordWrap(True)
        self.req_label = label("")
        self.req_label.setWordWrap(True)
        for w in (self.status_banner, self.work_label, self.seq_label, self.note_label):
            wl.addWidget(w)
        wl.addWidget(divider())
        self.transport = TransportBar(self.ctrl)
        wl.addWidget(self.transport)
        wl.addWidget(self.req_label)
        stage.addWidget(walk)

        mat, ml = panel()
        ml.addWidget(label("Resource matrices", "sectionTitle"))
        self.t_alloc, self.t_max = MatrixTable("Allocation"), MatrixTable("Maximum")
        self.t_need = MatrixTable("Need", editable=False)
        self.t_avail = MatrixTable("Available")
        self.t_work = MatrixTable("Work", editable=False)
        grid = QGridLayout()
        grid.setHorizontalSpacing(24)
        grid.setVerticalSpacing(16)
        cells = [[("Allocation: held by each process", self.t_alloc)],
                 [("Maximum: peak claim", self.t_max)],
                 [("Need: maximum minus allocation", self.t_need)],
                 [("Available: unallocated now", self.t_avail),
                  ("Work: available during the check", self.t_work)]]
        for k, group in enumerate(cells):
            box = QVBoxLayout()
            box.setSpacing(4)
            for title, tbl in group:
                box.addWidget(label(title, "caption"))
                box.addWidget(tbl)
                box.addSpacing(8)
            box.addStretch()
            grid.addLayout(box, k // 2, k % 2)
        ml.addLayout(grid)
        stage.addWidget(mat)

        graph_panel, gl = panel()
        gl.addWidget(label("Resource allocation graph", "sectionTitle"))
        self.graph = ResourceGraph()
        gl.addWidget(self.graph)
        stage.addWidget(graph_panel)
        return stage

    # ---- status helpers ----
    def _set_status(self, text: str, color: str) -> None:
        self.status_banner.setText(text)
        self.status_banner.setStyleSheet(f"color: {color};")

    def _set_note(self, text: str, color: str | None = None) -> None:
        self.note_label.setText(text)
        self.note_label.setStyleSheet(f"color: {color or T.TEXT2};")

    # ---- setup / helpers ----
    def _on_mode_changed(self, idx: int) -> None:
        if idx == 1:
            self.graph.set_mode("single")
            self._load_sample(SINGLE_SAMPLE)
        else:
            self.graph.set_mode("multi")
            self._load_sample(MULTI_SAMPLE)
        self.run(auto_play=True)

    def _on_load_sample_clicked(self) -> None:
        self._load_sample(SINGLE_SAMPLE if self.mode_combo.currentIndex() == 1 else MULTI_SAMPLE)
        self.run(auto_play=False)

    def _apply_size(self) -> None:
        n, m = self.n_spin.value(), self.m_spin.value()
        is_single = self.mode_combo.currentIndex() == 1
        if is_single and n == 2 and m == 2:
            rows, cols = ["P1", "P2"], ["R1", "R2"]
        else:
            rows = [f"P{i + 1}" if is_single else f"P{i}" for i in range(n)]
            cols = [f"R{j + 1}" if is_single else chr(65 + j) for j in range(m)]

        for t in (self.t_alloc, self.t_max, self.t_need):
            t.resize_to(n, m, rows, cols)
        self.t_avail.resize_to(1, m, ["Avail"], cols)
        self.t_work.resize_to(1, m, ["Work"], cols)
        self.req_pid.clear()
        self.req_pid.addItems(rows)
        self.req_edit.setPlaceholderText("e.g. " + " ".join(["1", "0", "2", "0", "0", "0"][:m]))
        self._refresh_need()
        self._reset_walkthrough()

    def _reset_walkthrough(self) -> None:
        self.result = None
        self.ctrl.reset()
        self.transport.set_total(0)
        for t in (self.t_alloc, self.t_max, self.t_need, self.t_work):
            t.highlight_status()
        self.graph.set_highlight(-1, ())
        self.graph.set_status(None)
        self._set_status("Ready to check safety", T.TEXT3)
        self.work_label.setText("Work: -")
        self.seq_label.setText("Sequence so far: -")
        self._set_note("Press Check safety to step through the algorithm")

    def _load_sample(self, sample_data: dict | None = None) -> None:
        if sample_data is None:
            sample_data = SINGLE_SAMPLE if self.mode_combo.currentIndex() == 1 else MULTI_SAMPLE
        self.n_spin.blockSignals(True)
        self.m_spin.blockSignals(True)
        self.n_spin.setValue(len(sample_data["alloc"]))
        self.m_spin.setValue(len(sample_data["avail"]))
        self.n_spin.blockSignals(False)
        self.m_spin.blockSignals(False)
        self._apply_size()
        self.t_alloc.set_matrix(sample_data["alloc"])
        self.t_max.set_matrix(sample_data["maxi"])
        self.t_avail.set_matrix([sample_data["avail"]])
        self.t_work.set_matrix([sample_data["avail"]])
        self._refresh_need()
        self._reset_walkthrough()
        self._set_request_text("", T.TEXT2)

    def _set_request_text(self, text: str, color: str) -> None:
        self.req_label.setText(text)
        self.req_label.setStyleSheet(f"color: {color};")
        self.req_label.setVisible(bool(text))

    def _refresh_need(self, *_) -> None:
        try:
            a, mx = self.t_alloc.matrix(), self.t_max.matrix()
        except ValueError:
            return
        need = [[x - y for x, y in zip(rm, ra)] for rm, ra in zip(mx, a)]
        self.t_need.set_matrix(need)
        try:
            avail = self.t_avail.matrix()[0]
        except (ValueError, IndexError):
            avail = None
        self.graph.set_mode("single" if self.mode_combo.currentIndex() == 1 else "multi")
        self.graph.set_state(a, need, avail)

    def _state(self):
        return self.t_alloc.matrix(), self.t_max.matrix(), self.t_avail.matrix()[0]

    def _error(self, msg: str) -> None:
        InfoBar.error("Invalid input", msg, duration=4000,
                      position=InfoBarPosition.TOP, parent=self.window())

    # ---- safety check ----
    def run(self, auto_play: bool = False) -> None:
        try:
            alloc, maxi, avail = self._state()
            t0 = time.perf_counter()
            res = check_safety(alloc, maxi, avail)
            ms = (time.perf_counter() - t0) * 1000
        except ValueError as e:
            self._error(str(e))
            return
        self.result = res
        self.t_need.set_matrix([list(r) for r in res.need])
        self.t_work.set_matrix([avail])
        get_history().record(
            "Banker's Algorithm", "Safety",
            {"allocation": alloc, "maximum": maxi, "available": avail},
            {"safe": float(res.safe), "sequence_length": float(len(res.sequence))}, ms)
        self.transport.set_total(len(res.steps))
        self.ctrl.load(len(res.steps))      # emits step_changed(0) -> _show_step
        if auto_play:
            self.ctrl.play()

    def _show_step(self, i: int) -> None:
        if not self.result:
            return
        s = self.result.steps[i]
        evaluating = s.evaluating
        finished = s.finished

        cell_eval = None
        need_tooltips = {}
        alloc_tooltips = {}
        work_tooltips = {}

        if evaluating is not None:
            need_row = self.result.need[evaluating]
            alloc_matrix = self.t_alloc.matrix()
            alloc_row = alloc_matrix[evaluating] if evaluating < len(alloc_matrix) else [0] * len(need_row)

            is_fin_now = bool(finished and evaluating < len(finished) and finished[evaluating])
            if is_fin_now:
                work_before = [w - a for w, a in zip(s.work, alloc_row)]
            else:
                work_before = list(s.work)

            cell_eval = {}
            for c in range(len(need_row)):
                col_name = self.t_need.horizontalHeaderItem(c).text() if self.t_need.horizontalHeaderItem(c) else f"R{c+1}"
                n_val = need_row[c]
                w_val = work_before[c]
                ok = (n_val <= w_val)
                cell_eval[c] = ok
                p_item = self.t_alloc.verticalHeaderItem(evaluating)
                p_name = p_item.text() if p_item else f"P{evaluating}"
                p_name = p_name.replace("▶", "").replace("✓", "").replace("✗", "").strip()
                if ok:
                    need_tooltips[(evaluating, c)] = f"{p_name} Need: {n_val} ≤ Work: {w_val} (Available ✓)"
                else:
                    short = n_val - w_val
                    need_tooltips[(evaluating, c)] = f"{p_name} Need: {n_val} > Work: {w_val} (Shortage of {short} ✗)"
                alloc_tooltips[(evaluating, c)] = f"{p_name} holds {alloc_row[c]} of {col_name}"
                work_tooltips[(0, c)] = f"Work: {s.work[c]} units of {col_name} available"

        last = (i == len(self.result.steps) - 1)
        stuck = [p for p in range(len(finished)) if not finished[p]] if (last and not self.result.safe) else None

        self.t_need.highlight_status(evaluating, finished, cell_eval=cell_eval, cell_tooltips=need_tooltips, stuck_processes=stuck)
        self.t_alloc.highlight_status(evaluating, finished, cell_tooltips=alloc_tooltips,
                                      is_release=bool(finished and evaluating is not None and finished[evaluating]),
                                      stuck_processes=stuck)
        self.t_max.highlight_status(evaluating, finished, stuck_processes=stuck)

        self.t_work.set_matrix([list(s.work)])
        is_work_boosted = bool(evaluating is not None and finished and evaluating < len(finished) and finished[evaluating])
        self.t_work.highlight_status(evaluating=0 if evaluating is not None else None,
                                     cell_eval={c: True for c in range(len(s.work))} if is_work_boosted else None,
                                     cell_tooltips=work_tooltips)
        self.graph.set_highlight(-1 if s.evaluating is None else s.evaluating, s.finished)

        self.work_label.setText(f"Work (available now): {list(s.work)}")
        self.seq_label.setText("Sequence so far: " + (fmt_seq(s.sequence) if s.sequence else "-"))

        if i == len(self.result.steps) - 1:
            if self.result.safe:
                self.graph.set_status("safe")
                self._set_status(f"Safe. Sequence {fmt_seq(self.result.sequence)}", T.SUCCESS)
                self._set_note(s.note, T.SUCCESS)
            else:
                self.graph.set_status("deadlock")
                self._set_status("Unsafe. No safe sequence exists, deadlock is possible", T.ERROR)
                self._set_note(s.note, T.ERROR)
        else:
            self.graph.set_status(None)
            self._set_status("Checking processes", T.AMBER)
            self._set_note(s.note, T.TEXT)

    # ---- resource request ----
    def submit_request(self) -> None:
        text_val = self.req_edit.text().strip()
        if not text_val:
            self._error(f"Enter {self.m_spin.value()} request values, one per resource type")
            return
        try:
            req = [int(x) for x in text_val.replace(",", " ").split()]
        except ValueError:
            self._error("Enter the request as whole numbers, for example 1 0 2")
            return

        try:
            alloc, maxi, avail = self._state()
            t0 = time.perf_counter()
            r = request_resources(alloc, maxi, avail, self.req_pid.currentIndex(), req)
            ms = (time.perf_counter() - t0) * 1000
        except ValueError as e:
            self._error(str(e))
            return

        color = {"granted": T.SUCCESS, "wait": T.AMBER}.get(r.stage, T.ERROR)
        text = r.reason
        if r.granted:
            self.t_alloc.set_matrix(r.allocation)
            self.t_avail.set_matrix([r.available])
            self._refresh_need()
            self.result = r.safety              # walk through the new state's safe sequence
            self.transport.set_total(len(r.safety.steps))
            self.ctrl.load(len(r.safety.steps))
            self.ctrl.play()
            text += "  The matrices now show the granted state."
        self._set_request_text(text, color)
        get_history().record(
            "Banker's Algorithm", "Request",
            {"pid": self.req_pid.currentIndex(), "request": req,
             "allocation": alloc, "maximum": maxi, "available": avail},
            {"granted": float(r.granted)}, ms)

