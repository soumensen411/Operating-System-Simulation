"""CPU scheduling page: process rail on the left, schedule stage on the right."""
from __future__ import annotations

import time
from dataclasses import asdict

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QPalette
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QStyledItemDelegate,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import InfoBar, InfoBarPosition

from algorithms.cpu_scheduling.engine import ALGORITHMS, simulate
from core.models import CpuResult, Process
from services.history_service import get_history
from services.playback_controller import PlaybackController
from styles import cpu_theme as T
from ui.components.algorithm_list import AlgorithmList
from ui.components.stage_strip import StageStrip
from ui.components.timeline_chart import TimelineChart
from ui.components.transport_bar import TransportBar

SAMPLE = [("P1", 0, 7, 2), ("P2", 2, 4, 1), ("P3", 4, 1, 3), ("P4", 5, 4, 2)]
ROW_H, MAX_INPUT_ROWS = 32, 8
RAIL_W = 288

QSS = f"""
#cpuSchedulingPage, #cpuContent {{ background: {T.BG}; }}
QScrollArea {{ background: transparent; border: none; }}
QLabel {{ color: {T.TEXT}; background: transparent; }}
#pageTitle {{ font-size: 20px; font-weight: 500; }}
#pageSub {{ color: {T.TEXT2}; font-size: 13px; }}
#sectionTitle {{ font-size: 13px; font-weight: 500; }}
#caption {{ color: {T.TEXT3}; font-size: 12px; }}
#panel {{ background: {T.PANEL}; border: 1px solid {T.LINE}; border-radius: 12px; }}
#divider {{ background: {T.LINE}; }}
QTableWidget {{ background: transparent; border: none; outline: 0; color: {T.TEXT};
    font-size: 13px; }}
QTableWidget::item {{ border-bottom: 1px solid {T.LINE}; padding: 0 8px; }}
QTableWidget::item:selected {{ background: {T.INSET}; color: {T.TEXT}; }}
QHeaderView {{ background: transparent; }}
QHeaderView::section {{ background: transparent; color: {T.TEXT3}; border: none;
    border-bottom: 1px solid {T.LINE}; padding: 0 8px; font-size: 12px; font-weight: 400; }}
QTableWidget QLineEdit {{ background: {T.INSET}; color: {T.TEXT}; border: 1px solid {T.AMBER};
    border-radius: 4px; padding: 0 4px; selection-background-color: {T.AMBER};
    selection-color: {T.ON_AMBER}; }}
QPushButton#primary {{ background: {T.AMBER}; color: {T.ON_AMBER}; border: none; border-radius: 8px;
    font-size: 13px; font-weight: 500; }}
QPushButton#primary:hover {{ background: {T.AMBER_HOVER}; }}
QPushButton#primary:pressed {{ background: {T.AMBER_PRESSED}; }}
QPushButton#primary:focus {{ border: 2px solid {T.TEXT}; }}
QPushButton#quiet {{ background: transparent; color: {T.TEXT2}; border: 1px solid {T.LINE};
    border-radius: 8px; font-size: 12px; }}
QPushButton#quiet:hover {{ background: {T.INSET}; color: {T.TEXT}; }}
QPushButton#quiet:focus {{ border-color: {T.TEXT2}; }}
QToolButton#tbtn {{ background: transparent; border: 1px solid {T.LINE}; border-radius: 8px; }}
QToolButton#tbtn:hover {{ background: {T.INSET}; }}
QToolButton#tbtn:focus {{ border-color: {T.TEXT2}; }}
QToolButton#tbtn:disabled {{ border-color: {T.LINE}; }}
QToolButton#play {{ background: {T.AMBER}; border: none; border-radius: 8px; }}
QToolButton#play:hover {{ background: {T.AMBER_HOVER}; }}
QToolButton#play:disabled {{ background: {T.INSET}; }}
QToolButton#play:focus {{ border: 2px solid {T.TEXT}; }}
#field {{ background: {T.INSET}; border: 1px solid {T.LINE}; border-radius: 8px; }}
QCheckBox {{ color: {T.TEXT2}; spacing: 8px; font-size: 13px; }}
QCheckBox::indicator {{ width: 16px; height: 16px; border-radius: 4px;
    border: 1px solid {T.TEXT3}; }}
QCheckBox::indicator:checked {{ background: {T.AMBER}; border-color: {T.AMBER}; }}
QCheckBox:focus {{ color: {T.TEXT}; }}
QSlider::groove:horizontal {{ height: 4px; background: {T.LINE}; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {T.TEXT3}; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: {T.TEXT}; width: 12px; height: 12px;
    margin: -4px 0; border-radius: 6px; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {T.LINE}; border-radius: 4px; min-height: 24px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
"""


