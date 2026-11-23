"""Protection and Security Simulation Page:
Simulates Access Control Matrix, Access Control Lists (ACL),
Capability Lists (C-Lists), and Role-Based Access Control (RBAC)
with live interactive policy enforcement and auditing.
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import (
    BodyLabel,
    CardWidget,
    ComboBox,
    InfoBar,
    InfoBarPosition,
    LineEdit,
    Pivot,
    PrimaryPushButton,
    PushButton,
    SubtitleLabel,
    TableWidget,
)

from algorithms.security.access_matrix import AccessMatrixSimulator
from algorithms.security.rbac import RBACSimulator
from styles import colors
from ui.components.stat_card import StatCard


class SecurityPage(QWidget):
    """Complete OS Protection & Security Simulation Interface."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("protection_security")
        self.matrix_sim = AccessMatrixSimulator()
        self.rbac_sim = RBACSimulator()
        self._init_ui()
        self._refresh_matrix_table()
        self._refresh_rbac_views()

    def _init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 24)
        root.setSpacing(16)

        # Header
        header = QVBoxLayout()
        header.setSpacing(4)
        title = SubtitleLabel("Protection & Security Simulation")
        title.setStyleSheet(f"font-size: 20px; font-weight: bold; color: {colors.TEXT};")
        subtitle = BodyLabel(
            "Explore OS protection mechanisms: Access Matrix, Access Control Lists (ACL), "
            "Capability Lists, and Role-Based Access Control (RBAC) with live access auditing."
        )
        subtitle.setStyleSheet(f"color: {colors.TEXT2};")
        header.addWidget(title)
        header.addWidget(subtitle)
        root.addLayout(header)

        # Top Stat cards
        stats_lay = QHBoxLayout()
        stats_lay.setSpacing(12)
        self.stat_domains = StatCard("PROTECTION DOMAINS", str(len(self.matrix_sim.domains)), "Active security contexts")
        self.stat_objects = StatCard("PROTECTED OBJECTS", str(len(self.matrix_sim.objects)), "Files & resources", color=colors.GOLDEN)
        self.stat_roles = StatCard("RBAC ROLES", str(len(self.rbac_sim.roles)), "Role definitions", color=colors.SUCCESS)
        self.stat_audits = StatCard("SECURITY AUDITS", "0", "Evaluated requests", color=colors.TEXT2)

        stats_lay.addWidget(self.stat_domains)
        stats_lay.addWidget(self.stat_objects)
        stats_lay.addWidget(self.stat_roles)
        stats_lay.addWidget(self.stat_audits)
        root.addLayout(stats_lay)

        # Pivot Navigation for security model views
        self.pivot = Pivot(self)
        self.pivot.addItem("matrix", "Access Control Matrix", lambda: self._switch_tab(0))
        self.pivot.addItem("acl_cap", "ACL & Capability Lists", lambda: self._switch_tab(1))
        self.pivot.addItem("rbac", "Role-Based Access Control (RBAC)", lambda: self._switch_tab(2))
        self.pivot.setCurrentItem("matrix")
        root.addWidget(self.pivot)

        # Stack container for views
        self.view_container = QVBoxLayout()
        self.view_container.setSpacing(12)

        # ── 1. Access Matrix View ─────────────────────────────────
        self.matrix_view_widget = CardWidget()
        self.matrix_view_widget.setStyleSheet(f"background: {colors.PANEL}; border: 1px solid {colors.LINE}; border-radius: 8px;")
        m_lay = QVBoxLayout(self.matrix_view_widget)
        m_lay.setContentsMargins(16, 14, 16, 16)
        m_lay.setSpacing(10)

        m_head = QHBoxLayout()
        m_title = BodyLabel("Access Control Matrix (Rows = Domains, Columns = Objects)")
        m_title.setStyleSheet(f"font-size: 13px; font-weight: bold; color: {colors.TEXT};")
        m_hint = BodyLabel("Double click or use buttons to edit rights: R (Read), W (Write), X (Execute), O (Owner)")
        m_hint.setStyleSheet(f"color: {colors.TEXT3}; font-size: 11px;")
        m_head.addWidget(m_title)
        m_head.addStretch()
        m_head.addWidget(m_hint)
        m_lay.addLayout(m_head)

        self.matrix_table = TableWidget()
        self.matrix_table.setStyleSheet(
            f"QTableWidget {{ background: {colors.INSET}; gridline-color: {colors.LINE}; border: none; font-family: 'Cascadia Mono'; font-size: 12px; }}"
            f"QHeaderView::section {{ background: {colors.PANEL}; color: {colors.TEXT2}; font-weight: bold; padding: 6px; border: 1px solid {colors.LINE}; }}"
        )
        self.matrix_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.matrix_table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.matrix_table.cellChanged.connect(self._on_matrix_cell_changed)
        m_lay.addWidget(self.matrix_table)

        self.view_container.addWidget(self.matrix_view_widget)

        # ── 2. ACL & Capability Lists View ────────────────────────
        self.acl_cap_widget = CardWidget()
        self.acl_cap_widget.setStyleSheet(f"background: {colors.PANEL}; border: 1px solid {colors.LINE}; border-radius: 8px;")
        ac_lay = QHBoxLayout(self.acl_cap_widget)
        ac_lay.setContentsMargins(16, 14, 16, 16)
        ac_lay.setSpacing(16)

        # Left: ACL Column Decomposition
        acl_box = QVBoxLayout()
        acl_title = BodyLabel("Access Control Lists (ACL) — Object Centric")
        acl_title.setStyleSheet(f"font-size: 13px; font-weight: bold; color: {colors.TEXT};")
        acl_box.addWidget(acl_title)

        acl_ctrl = QHBoxLayout()
        acl_ctrl.addWidget(BodyLabel("Select Object:"))
        self.combo_acl_obj = ComboBox()
        for obj in self.matrix_sim.objects:
            self.combo_acl_obj.addItem(obj)
        self.combo_acl_obj.currentTextChanged.connect(self._refresh_acl_list)
        acl_ctrl.addWidget(self.combo_acl_obj, 1)
        acl_box.addLayout(acl_ctrl)

        self.acl_list_widget = QListWidget()
        self.acl_list_widget.setStyleSheet(
            f"background: {colors.INSET}; color: {colors.TEXT}; border: 1px solid {colors.LINE}; border-radius: 4px; padding: 6px;"
        )
        acl_box.addWidget(self.acl_list_widget)
        ac_lay.addLayout(acl_box, 1)

        # Right: Capability Row Decomposition
        cap_box = QVBoxLayout()
        cap_title = BodyLabel("Capability Lists (C-Lists) — Domain Centric")
        cap_title.setStyleSheet(f"font-size: 13px; font-weight: bold; color: {colors.TEXT};")
        cap_box.addWidget(cap_title)

        cap_ctrl = QHBoxLayout()
        cap_ctrl.addWidget(BodyLabel("Select Domain:"))
        self.combo_cap_dom = ComboBox()
        for dom in self.matrix_sim.domains:
            self.combo_cap_dom.addItem(dom)
        self.combo_cap_dom.currentTextChanged.connect(self._refresh_cap_list)
        cap_ctrl.addWidget(self.combo_cap_dom, 1)
        cap_box.addLayout(cap_ctrl)

        self.cap_list_widget = QListWidget()
        self.cap_list_widget.setStyleSheet(
            f"background: {colors.INSET}; color: {colors.TEXT}; border: 1px solid {colors.LINE}; border-radius: 4px; padding: 6px;"
        )
        cap_box.addWidget(self.cap_list_widget)
        ac_lay.addLayout(cap_box, 1)

        self.acl_cap_widget.hide()
        self.view_container.addWidget(self.acl_cap_widget)

        # ── 3. RBAC View ──────────────────────────────────────────
        self.rbac_widget = CardWidget()
        self.rbac_widget.setStyleSheet(f"background: {colors.PANEL}; border: 1px solid {colors.LINE}; border-radius: 8px;")
        rb_lay = QHBoxLayout(self.rbac_widget)
        rb_lay.setContentsMargins(16, 14, 16, 16)
        rb_lay.setSpacing(16)

        # User -> Role assignments
        u_box = QVBoxLayout()
        u_title = BodyLabel("1. User-to-Role Assignment")
        u_title.setStyleSheet(f"font-size: 13px; font-weight: bold; color: {colors.TEXT};")
        u_box.addWidget(u_title)

        self.rbac_user_table = TableWidget()
        self.rbac_user_table.setColumnCount(2)
        self.rbac_user_table.setHorizontalHeaderLabels(["User", "Assigned Roles"])
        self.rbac_user_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.rbac_user_table.setStyleSheet(
            f"QTableWidget {{ background: {colors.INSET}; gridline-color: {colors.LINE}; border: none; }}"
            f"QHeaderView::section {{ background: {colors.PANEL}; color: {colors.TEXT2}; font-weight: bold; padding: 4px; border: 1px solid {colors.LINE}; }}"
        )
        u_box.addWidget(self.rbac_user_table)
        rb_lay.addLayout(u_box, 1)

        # Role -> Permission assignments
        r_box = QVBoxLayout()
        r_title = BodyLabel("2. Role-to-Permissions Policy")
        r_title.setStyleSheet(f"font-size: 13px; font-weight: bold; color: {colors.TEXT};")
        r_box.addWidget(r_title)

        self.rbac_perm_table = TableWidget()
        self.rbac_perm_table.setColumnCount(3)
        self.rbac_perm_table.setHorizontalHeaderLabels(["Role", "Target Resource", "Permissions"])
        self.rbac_perm_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.rbac_perm_table.setStyleSheet(
            f"QTableWidget {{ background: {colors.INSET}; gridline-color: {colors.LINE}; border: none; }}"
            f"QHeaderView::section {{ background: {colors.PANEL}; color: {colors.TEXT2}; font-weight: bold; padding: 4px; border: 1px solid {colors.LINE}; }}"
        )
        r_box.addWidget(self.rbac_perm_table)
        rb_lay.addLayout(r_box, 2)

        self.rbac_widget.hide()
        self.view_container.addWidget(self.rbac_widget)

        root.addLayout(self.view_container)

        # ── Bottom: Live Security Verification Tester & Audit Trail ───
        audit_card = CardWidget()
        audit_card.setStyleSheet(f"background: {colors.PANEL}; border: 1px solid {colors.LINE}; border-radius: 8px;")
        audit_lay = QVBoxLayout(audit_card)
        audit_lay.setContentsMargins(16, 14, 16, 16)
        audit_lay.setSpacing(12)

        a_title = BodyLabel("Live Access Request Verification & Audit Engine")
        a_title.setStyleSheet(f"font-size: 13px; font-weight: bold; color: {colors.TEXT};")
        audit_lay.addWidget(a_title)

        ctrl_row = QHBoxLayout()
        ctrl_row.setSpacing(10)

        # Model to test
        ctrl_row.addWidget(BodyLabel("Model:"))
        self.combo_eval_model = ComboBox()
        self.combo_eval_model.addItems(["Access Matrix", "ACL", "Capability List", "RBAC"])
        self.combo_eval_model.currentTextChanged.connect(self._on_eval_model_changed)
        ctrl_row.addWidget(self.combo_eval_model)

        # Subject
        self.lbl_subj = BodyLabel("Domain:")
        ctrl_row.addWidget(self.lbl_subj)
        self.combo_subj = ComboBox()
        for dom in self.matrix_sim.domains:
            self.combo_subj.addItem(dom)
        ctrl_row.addWidget(self.combo_subj)

        # Target Resource
        ctrl_row.addWidget(BodyLabel("Resource:"))
        self.combo_obj = ComboBox()
        for o in self.matrix_sim.objects:
            self.combo_obj.addItem(o)
        ctrl_row.addWidget(self.combo_obj)

        # Operation
        ctrl_row.addWidget(BodyLabel("Operation:"))
        self.combo_op = ComboBox()
        self.combo_op.addItems(["Read", "Write", "Execute"])
        ctrl_row.addWidget(self.combo_op)

        # Evaluate button
        self.btn_eval = PrimaryPushButton("Audit & Verify Access")
        self.btn_eval.clicked.connect(self._on_evaluate_access)
        ctrl_row.addWidget(self.btn_eval)
        ctrl_row.addStretch()

        audit_lay.addLayout(ctrl_row)

        # Audit verdict & step logs
        res_row = QHBoxLayout()
        res_row.setSpacing(14)

        self.verdict_box = QFrame()
        self.verdict_box.setFixedWidth(220)
        self.verdict_box.setStyleSheet(
            f"background: {colors.INSET}; border: 1px solid {colors.LINE}; border-radius: 6px;"
        )
        vbox_in = QVBoxLayout(self.verdict_box)
        vbox_in.setAlignment(Qt.AlignCenter)
        self.lbl_verdict_badge = QLabel("WAITING")
        self.lbl_verdict_badge.setStyleSheet(
            f"font-size: 16px; font-weight: bold; color: {colors.TEXT2};"
        )
        self.lbl_verdict_detail = QLabel("Submit request to audit")
        self.lbl_verdict_detail.setStyleSheet(f"font-size: 11px; color: {colors.TEXT3};")
        vbox_in.addWidget(self.lbl_verdict_badge, 0, Qt.AlignCenter)
        vbox_in.addWidget(self.lbl_verdict_detail, 0, Qt.AlignCenter)
        res_row.addWidget(self.verdict_box)

        # Audit steps trace
        self.audit_trace_list = QListWidget()
        self.audit_trace_list.setFixedHeight(110)
        self.audit_trace_list.setStyleSheet(
            f"background: {colors.INSET}; color: {colors.TEXT}; border: 1px solid {colors.LINE}; border-radius: 6px; font-family: 'Cascadia Mono'; font-size: 11px;"
        )
        res_row.addWidget(self.audit_trace_list, 1)

        audit_lay.addLayout(res_row)
        root.addWidget(audit_card)

        self._audit_count = 0
        self._refresh_acl_list()
        self._refresh_cap_list()

    def _switch_tab(self, idx: int):
        self.matrix_view_widget.setVisible(idx == 0)
        self.acl_cap_widget.setVisible(idx == 1)
        self.rbac_widget.setVisible(idx == 2)

    def _on_eval_model_changed(self, model: str):
        self.combo_subj.clear()
        if model == "RBAC":
            self.lbl_subj.setText("User:")
            for u in self.rbac_sim.users:
                self.combo_subj.addItem(u)
        else:
            self.lbl_subj.setText("Domain:")
            for d in self.matrix_sim.domains:
                self.combo_subj.addItem(d)

    def _refresh_matrix_table(self):
        self.matrix_table.blockSignals(True)
        self.matrix_table.setColumnCount(len(self.matrix_sim.objects))
        self.matrix_table.setHorizontalHeaderLabels(self.matrix_sim.objects)
        self.matrix_table.setRowCount(len(self.matrix_sim.domains))
        self.matrix_table.setVerticalHeaderLabels(self.matrix_sim.domains)

        for r, dom in enumerate(self.matrix_sim.domains):
            for c, obj in enumerate(self.matrix_sim.objects):
                rights = self.matrix_sim.get_rights(dom, obj)
                text = " ".join(sorted(list(rights))) if rights else "-"
                item = QTableWidgetItem(text)
                item.setTextAlignment(Qt.AlignCenter)
                if rights:
                    item.setForeground(QColor(colors.GOLDEN))
                else:
                    item.setForeground(QColor(colors.TEXT3))
                self.matrix_table.setItem(r, c, item)

        self.matrix_table.blockSignals(False)

    def _on_matrix_cell_changed(self, row: int, col: int):
        dom = self.matrix_sim.domains[row]
        obj = self.matrix_sim.objects[col]
        item = self.matrix_table.item(row, col)
        raw_text = item.text().upper().replace(",", " ").replace("-", "")
        rights = set(raw_text.split())
        self.matrix_sim.set_rights(dom, obj, rights)
        self._refresh_matrix_table()
        self._refresh_acl_list()
        self._refresh_cap_list()

    def _refresh_acl_list(self):
        self.acl_list_widget.clear()
        obj = self.combo_acl_obj.currentText()
        if not obj:
            return
        acl = self.matrix_sim.get_acl_for_object(obj)
        if not acl:
            item = QListWidgetItem("No permissions granted (Default Deny)")
            item.setForeground(QColor(colors.TEXT3))
            self.acl_list_widget.addItem(item)
            return

        for dom, rights in acl:
            item_text = f"  [{dom}]  ──>  Permissions: {', '.join(sorted(list(rights)))}"
            item = QListWidgetItem(item_text)
            item.setForeground(QColor(colors.GOLDEN))
            self.acl_list_widget.addItem(item)

    def _refresh_cap_list(self):
        self.cap_list_widget.clear()
        dom = self.combo_cap_dom.currentText()
        if not dom:
            return
        clist = self.matrix_sim.get_capability_list_for_domain(dom)
        if not clist:
            item = QListWidgetItem("No capability tickets held (Default Deny)")
            item.setForeground(QColor(colors.TEXT3))
            self.cap_list_widget.addItem(item)
            return

        for obj, rights in clist:
            item_text = f"  Ticket: {obj}  ──>  Rights: {', '.join(sorted(list(rights)))}"
            item = QListWidgetItem(item_text)
            item.setForeground(QColor(colors.SUCCESS))
            self.cap_list_widget.addItem(item)

    def _refresh_rbac_views(self):
        # Users
        self.rbac_user_table.setRowCount(0)
        for r, u in enumerate(self.rbac_sim.users):
            self.rbac_user_table.insertRow(r)
            self.rbac_user_table.setItem(r, 0, QTableWidgetItem(u))
            roles = self.rbac_sim.get_user_roles(u)
            item_roles = QTableWidgetItem(", ".join(sorted(list(roles))))
            item_roles.setForeground(QColor(colors.GOLDEN))
            self.rbac_user_table.setItem(r, 1, item_roles)

        # Roles
        self.rbac_perm_table.setRowCount(0)
        row = 0
        for (role, obj), perms in self.rbac_sim.role_permissions.items():
            self.rbac_perm_table.insertRow(row)
            self.rbac_perm_table.setItem(row, 0, QTableWidgetItem(role))
            self.rbac_perm_table.setItem(row, 1, QTableWidgetItem(obj))
            item_p = QTableWidgetItem(", ".join(sorted(list(perms))))
            item_p.setForeground(QColor(colors.SUCCESS))
            self.rbac_perm_table.setItem(row, 2, item_p)
            row += 1

    def _on_evaluate_access(self):
        model = self.combo_eval_model.currentText()
        subj = self.combo_subj.currentText()
        obj = self.combo_obj.currentText()
        op = self.combo_op.currentText()

        if not subj or not obj:
            return

        if model == "RBAC":
            res = self.rbac_sim.check_access(subj, obj, op)
        else:
            res = self.matrix_sim.check_access(subj, obj, op, model_type=model)

        self._audit_count += 1
        self.stat_audits.set_value(str(self._audit_count))

        # Update verdict display
        if res.granted:
            self.lbl_verdict_badge.setText("ACCESS GRANTED")
            self.lbl_verdict_badge.setStyleSheet(f"font-size: 15px; font-weight: bold; color: {colors.SUCCESS};")
            self.lbl_verdict_detail.setText(f"Authorized: {subj} -> {op} on {obj}")
            self.verdict_box.setStyleSheet(f"background: {colors.SUCCESS_DIM}; border: 1px solid {colors.SUCCESS}; border-radius: 6px;")
            InfoBar.success("Access Granted", f"Request authorized under {model} policy.", parent=self, position=InfoBarPosition.TOP)
        else:
            self.lbl_verdict_badge.setText("ACCESS DENIED")
            self.lbl_verdict_badge.setStyleSheet(f"font-size: 15px; font-weight: bold; color: {colors.ERROR};")
            self.lbl_verdict_detail.setText(f"Missing permissions for {op}")
            self.verdict_box.setStyleSheet(f"background: {colors.ERROR_DIM}; border: 1px solid {colors.ERROR}; border-radius: 6px;")
            InfoBar.error("Access Denied", f"Request forbidden under {model} policy.", parent=self, position=InfoBarPosition.TOP)

        # Update trace list
        self.audit_trace_list.clear()
        for step in res.audit_trail:
            self.audit_trace_list.addItem(step)
