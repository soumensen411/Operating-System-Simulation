"""Protection and security page: access matrix, file permissions and password strength."""
from __future__ import annotations

import time
from html import escape

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QHeaderView, QLabel, QSizePolicy, QVBoxLayout, QWidget
from qfluentwidgets import InfoBar, InfoBarPosition

from algorithms.security.access_matrix import (
    acl,
    capabilities,
    parse_requests,
    parse_rights,
    rights_text,
    run_requests,
)
from algorithms.security.authentication import (
    ATTACKERS,
    charset_size,
    crack_seconds,
    entropy_bits,
    format_duration,
    hash_password,
    strength,
    verify_password,
)
from algorithms.security.permissions import (
    CLASSES,
    apply_umask,
    check_access,
    parse_mode,
    to_octal,
    to_symbolic,
)
from services.history_service import get_history
from services.playback_controller import PlaybackController
from styles import design as T
from styles.theme import theme_signals
from ui.components.form import field, inputs_row, ints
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

DOMAINS = ["D1", "D2", "D3"]
OBJECTS = ["F1", "F2", "F3", "Printer"]
SAMPLE_MATRIX = [["rwo", "", "rx", ""], ["r", "rwo", "", "w"], ["", "r", "rwxo", "w"]]
SAMPLE_REQUESTS = ("D2 write F1; D1 grant r F1 D3; D3 read F1; D2 grant r F2 D1; "
                   "D1 read F2; D3 grant w F2 D1; D1 revoke r F1 D3; D3 read F1")
TABS = ("Access matrix", "File permissions", "Passwords")


def _fade(color: str, alpha: int) -> QColor:
    c = QColor(color)
    c.setAlpha(alpha)
    return c


class AccessGrid(QWidget):
    """Domains down the side, objects across the top. The outlined cell is the one the
    current request touched; amber rights changed on this step."""

    ROW, GAP, HEAD = 38, 4, 30

    def __init__(self, parent=None):
        super().__init__(parent)
        self._d: list[str] = []
        self._o: list[str] = []
        self._now: tuple[tuple[str, ...], ...] = ()
        self._prev: tuple[tuple[str, ...], ...] = ()
        self._cell: tuple[int, int] | None = None
        self._ok = True
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setFixedHeight(self.HEAD + 4 * (self.ROW + self.GAP))

    def set_data(self, domains, objects, now, prev, cell, ok) -> None:
        self._d, self._o, self._now, self._prev = domains, objects, now, prev
        self._cell, self._ok = cell, ok
        self.setFixedHeight(self.HEAD + len(domains) * (self.ROW + self.GAP))
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not self._d:
            return
        left = 72
        cw = max(60.0, (self.width() - left) / len(self._o))
        p.setFont(T.mono_font(12))
        for c, name in enumerate(self._o):
            p.setPen(QColor(T.TEXT2))
            p.drawText(QRectF(left + c * cw, 0, cw - self.GAP, self.HEAD), Qt.AlignCenter, name)
        for r, dom in enumerate(self._d):
            y = self.HEAD + r * (self.ROW + self.GAP)
            p.setPen(QColor(T.TEXT2))
            p.setFont(T.mono_font(12))
            p.drawText(QRectF(0, y, left - 8, self.ROW), Qt.AlignVCenter | Qt.AlignLeft, dom)
            for c in range(len(self._o)):
                rect = QRectF(left + c * cw, y, cw - self.GAP, self.ROW)
                hot = self._cell == (r, c)
                fill = QColor(T.INSET)
                if hot:
                    fill = _fade(T.SUCCESS if self._ok else T.ERROR, 46)
                p.setPen(QPen(QColor(T.LINE), 1))
                p.setBrush(fill)
                p.drawRoundedRect(rect, 8, 8)
                if hot:
                    p.setBrush(Qt.NoBrush)
                    p.setPen(QPen(QColor(T.SUCCESS if self._ok else T.ERROR), 1.5))
                    p.drawRoundedRect(rect.adjusted(-1, -1, 1, 1), 9, 9)
                text = self._now[r][c]
                changed = bool(self._prev) and self._prev[r][c] != text
                p.setPen(QColor(T.AMBER if changed else T.TEXT if text else T.TEXT3))
                p.setFont(T.mono_font(14, medium=changed))
                p.drawText(rect, Qt.AlignCenter, text or "-")