class _CenteredEditorDelegate(QStyledItemDelegate):
    def createEditor(self, parent, option, index):
        editor = super().createEditor(parent, option, index)
        if isinstance(editor, QLineEdit):
            editor.setAlignment(Qt.AlignCenter)
        return editor


def _label(text: str, name: str | None = None) -> QLabel:
    lab = QLabel(text)
    if name:
        lab.setObjectName(name)
    return lab


def _panel() -> tuple[QFrame, QVBoxLayout]:
    frame = QFrame()
    frame.setObjectName("panel")
    lay = QVBoxLayout(frame)
    lay.setContentsMargins(16, 16, 16, 16)
    lay.setSpacing(12)
    return frame, lay


def _button(text: str, name: str, height: int = 32) -> QPushButton:
    b = QPushButton(text)
    b.setObjectName(name)
    b.setFixedHeight(height)
    b.setCursor(Qt.PointingHandCursor)
    return b


def _table(headers: list[str], aligns: list[Qt.AlignmentFlag], editable: bool) -> QTableWidget:
    t = QTableWidget(0, len(headers))
    t.setFrameShape(QFrame.NoFrame)
    t.setShowGrid(False)
    t.verticalHeader().hide()
    t.verticalHeader().setDefaultSectionSize(ROW_H)
    t.horizontalHeader().setFixedHeight(ROW_H)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    t.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
    t.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    for c, (h, a) in enumerate(zip(headers, aligns)):
        item = QTableWidgetItem(h)
        item.setTextAlignment(a | Qt.AlignVCenter)
        t.setHorizontalHeaderItem(c, item)
    if editable:
        t.setItemDelegate(_CenteredEditorDelegate(t))
        t.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed
                          | QAbstractItemView.AnyKeyPressed)
    else:
        t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        t.setSelectionMode(QAbstractItemView.NoSelection)
        t.setFocusPolicy(Qt.NoFocus)
    return t


def _fit(table: QTableWidget, max_rows: int | None = None) -> None:
    rows = table.rowCount() if max_rows is None else min(table.rowCount(), max_rows)
    table.setFixedHeight(ROW_H * (rows + 1) + 2)


