import time

from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QScrollArea, QVBoxLayout, QWidget
from qfluentwidgets import (
    BodyLabel,
    ComboBox,
    InfoBar,
    InfoBarPosition,
    LineEdit,
    PrimaryPushButton,
    PushButton,
    SpinBox,
    SubtitleLabel,
)

from algorithms.bankers.safety import check_safety, fmt_seq, request_resources
from services.history_service import get_history
from services.playback_controller import PlaybackController
from styles import colors
from ui.components.matrix_table import MatrixTable
from ui.components.simulation_controls import SimulationControls
from visualization.resource_graph import ResourceGraph

SAMPLE = dict(
    alloc=[[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]],
    maxi=[[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]],
    avail=[3, 3, 2])


class BankersPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("bankers")
        self.result = None
        self.ctrl = PlaybackController(self)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setStyleSheet("QScrollArea{background:transparent;border:none;}")
        scroll.viewport().setStyleSheet("background:transparent;")
        outer.addWidget(scroll)
        inner = QWidget()
        inner.setObjectName("bankersInner")
        inner.setStyleSheet("#bankersInner{background:transparent;}")
        scroll.setWidget(inner)
        root = QVBoxLayout(inner)
        root.setContentsMargins(24, 16, 24, 16)
        root.setSpacing(12)
        root.addWidget(SubtitleLabel("Banker's Algorithm"))

        top = QHBoxLayout()
        self.n_spin, self.m_spin = SpinBox(), SpinBox()
        self.n_spin.setRange(1, 8)
        self.m_spin.setRange(1, 6)
        sample_btn, run_btn = PushButton("Load textbook example"), PrimaryPushButton("Check safety")
        for w in (BodyLabel("Processes"), self.n_spin, BodyLabel("Resource types"), self.m_spin, sample_btn):
            top.addWidget(w)
        top.addStretch()
        top.addWidget(run_btn)
        root.addLayout(top)
        root.addWidget(SubtitleLabel("Resource allocation graph"))
        self.graph = ResourceGraph()
        root.addWidget(self.graph)

        self.t_alloc, self.t_max = MatrixTable("Allocation"), MatrixTable("Maximum")
        self.t_need = MatrixTable("Need", editable=False)
        self.t_avail = MatrixTable("Available")
        grid = QGridLayout()
        for k, (title, tbl) in enumerate([("Allocation", self.t_alloc), ("Maximum", self.t_max),
                                          ("Need = Maximum − Allocation", self.t_need),
                                          ("Available", self.t_avail)]):
            box = QVBoxLayout()
            box.addWidget(BodyLabel(title))
            box.addWidget(tbl)
            box.addStretch()
            grid.addLayout(box, k // 2, k % 2)
        root.addLayout(grid)

        root.addWidget(SubtitleLabel("Safe sequence walkthrough"))
        self.work_label = BodyLabel("Work: -")
        self.seq_label = BodyLabel("Sequence so far: -")
        self.note_label = BodyLabel("Press 'Check safety', then Play or Next.")
        self.note_label.setWordWrap(True)
        for w in (self.work_label, self.seq_label, self.note_label, SimulationControls(self.ctrl)):
            root.addWidget(w)

        root.addWidget(SubtitleLabel("Resource request"))
        req = QHBoxLayout()
        self.req_pid, self.req_edit = ComboBox(), LineEdit()
        self.req_edit.setPlaceholderText("e.g. 1 0 2")
        submit = PrimaryPushButton("Submit request")
        for w in (BodyLabel("Process"), self.req_pid, BodyLabel("Request"), self.req_edit):
            req.addWidget(w)
        req.addWidget(submit)
        req.addStretch()
        root.addLayout(req)
        self.req_label = BodyLabel("")
        self.req_label.setWordWrap(True)
        root.addWidget(self.req_label)
        root.addStretch()

        self.n_spin.valueChanged.connect(self._apply_size)
        self.m_spin.valueChanged.connect(self._apply_size)
        self.t_alloc.itemChanged.connect(self._refresh_need)
        self.t_max.itemChanged.connect(self._refresh_need)
        sample_btn.clicked.connect(self._load_sample)
        run_btn.clicked.connect(self.run)
        submit.clicked.connect(self.submit_request)
        self.ctrl.step_changed.connect(self._show_step)
        self._load_sample()

    # ---- setup / helpers ----
    def _apply_size(self) -> None:
        n, m = self.n_spin.value(), self.m_spin.value()
        rows, cols = [f"P{i}" for i in range(n)], [chr(65 + j) for j in range(m)]
        for t in (self.t_alloc, self.t_max, self.t_need):
            t.resize_to(n, m, rows, cols)
        self.t_avail.resize_to(1, m, ["Avail"], cols)
        self.req_pid.clear()
        self.req_pid.addItems(rows)
        self._refresh_need()

    def _load_sample(self) -> None:
        self.n_spin.setValue(len(SAMPLE["alloc"]))
        self.m_spin.setValue(len(SAMPLE["avail"]))
        self._apply_size()
        self.t_alloc.set_matrix(SAMPLE["alloc"])
        self.t_max.set_matrix(SAMPLE["maxi"])
        self.t_avail.set_matrix([SAMPLE["avail"]])
        self._refresh_need()
        self.result = None
        self.t_need.highlight_row(-1)
        self.req_label.setText("")

    def _refresh_need(self, *_) -> None:
        try:
            a, mx = self.t_alloc.matrix(), self.t_max.matrix()
        except ValueError:
            return
        need = [[x - y for x, y in zip(rm, ra)] for rm, ra in zip(mx, a)]
        self.t_need.set_matrix(need)
        self.graph.set_state(a, need)
        
    def _state(self):
        return self.t_alloc.matrix(), self.t_max.matrix(), self.t_avail.matrix()[0]

    def _error(self, msg: str) -> None:
        InfoBar.error("Invalid input", msg, duration=4000,
                      position=InfoBarPosition.TOP, parent=self.window())

    # ---- safety check ----
    def run(self) -> None:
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
        get_history().record("Banker's Algorithm", "Safety",
                             {"allocation": alloc, "maximum": maxi, "available": avail},
                             {"safe": float(res.safe), "sequence_length": float(len(res.sequence))}, ms)
        self.ctrl.load(len(res.steps))      # emits step_changed(0) -> _show_step

    def _show_step(self, i: int) -> None:
        if not self.result:
            return
        s = self.result.steps[i]
        self.t_need.highlight_row(-1 if s.evaluating is None else s.evaluating)
        self.graph.set_highlight(-1 if s.evaluating is None else s.evaluating)
        self.work_label.setText(f"Work (available resources) = {list(s.work)}")
        self.seq_label.setText("Sequence so far: " + (fmt_seq(s.sequence) if s.sequence else "-"))
        self.note_label.setText(s.note)
        last = i == len(self.result.steps) - 1
        color = (colors.SUCCESS if self.result.safe else colors.ERROR) if last else colors.TEXT2
        self.note_label.setStyleSheet(f"color:{color};")

    # ---- resource request ----
    def submit_request(self) -> None:
        try:
            req = [int(x) for x in self.req_edit.text().replace(",", " ").split()]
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
        self.req_label.setStyleSheet(f"color:{color};")
        text = r.reason
        if r.granted:
            self.t_alloc.set_matrix(r.allocation)
            self.t_avail.set_matrix([r.available])
            self._refresh_need()
            self.result = r.safety              # walk through the new state's safe sequence
            self.ctrl.load(len(r.safety.steps))
            text += "  The matrices above now show the new state."
        self.req_label.setText(text)
        get_history().record("Banker's Algorithm", "Request",
                             {"pid": self.req_pid.currentIndex(), "request": req,
                              "allocation": alloc, "maximum": maxi, "available": avail},
                             {"granted": float(r.granted)}, ms)