class ModeBits(QWidget):
    """Nine permission bits in owner, group and other groups."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._mode = 0
        self._cls = ""
        self._right = "r"
        self.setFixedHeight(84)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def set_data(self, mode: int, matched: str, right: str) -> None:
        self._mode, self._cls, self._right = mode, matched, right
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cell, gap, group_gap = 44, 4, 24
        for g, name in enumerate(CLASSES):
            x0 = g * (3 * cell + 2 * gap + group_gap)
            p.setFont(T.ui_font(12))
            p.setPen(QColor(T.TEXT if name == self._cls else T.TEXT2))
            p.drawText(QRectF(x0, 0, 3 * cell + 2 * gap, 22), Qt.AlignLeft | Qt.AlignVCenter,
                       name)
            for k, ch in enumerate("rwx"):
                rect = QRectF(x0 + k * (cell + gap), 28, cell, 44)
                on = bool(self._mode & ((4 >> k) << (6 - 3 * g)))
                p.setPen(Qt.NoPen if on else QPen(QColor(T.LINE), 1))
                p.setBrush(QColor(T.AMBER) if on else QColor(T.INSET))
                p.drawRoundedRect(rect, 8, 8)
                if name == self._cls and ch == self._right:
                    p.setBrush(Qt.NoBrush)
                    p.setPen(QPen(QColor(T.TEXT), 1.5))
                    p.drawRoundedRect(rect.adjusted(-2, -2, 2, 2), 10, 10)
                p.setPen(QColor(T.ON_AMBER if on else T.TEXT3))
                p.setFont(T.mono_font(16))
                p.drawText(rect, Qt.AlignCenter, ch if on else "-")


class StrengthBar(QWidget):
    TICKS = (28, 36, 60, 80)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._bits = 0.0
        self.setFixedHeight(40)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def set_bits(self, bits: float) -> None:
        self._bits = bits
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = self.width()
        track = QRectF(0, 4, w, 8)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(T.INSET))
        p.drawRoundedRect(track, 4, 4)
        frac = min(self._bits / 100, 1.0)
        if frac > 0:
            p.setBrush(QColor(T.AMBER))
            p.drawRoundedRect(QRectF(0, 4, max(8.0, w * frac), 8), 4, 4)
        p.setFont(T.mono_font(10, medium=False))
        for t in self.TICKS:
            x = w * t / 100
            p.setPen(QPen(QColor(T.LINE), 1))
            p.drawLine(int(x), 16, int(x), 22)
            p.setPen(QColor(T.TEXT3))
            p.drawText(QRectF(x - 20, 22, 40, 16), Qt.AlignCenter, f"{t}")


class ProtectionSecurityPage(PageShell):
    def __init__(self, parent=None):
        super().__init__("protectionSecurity", "Protection and security",
                         "Who may touch what: access matrices, file permission bits and "
                         "password strength", parent=parent)
        self.tabs = Segmented(TABS)
        self.header_row.addWidget(self.tabs, 0, Qt.AlignBottom)
        self.panes = [self._build_matrix(), self._build_perms(), self._build_password()]
        for pane in self.panes:
            self.content.addWidget(pane)
        self.content.addStretch()
        self.tabs.currentIndexChanged.connect(self._switch)
        self._switch(0)
        self.run_matrix(record=False)
        self.check_perms(record=False)
        self._analyze_text()

    def _switch(self, i: int) -> None:
        for k, pane in enumerate(self.panes):
            pane.setVisible(k == i)

    def _error(self, msg: str) -> None:
        InfoBar.error("Invalid input", msg, duration=4000,
                      position=InfoBarPosition.TOP, parent=self.window())

    # ── access matrix ──────────────────────────────────────────────────────

    def _build_matrix(self) -> QWidget:
        box = QWidget()
        lay = QVBoxLayout(box)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(16)
        self.ctrl = PlaybackController(self)
        self.matrix_table = make_table(["Domain"] + OBJECTS,
                                       [Qt.AlignLeft] + [Qt.AlignCenter] * len(OBJECTS),
                                       editable=True)
        self.matrix_table.setRowCount(len(DOMAINS))
        for r, d in enumerate(DOMAINS):
            it = table_item(d, Qt.AlignLeft)
            it.setFlags(Qt.ItemIsEnabled)
            self.matrix_table.setItem(r, 0, it)
        self._fill_matrix_table()
        fit_table(self.matrix_table)
        self.requests = text_input(SAMPLE_REQUESTS, width=560)
        self.matrix_run = button("Run requests", "primary", 36)
        self.matrix_reset = button("Reset sample", height=36)
        inp, il = panel()
        il.addWidget(label("Rights per cell: r read, w write, x execute, o owner "
                           "(owners may grant and revoke). Double-click a cell to edit",
                           "caption"))
        il.addWidget(self.matrix_table)
        il.addLayout(inputs_row(field("Requests: <domain> read <object>, "
                                      "<domain> grant r <object> <domain>, "
                                      "<domain> revoke r <object> <domain>", self.requests),
                                action=self.matrix_run))
        il.addWidget(self.matrix_reset, 0, Qt.AlignLeft)
        lay.addWidget(inp)

        self.grid = AccessGrid()
        self.matrix_verdict = label("Press Run requests")
        self.matrix_verdict.setTextFormat(Qt.RichText)
        self.matrix_verdict.setWordWrap(True)
        self.transport = TransportBar(self.ctrl)
        stage, sl = panel()
        sl.addWidget(label("Access matrix", "sectionTitle"))
        for w in (self.grid, self.matrix_verdict, divider(), self.transport):
            sl.addWidget(w)
        lay.addWidget(stage)

        self.mfig = {k: Figure(t) for k, t in (("granted", "Granted"), ("denied", "Denied"),
                                               ("matrix_changes", "Matrix changes"))}
        figs, fl = panel()
        fl.addWidget(FigureGrid(list(self.mfig.values())))
        lay.addWidget(figs)

        self.acl_label = self._mono_label()
        self.cap_label = self._mono_label()
        lay.addWidget(ResponsiveGrid([
            self._block("Access lists, one per object", self.acl_label),
            self._block("Capability lists, one per domain", self.cap_label)],
            min_item_width=300, align_top=True))

        self.matrix_run.clicked.connect(self.run_matrix)
        self.matrix_reset.clicked.connect(self._reset_matrix)
        self.ctrl.step_changed.connect(self._show_matrix_step)
        self._access = None
        self._start = ()
        return box

    @staticmethod
    def _mono_label() -> QLabel:
        lb = QLabel()
        lb.setFont(T.mono_font(13, medium=False))
        lb.setTextFormat(Qt.RichText)
        lb.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        lb.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        lb.setTextInteractionFlags(Qt.TextSelectableByMouse)
        return lb

    @staticmethod
    def _block(title: str, body: QWidget) -> QWidget:
        frame, lay = panel()
        frame.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
        lay.addWidget(label(title, "sectionTitle"))
        lay.addWidget(body)
        return frame

    def _fill_matrix_table(self) -> None:
        for r, row in enumerate(SAMPLE_MATRIX):
            for c, v in enumerate(row):
                self.matrix_table.setItem(r, c + 1, table_item(v, Qt.AlignCenter))

    def _reset_matrix(self) -> None:
        self._fill_matrix_table()
        self.requests.setText(SAMPLE_REQUESTS)
        self.run_matrix(record=False)

    def _read_matrix(self) -> dict:
        matrix = {}
        for r, d in enumerate(DOMAINS):
            for c, o in enumerate(OBJECTS):
                item = self.matrix_table.item(r, c + 1)
                rights = parse_rights(item.text() if item else "")
                if rights:
                    matrix[(d, o)] = rights
        return matrix

    def run_matrix(self, record: bool = True) -> None:
        try:
            matrix = self._read_matrix()
            reqs = parse_requests(self.requests.text())
            t0 = time.perf_counter()
            res = run_requests(DOMAINS, OBJECTS, matrix, reqs)
            ms = (time.perf_counter() - t0) * 1000
        except ValueError as e:
            self._error(str(e))
            return
        self._access = res
        self._matrix0 = matrix
        self._start = tuple(tuple(rights_text(matrix.get((d, o), frozenset())) for o in OBJECTS)
                            for d in DOMAINS)
        if record is not False:
            get_history().record("Protection & Security", "Access matrix",
                                 {"requests": [list(r) for r in reqs]}, res.metrics, ms)
        for k, f in self.mfig.items():
            f.set(f"{res.metrics[k]:.0f}")
        self.transport.set_total(len(res.steps) + 1)
        self.ctrl.load(len(res.steps) + 1)
        self._show_matrix_step(0)

    def _show_matrix_step(self, i: int) -> None:
        res = self._access
        if not res:
            return
        if i == 0:
            now, prev, cell, ok = self._start, (), None, True
            self.matrix_verdict.setText("Starting matrix. Step forward to apply the first request")
        else:
            s = res.steps[i - 1]
            now = s.matrix
            prev = res.steps[i - 2].matrix if i > 1 else self._start
            cell, ok = s.cell, s.granted
            colour = T.SUCCESS if ok else T.ERROR
            self.matrix_verdict.setText(
                f'<span style="color:{colour}">{"Granted" if ok else "Denied"}</span>'
                f'&nbsp;&nbsp;<span style="font-family:monospace">{escape(s.text)}</span>'
                f'&nbsp;&nbsp;{escape(s.reason)}')
        self.grid.set_data(DOMAINS, OBJECTS, now, prev, cell, ok)
        matrix = {(d, o): parse_rights(now[r][c]) for r, d in enumerate(DOMAINS)
                  for c, o in enumerate(OBJECTS) if now[r][c]}
        self.acl_label.setText("<br>".join(self._line(o, acl(DOMAINS, OBJECTS, matrix, o))
                                           for o in OBJECTS))
        self.cap_label.setText("<br>".join(
            self._line(d, capabilities(DOMAINS, OBJECTS, matrix, d)) for d in DOMAINS))

    @staticmethod
    def _line(name: str, pairs: list[tuple[str, str]]) -> str:
        body = ",&nbsp; ".join(f"{escape(a)}&nbsp;<span style='color:{T.AMBER}'>{escape(r)}</span>"
                               for a, r in pairs) or f"<span style='color:{T.TEXT3}'>none</span>"
        return f"<span style='color:{T.TEXT}'>{escape(name)}</span>&nbsp;&nbsp;{body}"

    # ── file permissions ───────────────────────────────────────────────────

    def _build_perms(self) -> QWidget:
        box = QWidget()
        lay = QVBoxLayout(box)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(16)
        self.f_owner = SpinField(0, 65535, 1000)
        self.f_group = SpinField(0, 65535, 100)
        self.f_mode = text_input("640", width=130)
        self.u_uid = SpinField(0, 65535, 1001)
        self.u_gids = text_input("100 200", width=130)
        self.right = Segmented(["r", "w", "x"])
        self.perm_run = button("Check access", "primary", 36)
        inp, il = panel()
        il.addWidget(label("The first matching class decides: owner, then group, then other. "
                           "Root bypasses read and write", "caption"))
        il.addLayout(inputs_row(field("File owner (uid)", self.f_owner),
                                field("File group (gid)", self.f_group),
                                field("Mode: 640 or rw-r-----", self.f_mode)))
        il.addLayout(inputs_row(field("User (uid)", self.u_uid),
                                field("User groups (gids)", self.u_gids),
                                field("Wants to", self.right), action=self.perm_run))
        lay.addWidget(inp)

        self.bits = ModeBits()
        self.perm_verdict = label("")
        self.perm_verdict.setTextFormat(Qt.RichText)
        self.perm_verdict.setWordWrap(True)
        stage, sl = panel()
        sl.addWidget(label("Permission bits", "sectionTitle"))
        sl.addWidget(self.bits)
        sl.addWidget(self.perm_verdict)
        lay.addWidget(stage)

        self.pfig = {k: Figure(t) for k, t in (("oct", "Octal"), ("sym", "Symbolic"),
                                               ("cls", "Matched class"), ("res", "Result"))}
        figs, fl = panel()
        fl.addWidget(FigureGrid(list(self.pfig.values())))
        lay.addWidget(figs)

        self.umask = text_input("022", width=110)
        self.umask_file = Figure("New file (base 666)")
        self.umask_dir = Figure("New directory (base 777)")
        um, ul = panel()
        ul.addWidget(label("umask", "sectionTitle"))
        ul.addLayout(inputs_row(field("umask (octal)", self.umask)))
        ul.addWidget(FigureGrid([self.umask_file, self.umask_dir]))
        lay.addWidget(um)

        self.perm_run.clicked.connect(self.check_perms)
        self.umask.textChanged.connect(self._update_umask)
        self.f_mode.returnPressed.connect(self.check_perms)
        return box

    def check_perms(self, record: bool = True) -> None:
        try:
            mode = parse_mode(self.f_mode.text())
            gids = ints(self.u_gids.text(), "User groups") if self.u_gids.text().strip() else []
            right = self.right.currentText() or "r"
            t0 = time.perf_counter()
            ok, cls, why = check_access(mode, self.f_owner.value(), self.f_group.value(),
                                        self.u_uid.value(), gids, right)
            ms = (time.perf_counter() - t0) * 1000
        except ValueError as e:
            self._error(str(e))
            return
        self.bits.set_data(mode, cls, right)
        colour = T.SUCCESS if ok else T.ERROR
        self.perm_verdict.setText(f'<span style="color:{colour}">{"Allowed" if ok else "Denied"}'
                                  f'</span>&nbsp;&nbsp;{escape(why)}')
        self.pfig["oct"].set(to_octal(mode))
        self.pfig["sym"].set(to_symbolic(mode))
        self.pfig["cls"].set(cls)
        self.pfig["res"].set("Allowed" if ok else "Denied")
        self._update_umask()
        if record is not False:
            get_history().record("Protection & Security", "File permissions",
                                 {"mode": to_octal(mode), "right": right},
                                 {"granted": float(ok)}, ms)

    def _update_umask(self) -> None:
        try:
            um = int(self.umask.text() or "0", 8)
        except ValueError:
            self.umask_file.set("-")
            self.umask_dir.set("-")
            return
        for fig, base in ((self.umask_file, 0o666), (self.umask_dir, 0o777)):
            mode = apply_umask(base, um)
            fig.set(f"{to_octal(mode)}  {to_symbolic(mode)}")

    # ── passwords ──────────────────────────────────────────────────────────

    def _build_password(self) -> QWidget:
        box = QWidget()
        lay = QVBoxLayout(box)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(16)
        self.pw = text_input("Tr0ub4dor&3", "Type a made-up password", width=360)
        self.pw_run = button("Hash it", "primary", 36)
        inp, il = panel()
        il.addLayout(inputs_row(field("Practice password (stays on this computer, "
                                      "never saved)", self.pw), action=self.pw_run))
        lay.addWidget(inp)

        self.bar = StrengthBar()
        self.pfigs = {k: Figure(t) for k, t in (("len", "Length"), ("set", "Alphabet size"),
                                                ("bits", "Entropy"), ("str", "Strength"))}
        figs, fl = panel()
        fl.addWidget(FigureGrid(list(self.pfigs.values())))
        fl.addWidget(self.bar)
        fl.addWidget(label("Entropy in bits. An upper bound: words and patterns are much weaker",
                           "caption"))
        lay.addWidget(figs)

        self.attack = make_table(["Attacker", "Guesses per second", "Average time to crack"],
                                 [Qt.AlignLeft, Qt.AlignRight, Qt.AlignRight])
        self.attack.setRowCount(len(ATTACKERS))
        fit_table(self.attack)
        head = self.attack.horizontalHeader()
        head.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        head.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        head.setSectionResizeMode(2, QHeaderView.Stretch)
        self.hash_label = self._mono_label()
        self.hash_label.setWordWrap(True)
        self._pw_grid = ResponsiveGrid([
            self._block("Time to crack", self.attack),
            self._block("Salted hashing (PBKDF2-SHA256)", self.hash_label)],
            min_item_width=440, align_top=True)
        lay.addWidget(self._pw_grid)

        self.pw.textChanged.connect(self._analyze_text)
        self.pw_run.clicked.connect(self.hash_it)
        self.pw.returnPressed.connect(self.hash_it)
        theme_signals.changed.connect(self._render_hash)
        self._salted = None
        return box

    def _analyze_text(self) -> None:
        pw = self.pw.text()
        bits = entropy_bits(pw)
        self.pfigs["len"].set(str(len(pw)))
        self.pfigs["set"].set(str(charset_size(pw)))
        self.pfigs["bits"].set(f"{bits:.1f}", "bits")
        self.pfigs["str"].set(strength(bits) if pw else "-")
        self.bar.set_bits(bits)
        for r, (name, rate) in enumerate(ATTACKERS):
            when = format_duration(crack_seconds(bits, rate)) if pw else "-"
            vals = (name, f"{rate:,.0f}", when)
            for c, v in enumerate(vals):
                self.attack.setItem(r, c, table_item(v, Qt.AlignLeft if c == 0 else Qt.AlignRight))
        self._salted = None
        self._render_hash()

    def _render_hash(self, *_args) -> None:
        if self._salted is None:
            self.hash_label.setText(
                f"<span style='color:{T.TEXT3}'>Press Hash it to salt and hash this password "
                f"twice</span>")
        else:
            s1, h1, s2, h2, good, bad = self._salted

            def row(tag: str, salt: str, digest: str) -> str:
                return (f"<span style='color:{T.TEXT2}'>{tag}</span><br>"
                        f"salt&nbsp;&nbsp;{salt[:16]}...<br>"
                        f"hash&nbsp;&nbsp;<span style='color:{T.AMBER}'>{digest[:32]}...</span>")

            self.hash_label.setText(
                row("Same password, first salt", s1, h1) + "<br><br>" +
                row("Same password, second salt", s2, h2) + "<br><br>" +
                f"<span style='color:{T.TEXT2}'>Different salts give different hashes, so one "
                f"precomputed table cannot crack every account.</span><br>"
                f"Right password verifies: <span style='color:{T.SUCCESS}'>{good}</span>"
                f"&nbsp;&nbsp;Wrong password verifies: <span style='color:{T.ERROR}'>{bad}</span>")
        w = max(240, self.hash_label.width())
        h = self.hash_label.heightForWidth(w)
        self.hash_label.setMinimumHeight(h if h > 0 else self.hash_label.sizeHint().height())
        self.hash_label.updateGeometry()
        if frame := self.hash_label.parentWidget():
            frame.layout().invalidate()
            frame.setMinimumHeight(frame.layout().minimumSize().height())
            frame.updateGeometry()
        self._pw_grid.layout().invalidate()
        self._pw_grid.updateGeometry()
        self._pw_grid.setMinimumHeight(self._pw_grid.layout().minimumSize().height())
        self._pw_grid.layout().activate()

    def hash_it(self) -> None:
        pw = self.pw.text()
        if not pw:
            self._error("Type a password first")
            return
        t0 = time.perf_counter()
        s1, h1 = hash_password(pw)
        s2, h2 = hash_password(pw)
        good = verify_password(pw, s1, h1)
        bad = verify_password(pw + "x", s1, h1)
        ms = (time.perf_counter() - t0) * 1000

        self._salted = (s1, h1, s2, h2, good, bad)
        self._render_hash()
        bits = entropy_bits(pw)
        get_history().record("Protection & Security", "Password strength",
                             {"length": len(pw)}, {"entropy_bits": bits}, ms)