class _Figure(QWidget):
    """One metric: a quiet label, a large tabular figure, and a unit."""

    def __init__(self, label: str, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        lay.addWidget(_label(label, "caption"))
        row = QHBoxLayout()
        row.setSpacing(4)
        self.value = QLabel("-")
        self.value.setFont(T.mono_font(24))
        self.unit = _label("", "caption")
        row.addWidget(self.value)
        row.addWidget(self.unit, 0, Qt.AlignBottom)
        row.addStretch()
        lay.addLayout(row)

    def set(self, value: str, unit: str = "") -> None:
        self.value.setText(value)
        self.unit.setText(unit)


class _FigureGrid(QWidget):
    """Five figures in one row with hairline dividers; wraps to 3 + 2 when the stage is narrow."""
    WIDE_MIN = 760

    def __init__(self, figures: list[_Figure], parent=None):
        super().__init__(parent)
        self._figs = figures
        self._dividers = []
        for _ in figures[1:]:
            d = QFrame()
            d.setObjectName("divider")
            d.setFixedWidth(1)
            self._dividers.append(d)
        self._grid = QGridLayout(self)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setSpacing(16)
        self._wide: bool | None = None
        self._arrange(True)

    def _arrange(self, wide: bool) -> None:
        if wide == self._wide:
            return
        self._wide = wide
        while self._grid.count():
            self._grid.takeAt(0)
        for c in range(12):
            self._grid.setColumnStretch(c, 0)
        for d in self._dividers:
            d.setVisible(wide)
        if wide:
            col = 0
            for i, f in enumerate(self._figs):
                if i:
                    self._grid.addWidget(self._dividers[i - 1], 0, col)
                    col += 1
                self._grid.addWidget(f, 0, col)
                self._grid.setColumnStretch(col, 1)
                col += 1
        else:
            for i, f in enumerate(self._figs):
                self._grid.addWidget(f, i // 3, i % 3)
                self._grid.setColumnStretch(i % 3, 1)

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        self._arrange(self.width() >= self.WIDE_MIN)


class CpuSchedulingPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("cpuSchedulingPage")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(QSS)
        self.result: CpuResult | None = None
        self.ctrl = PlaybackController(self)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        outer.addWidget(scroll)
        content = QWidget()
        content.setObjectName("cpuContent")
        scroll.setWidget(content)
        root = QVBoxLayout(content)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(16)

        head = QVBoxLayout()
        head.setSpacing(4)
        head.addWidget(_label("CPU scheduling", "pageTitle"))
        head.addWidget(_label("Compare how each policy orders the same processes", "pageSub"))
        root.addLayout(head)

        body = QHBoxLayout()
        body.setSpacing(16)
        body.addWidget(self._build_rail(), 0, Qt.AlignTop)
        body.addLayout(self._build_stage(), 1)
        root.addLayout(body)
        root.addStretch()

        self.algo.currentTextChanged.connect(self._on_algo_changed)
        self.add_btn.clicked.connect(self._add_next_process)
        self.del_btn.clicked.connect(self._remove_selected)
        self.reset_btn.clicked.connect(self._load_sample_rows)
        self.run_btn.clicked.connect(self.run)
        self.q_minus.clicked.connect(lambda: self.quantum.stepBy(-1))
        self.q_plus.clicked.connect(lambda: self.quantum.stepBy(1))
        self.ctrl.step_changed.connect(self._show_step)

        self._load_sample_rows()
        self._on_algo_changed(self.algo.currentText())

    # ---- layout ----
    def _build_rail(self) -> QFrame:
        rail, lay = _panel()
        rail.setFixedWidth(RAIL_W)
        lay.setSpacing(8)

        lay.addWidget(_label("Algorithm", "sectionTitle"))
        self.algo = AlgorithmList(ALGORITHMS)
        lay.addWidget(self.algo)

        lay.addSpacing(8)
        self.quantum_row = QWidget()
        qrow = QHBoxLayout(self.quantum_row)
        qrow.setContentsMargins(0, 0, 0, 0)
        qrow.setSpacing(8)
        qrow.addWidget(_label("Time quantum", "caption"))
        qrow.addStretch()
        self.q_minus, self.q_plus = _button("−", "quiet"), _button("+", "quiet")
        for b in (self.q_minus, self.q_plus):
            b.setFixedSize(32, 32)
        # Not styled with QSS on purpose: a QSS box on QSpinBox collapses its text field to 1px.
        # The surface comes from the wrapper frame, the colors from the palette.
        self.quantum = QSpinBox()
        self.quantum.setRange(1, 100)
        self.quantum.setValue(2)
        self.quantum.setButtonSymbols(QSpinBox.NoButtons)
        self.quantum.setFrame(False)
        self.quantum.setAlignment(Qt.AlignCenter)
        self.quantum.setFont(T.mono_font(13))
        pal = self.quantum.palette()
        pal.setColor(QPalette.Base, QColor(0, 0, 0, 0))
        pal.setColor(QPalette.Text, QColor(T.TEXT))
        pal.setColor(QPalette.Highlight, QColor(T.AMBER))
        pal.setColor(QPalette.HighlightedText, QColor(T.ON_AMBER))
        self.quantum.setPalette(pal)
        field = QFrame()
        field.setObjectName("field")
        field.setFixedSize(56, 32)
        flay = QHBoxLayout(field)
        flay.setContentsMargins(1, 1, 1, 1)
        flay.addWidget(self.quantum)
        for w in (self.q_minus, field, self.q_plus):
            qrow.addWidget(w)
        lay.addWidget(self.quantum_row)
        self.preempt = QCheckBox("Preemptive")
        lay.addWidget(self.preempt)

        lay.addSpacing(8)
        lay.addWidget(_label("Processes", "sectionTitle"))
        self.table = _table(["PID", "Arrival", "Burst", "Priority"],
                            [Qt.AlignCenter] * 4, editable=True)
        lay.addWidget(self.table)
        btns = QHBoxLayout()
        btns.setSpacing(8)
        self.add_btn = _button("Add", "quiet")
        self.del_btn = _button("Remove", "quiet")
        self.reset_btn = _button("Reset", "quiet")
        for b in (self.add_btn, self.del_btn, self.reset_btn):
            btns.addWidget(b)
        lay.addLayout(btns)

        lay.addSpacing(8)
        self.run_btn = _button("Run simulation", "primary", 40)
        lay.addWidget(self.run_btn)
        return rail

    def _build_stage(self) -> QVBoxLayout:
        stage = QVBoxLayout()
        stage.setSpacing(16)

        self.strip = StageStrip()
        stage.addWidget(self.strip)

        tl, tl_lay = _panel()
        tl_lay.addWidget(_label("Schedule", "sectionTitle"))
        self.timeline = TimelineChart()
        tl_lay.addWidget(self.timeline)
        legend = "Solid blocks run on the CPU, dashed lines wait in the queue, rings mark arrival"
        tl_lay.addWidget(_label(legend, "caption"))
        divider = QFrame()
        divider.setObjectName("divider")
        divider.setFixedHeight(1)
        tl_lay.addWidget(divider)
        self.transport = TransportBar(self.ctrl)
        tl_lay.addWidget(self.transport)
        stage.addWidget(tl)

        fig_panel, fig_lay = _panel()
        self.fig = {k: _Figure(label) for k, label in (
            ("avg_waiting", "Average waiting"), ("avg_turnaround", "Average turnaround"),
            ("avg_response", "Average response"), ("cpu_utilization", "CPU utilization"),
            ("throughput", "Throughput"))}
        fig_lay.addWidget(_FigureGrid(list(self.fig.values())))
        stage.addWidget(fig_panel)

        res_panel, res_lay = _panel()
        res_lay.addWidget(_label("Per-process results", "sectionTitle"))
        self.result_table = _table(["Process", "Completion", "Turnaround", "Waiting", "Response"],
                                   [Qt.AlignLeft] + [Qt.AlignRight] * 4, editable=False)
        res_lay.addWidget(self.result_table)
        stage.addWidget(res_panel)
        return stage

    # ---- algorithm dynamic controls ----
    def _on_algo_changed(self, algo_name: str) -> None:
        is_rr, is_priority = algo_name == "RR", algo_name == "Priority"
        self.quantum_row.setVisible(is_rr)
        self.quantum.setVisible(is_rr)
        self.preempt.setVisible(is_priority)
        self._reset_simulation()

    def _reset_simulation(self) -> None:
        self.result = None
        self.ctrl.reset()
        self.timeline.set_result(None)
        self.strip.set_step(None)
        self.transport.set_total(0)
        for f in self.fig.values():
            f.set("-")
        self.result_table.setRowCount(0)
        _fit(self.result_table)

    # ---- table helpers ----
    def _load_sample_rows(self) -> None:
        self.table.setRowCount(0)
        for row in SAMPLE:
            self._add_row(*row)
        self._reset_simulation()

    def _add_row(self, pid, arrival, burst, priority) -> None:
        r = self.table.rowCount()
        self.table.insertRow(r)
        for c, v in enumerate((pid, arrival, burst, priority)):
            item = QTableWidgetItem(str(v))
            item.setTextAlignment(Qt.AlignCenter)
            item.setFont(T.mono_font(13))
            self.table.setItem(r, c, item)
        _fit(self.table, MAX_INPUT_ROWS)

    def _add_next_process(self) -> None:
        nums = []
        for r in range(self.table.rowCount()):
            item = self.table.item(r, 0)
            t = item.text().strip() if item else ""
            if t.startswith("P") and t[1:].isdigit():
                nums.append(int(t[1:]))
        self._add_row(f"P{max(nums, default=0) + 1}", 0, 1, 0)
        self.table.scrollToBottom()

    def _remove_selected(self) -> None:
        rows = sorted({i.row() for i in self.table.selectedItems()}, reverse=True)
        if not rows and self.table.rowCount() > 0:
            rows = [self.table.rowCount() - 1]
        for r in rows:
            self.table.removeRow(r)
        _fit(self.table, MAX_INPUT_ROWS)
        self._reset_simulation()

    def _read_processes(self) -> list[Process]:
        procs = []
        for r in range(self.table.rowCount()):
            cells = [(self.table.item(r, c).text() if self.table.item(r, c) else "").strip()
                     for c in range(4)]
            try:
                procs.append(Process(cells[0], int(cells[1]), int(cells[2]), int(cells[3] or 0)))
            except (ValueError, IndexError):
                raise ValueError(
                    f"Row {r + 1}: arrival, burst and priority must be whole numbers")
        return procs

    # ---- run / display ----
    def run(self) -> None:
        try:
            procs = self._read_processes()
            t0 = time.perf_counter()
            self.result = simulate(procs, self.algo.currentText(),
                                   quantum=self.quantum.value(),
                                   preemptive=self.preempt.isChecked())
            ms = (time.perf_counter() - t0) * 1000
        except ValueError as e:
            InfoBar.error("Invalid input", str(e), duration=4000,
                          position=InfoBarPosition.TOP, parent=self.window())
            return

        res = self.result
        get_history().record(
            "CPU Scheduling", res.algorithm,
            {"processes": [asdict(p) for p in procs], "quantum": self.quantum.value(),
             "preemptive": self.preempt.isChecked()}, res.metrics, ms)

        self.timeline.set_result(res)
        self.transport.set_total(len(res.steps))
        self.ctrl.load(len(res.steps))
        m = res.metrics
        self.fig["avg_waiting"].set(f"{m['avg_waiting']:.2f}", "units")
        self.fig["avg_turnaround"].set(f"{m['avg_turnaround']:.2f}", "units")
        self.fig["avg_response"].set(f"{m['avg_response']:.2f}", "units")
        self.fig["cpu_utilization"].set(f"{m['cpu_utilization']:.1f}", "%")
        self.fig["throughput"].set(f"{m['throughput']:.3f}", "per unit")

        self.result_table.setRowCount(len(res.stats))
        for i, s in enumerate(res.stats):
            for c, v in enumerate((s.pid, s.completion, s.turnaround, s.waiting, s.response)):
                item = QTableWidgetItem(str(v))
                item.setTextAlignment((Qt.AlignLeft if c == 0 else Qt.AlignRight) | Qt.AlignVCenter)
                item.setFont(T.mono_font(13))
                self.result_table.setItem(i, c, item)
        _fit(self.result_table)
        self._show_step(0)

    def _show_step(self, i: int) -> None:
        if not self.result or not self.result.steps:
            return
        step = self.result.steps[i]
        self.timeline.set_step(i)
        self.strip.set_step(step)
        tint = QBrush(QColor(242, 163, 58, 36))
        for r in range(self.result_table.rowCount()):
            item = self.result_table.item(r, 0)
            running = item is not None and item.text() == step.running
            for c in range(self.result_table.columnCount()):
                cell = self.result_table.item(r, c)
                if cell:
                    cell.setBackground(tint if running else QBrush())
