import time
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QVBoxLayout, QWidget
from qfluentwidgets import (BodyLabel, CardWidget, ComboBox, InfoBar, InfoBarPosition, LineEdit,
                            PrimaryPushButton, PushButton, SubtitleLabel)
from algorithms.bankers.safety import check_safety, fmt_seq, request_resources
from services.history_service import get_history
from services.playback_controller import PlaybackController
from styles import colors
from ui.components.matrix_table import MatrixTable
from ui.components.scroll_page import make_scrollable
from ui.components.simulation_controls import SimulationControls
from ui.components.spin_box import SpinBox
from visualization.resource_graph import ResourceGraph

MULTI_SAMPLE = dict(
    alloc=[[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]],
    maxi=[[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]],
    avail=[3, 3, 2],
)

# Classic single-instance deadlock cycle (P1 holds R1, waits for R2; P2 holds R2, waits for R1)
SINGLE_SAMPLE = dict(
    alloc=[[1, 0], [0, 1]],
    maxi=[[1, 1], [1, 1]],
    avail=[0, 0],
)

SAMPLE = MULTI_SAMPLE


class BankersPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("bankers")
        self.result = None
        self.ctrl = PlaybackController(self)

        root = make_scrollable(self, "bankers")
        root.addWidget(SubtitleLabel("Banker's Algorithm & Resource Allocation Graph"))

        # --- 1. Configuration & Controls ---
        top_card = CardWidget()
        top_layout = QVBoxLayout(top_card)
        top_bar = QHBoxLayout()

        self.mode_combo = ComboBox()
        self.mode_combo.addItems([
            "Multi-Instance (Textbook Banker's)",
            "Single-Instance (RAG Deadlock Cycle)",
        ])
        self.mode_combo.setFixedWidth(240)

        self.n_spin, self.m_spin = SpinBox(), SpinBox()
        self.n_spin.setRange(1, 8)
        self.m_spin.setRange(1, 6)
        self.n_spin.setFixedWidth(100)
        self.m_spin.setFixedWidth(100)

        sample_btn = PushButton("Reset sample")
        run_btn = PrimaryPushButton("Check safety & simulate")

        for w in (
            BodyLabel("Resource mode:"),
            self.mode_combo,
            BodyLabel("Processes:"),
            self.n_spin,
            BodyLabel("Resource types:"),
            self.m_spin,
            sample_btn,
        ):
            top_bar.addWidget(w)
        top_bar.addStretch()
        top_bar.addWidget(run_btn)
        top_layout.addLayout(top_bar)
        root.addWidget(top_card)

        # --- 2. Resource Matrices ---
        mat_card = CardWidget()
        mat_lay = QVBoxLayout(mat_card)
        mat_lay.addWidget(SubtitleLabel("Resource Matrices"))

        self.t_alloc = MatrixTable("Allocation")
        self.t_max = MatrixTable("Maximum")
        self.t_need = MatrixTable("Need", editable=False)
        self.t_avail = MatrixTable("Available")
        self.t_work = MatrixTable("Work", editable=False)

        grid = QGridLayout()
        # Col 0, Row 0: Allocation
        b_alloc = QVBoxLayout()
        b_alloc.addWidget(BodyLabel("Allocation (Held by process)"))
        b_alloc.addWidget(self.t_alloc)
        grid.addLayout(b_alloc, 0, 0)

        # Col 1, Row 0: Maximum
        b_max = QVBoxLayout()
        b_max.addWidget(BodyLabel("Maximum (Peak requirement)"))
        b_max.addWidget(self.t_max)
        grid.addLayout(b_max, 0, 1)

        # Col 0, Row 1: Need
        b_need = QVBoxLayout()
        b_need.addWidget(BodyLabel("Need = Maximum − Allocation"))
        b_need.addWidget(self.t_need)
        grid.addLayout(b_need, 1, 0)

        # Col 1, Row 1: Available & Work
        b_avail = QVBoxLayout()
        b_avail.addWidget(BodyLabel("Available (Initial unallocated)"))
        b_avail.addWidget(self.t_avail)
        b_avail.addWidget(BodyLabel("Work (Available resources during safety check)"))
        b_avail.addWidget(self.t_work)
        b_avail.addStretch()
        grid.addLayout(b_avail, 1, 1)

        mat_lay.addLayout(grid)
        root.addWidget(mat_card)

        # --- 3. Safe Sequence Walkthrough ---
        walk_card = CardWidget()
        walk_lay = QVBoxLayout(walk_card)
        walk_lay.addWidget(SubtitleLabel("Safe Sequence Walkthrough"))

        self.status_banner = BodyLabel("Status: Ready to evaluate safety.")
        self.status_banner.setStyleSheet(f"font-weight: bold; color: {colors.TEXT};")
        self.work_label = BodyLabel("Work: -")
        self.seq_label = BodyLabel("Sequence so far: -")
        self.note_label = BodyLabel("Press 'Check safety' to begin the step-by-step walkthrough.")
        self.note_label.setWordWrap(True)

        for w in (self.status_banner, self.work_label, self.seq_label, self.note_label,
                  SimulationControls(self.ctrl)):
            walk_lay.addWidget(w)
        root.addWidget(walk_card)

        # --- 4. Resource Request Simulation ---
        req_card = CardWidget()
        req_lay = QVBoxLayout(req_card)
        req_lay.addWidget(SubtitleLabel("Resource Request Simulation"))
        req_bar = QHBoxLayout()
        self.req_pid = ComboBox()
        self.req_edit = LineEdit()
        self.req_edit.setMinimumWidth(220)
        self.req_edit.setStyleSheet(f"color: {colors.TEXT}; font-size: 13px; font-weight: 500;")
        submit_btn = PrimaryPushButton("Submit request")
        for w in (BodyLabel("Process:"), self.req_pid, BodyLabel("Request vector:"), self.req_edit, submit_btn):
            req_bar.addWidget(w)
        req_bar.addStretch()
        req_lay.addLayout(req_bar)
        self.req_label = BodyLabel("")
        self.req_label.setWordWrap(True)
        req_lay.addWidget(self.req_label)
        root.addWidget(req_card)

        # --- 5. Resource Allocation Graph ---
        graph_card = CardWidget()
        graph_lay = QVBoxLayout(graph_card)
        graph_lay.addWidget(SubtitleLabel("Resource Allocation Graph"))
        self.graph = ResourceGraph()
        graph_lay.addWidget(self.graph)
        root.addWidget(graph_card)

        root.addStretch()

        # Connect signals
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        self.n_spin.valueChanged.connect(self._apply_size)
        self.m_spin.valueChanged.connect(self._apply_size)
        self.t_alloc.itemChanged.connect(self._refresh_need)
        self.t_max.itemChanged.connect(self._refresh_need)
        self.t_avail.itemChanged.connect(self._refresh_need)
        sample_btn.clicked.connect(self._on_load_sample_clicked)
        run_btn.clicked.connect(lambda: self.run(auto_play=True))
        submit_btn.clicked.connect(self.submit_request)
        self.ctrl.step_changed.connect(self._show_step)

        self._load_sample(MULTI_SAMPLE)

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
        if self.mode_combo.currentIndex() == 1:
            self._load_sample(SINGLE_SAMPLE)
        else:
            self._load_sample(MULTI_SAMPLE)

    def _apply_size(self) -> None:
        n, m = self.n_spin.value(), self.m_spin.value()
        is_single = (self.mode_combo.currentIndex() == 1) if hasattr(self, "mode_combo") else False
        if is_single and n == 2 and m == 2:
            rows, cols = ["P1", "P2"], ["R1", "R2"]
        else:
            rows = [f"P{i+1}" if is_single else f"P{i}" for i in range(n)]
            cols = [f"R{j+1}" if is_single else chr(65 + j) for j in range(m)]

        for t in (self.t_alloc, self.t_max, self.t_need):
            t.resize_to(n, m, rows, cols)
        self.t_avail.resize_to(1, m, ["Avail"], cols)
        self.t_work.resize_to(1, m, ["Work"], cols)
        self.req_pid.clear()
        self.req_pid.addItems(rows)
        # Update placeholder to match resource count
        placeholder = " ".join(["1", "0", "2", "0", "0", "0"][:m])
        self.req_edit.setPlaceholderText(f"e.g. {placeholder}")
        self._refresh_need()
        self._reset_walkthrough()

    def _reset_walkthrough(self) -> None:
        self.result = None
        self.ctrl.reset()
        self.t_alloc.highlight_status()
        self.t_max.highlight_status()
        self.t_need.highlight_status()
        self.t_work.highlight_status()
        self.graph.set_highlight(-1, ())
        self.graph.set_status(None)
        self.status_banner.setText("Status: Ready to evaluate safety.")
        self.status_banner.setStyleSheet(f"font-weight: bold; color: {colors.TEXT};")
        self.work_label.setText("Work: -")
        self.seq_label.setText("Sequence so far: -")
        self.note_label.setText("Press 'Check safety & simulate' to begin the step-by-step walkthrough.")
        self.note_label.setStyleSheet(f"color: {colors.TEXT2};")

    def _load_sample(self, sample_data: dict | None = None) -> None:
        if sample_data is None:
            sample_data = SINGLE_SAMPLE if (hasattr(self, "mode_combo") and self.mode_combo.currentIndex() == 1) else MULTI_SAMPLE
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
        self.req_label.setText("")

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
        if hasattr(self, "mode_combo"):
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
        get_history().record("Banker's Algorithm", "Safety",
                             {"allocation": alloc, "maximum": maxi, "available": avail},
                             {"safe": float(res.safe), "sequence_length": float(len(res.sequence))}, ms)
        self.ctrl.load(len(res.steps))      # emits step_changed(0) -> _show_step
        if auto_play:
            self.ctrl.play()

    def _show_step(self, i: int) -> None:
        if not self.result:
            return
        s = self.result.steps[i]
        evaluating = s.evaluating
        finished = s.finished

        self.t_need.highlight_status(evaluating, finished)
        self.t_alloc.highlight_status(evaluating, finished)
        self.t_work.set_matrix([list(s.work)])
        self.t_work.highlight_status(evaluating=0)
        self.graph.set_highlight(-1 if evaluating is None else evaluating, finished)

        self.work_label.setText(f"Work (available resources) = {list(s.work)}")
        self.seq_label.setText("Sequence so far: " + (fmt_seq(s.sequence) if s.sequence else "-"))
        self.note_label.setText(s.note)

        last = (i == len(self.result.steps) - 1)
        if last:
            if self.result.safe:
                self.graph.set_status("safe")
                self.status_banner.setText(f"STATUS: SAFE — Safe Sequence: {fmt_seq(self.result.sequence)}")
                self.status_banner.setStyleSheet(f"font-weight: bold; color: {colors.SUCCESS};")
                self.note_label.setStyleSheet(f"color: {colors.SUCCESS}; font-weight: bold;")
            else:
                self.graph.set_status("deadlock")
                self.status_banner.setText("STATUS: UNSAFE / DEADLOCK POSSIBLE — No safe sequence exists!")
                self.status_banner.setStyleSheet(f"font-weight: bold; color: {colors.ERROR};")
                self.note_label.setStyleSheet(f"color: {colors.ERROR}; font-weight: bold;")
        else:
            self.graph.set_status(None)
            self.status_banner.setText(f"Step {i + 1} of {len(self.result.steps)}: Evaluating process safety...")
            self.status_banner.setStyleSheet(f"font-weight: bold; color: {colors.ACCENT};")
            self.note_label.setStyleSheet(f"color: {colors.TEXT};")

    # ---- resource request ----
    def submit_request(self) -> None:
        text_val = self.req_edit.text().strip()
        if not text_val:
            self._error(f"Please enter {self.m_spin.value()} resource request values.")
            return
        try:
            req = [int(x) for x in text_val.replace(",", " ").split()]
        except ValueError:
            self._error("Enter the request as whole numbers, e.g. 1 0 2.")
            return

        try:
            alloc, maxi, avail = self._state()
            t0 = time.perf_counter()
            r = request_resources(alloc, maxi, avail, self.req_pid.currentIndex(), req)
            ms = (time.perf_counter() - t0) * 1000
        except ValueError as e:
            self._error(str(e))
            return

        color = {"granted": colors.SUCCESS, "wait": colors.WARNING}.get(r.stage, colors.ERROR)
        self.req_label.setStyleSheet(f"color: {color}; font-weight: 500;")
        text = r.reason
        if r.granted:
            self.t_alloc.set_matrix(r.allocation)
            self.t_avail.set_matrix([r.available])
            self._refresh_need()
            self.result = r.safety              # walk through the new state's safe sequence
            self.ctrl.load(len(r.safety.steps))
            self.ctrl.play()
            text += "  (The matrices above have been updated to the granted state.)"
        self.req_label.setText(text)
        get_history().record("Banker's Algorithm", "Request",
                             {"pid": self.req_pid.currentIndex(), "request": req,
                              "allocation": alloc, "maximum": maxi, "available": avail},
                             {"granted": float(r.granted)}, ms)
