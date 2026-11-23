"""File System Simulation Page:
Simulates Contiguous, Linked, and Indexed block allocation,
interactive disk cluster map, directory table, free space bit vector, and defragmentation.
"""
from __future__ import annotations

import math
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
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
    PrimaryPushButton,
    PushButton,
    SubtitleLabel,
    TableWidget,
)

from algorithms.file_system.allocation import FileSystemSimulator
from styles import colors
from ui.components.scroll_page import make_scrollable
from ui.components.spin_box import SpinBox
from ui.components.stat_card import StatCard


class DiskBlockGridWidget(QWidget):
    """Interactive visual representation of disk clusters / blocks."""

    block_clicked = Signal(int)

    def __init__(self, simulator: FileSystemSimulator, parent=None):
        super().__init__(parent)
        self.sim = simulator
        self.selected_block: int | None = None
        self.setMinimumHeight(240)
        self.setCursor(Qt.PointingHandCursor)

    def set_simulator(self, sim: FileSystemSimulator):
        self.sim = sim
        self.selected_block = None
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            idx = self._pos_to_block_index(event.position().x(), event.position().y())
            if idx is not None and 0 <= idx < self.sim.total_blocks:
                self.selected_block = idx
                self.block_clicked.emit(idx)
                self.update()
        super().mousePressEvent(event)

    def _pos_to_block_index(self, x: float, y: float) -> int | None:
        cols = 16
        rows = math.ceil(self.sim.total_blocks / cols)
        pad = 8
        gap = 6
        avail_w = self.width() - 2 * pad
        avail_h = self.height() - 2 * pad
        block_w = (avail_w - (cols - 1) * gap) / cols
        block_h = (avail_h - (rows - 1) * gap) / rows

        if x < pad or y < pad:
            return None
        col = int((x - pad) / (block_w + gap))
        row = int((y - pad) / (block_h + gap))
        if 0 <= col < cols and 0 <= row < rows:
            idx = row * cols + col
            return idx if idx < self.sim.total_blocks else None
        return None

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        # Panel canvas
        p.fillRect(self.rect(), QColor(colors.PANEL))

        cols = 16
        rows = math.ceil(self.sim.total_blocks / cols)
        pad = 10
        gap = 6
        avail_w = self.width() - 2 * pad
        avail_h = self.height() - 2 * pad
        block_w = max(18.0, (avail_w - (cols - 1) * gap) / cols)
        block_h = max(18.0, (avail_h - (rows - 1) * gap) / rows)

        snapshot = self.sim.get_disk_blocks_snapshot()
        font_num = QFont("Cascadia Mono", 8)
        font_label = QFont("Segoe UI", 7, QFont.Bold)

        for i, blk in enumerate(snapshot):
            r = i // cols
            c = i % cols
            bx = pad + c * (block_w + gap)
            by = pad + r * (block_h + gap)
            rect = QRectF(bx, by, block_w, block_h)

            is_sel = (i == self.selected_block)

            if blk.file_name is None:
                # Free block
                p.setPen(QPen(QColor(colors.LINE), 1))
                p.setBrush(QColor(colors.INSET))
                p.drawRoundedRect(rect, 4, 4)

                p.setPen(QColor(colors.TEXT3))
                p.setFont(font_num)
                p.drawText(rect, Qt.AlignCenter, str(i))
            else:
                # Allocated block
                base_color = QColor(blk.color or colors.GOLDEN)
                border_color = QColor(colors.TEXT) if is_sel else base_color

                p.setPen(QPen(border_color, 2 if is_sel else 1))
                fill_color = QColor(base_color)
                fill_color.setAlpha(180 if not is_sel else 240)
                p.setBrush(fill_color)
                p.drawRoundedRect(rect, 4, 4)

                # Text / badge
                p.setPen(QColor("#FFFFFF"))
                p.setFont(font_num)
                if blk.is_index_block:
                    p.drawText(QRectF(bx, by + 1, block_w, block_h * 0.5), Qt.AlignCenter, f"{i} [IDX]")
                else:
                    p.drawText(QRectF(bx, by + 1, block_w, block_h * 0.5), Qt.AlignCenter, str(i))

                p.setFont(font_label)
                # Short name
                short = blk.file_name[:4]
                p.drawText(QRectF(bx, by + block_h * 0.45, block_w, block_h * 0.5), Qt.AlignCenter, short)


class FileSystemPage(QWidget):
    """Complete File System Simulation Interface."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("file_system")
        self.sim = FileSystemSimulator(total_blocks=64)
        self._init_ui()
        self._load_sample_data()

    def _init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 24)
        root.setSpacing(16)

        # Header
        header = QVBoxLayout()
        header.setSpacing(4)
        title = SubtitleLabel("File System & Allocation Simulation")
        title.setStyleSheet(f"font-size: 20px; font-weight: bold; color: {colors.TEXT};")
        subtitle = BodyLabel(
            "Simulates Contiguous, Linked, and Indexed block allocation, directory tracking, "
            "free-space bitmap management, and external fragmentation defragmentation."
        )
        subtitle.setStyleSheet(f"color: {colors.TEXT2};")
        header.addWidget(title)
        header.addWidget(subtitle)
        root.addLayout(header)

        # Metrics row
        self.stats_layout = QHBoxLayout()
        self.stats_layout.setSpacing(12)
        self.stat_total = StatCard("TOTAL BLOCKS", "64", "Capacity")
        self.stat_allocated = StatCard("ALLOCATED", "0", "0% in use", color=colors.GOLDEN)
        self.stat_free = StatCard("FREE BLOCKS", "64", "Available", color=colors.SUCCESS)
        self.stat_frag = StatCard("EXT. FRAGMENTATION", "0.0%", "Compaction target", color=colors.ERROR)

        self.stats_layout.addWidget(self.stat_total)
        self.stats_layout.addWidget(self.stat_allocated)
        self.stats_layout.addWidget(self.stat_free)
        self.stats_layout.addWidget(self.stat_frag)
        root.addLayout(self.stats_layout)

        # Main interactive disk cluster visualizer card
        cluster_card = CardWidget()
        cluster_card.setStyleSheet(f"background: {colors.PANEL}; border: 1px solid {colors.LINE}; border-radius: 8px;")
        cluster_lay = QVBoxLayout(cluster_card)
        cluster_lay.setContentsMargins(16, 14, 16, 16)
        cluster_lay.setSpacing(10)

        card_title = BodyLabel("Disk Block Cluster Map (64 Blocks)")
        card_title.setStyleSheet(f"font-size: 13px; font-weight: bold; color: {colors.TEXT};")
        cluster_lay.addWidget(card_title)

        self.grid_visualizer = DiskBlockGridWidget(self.sim)
        self.grid_visualizer.block_clicked.connect(self._on_block_clicked)
        cluster_lay.addWidget(self.grid_visualizer)

        # Block inspector detail bar
        self.block_info_lbl = BodyLabel("Click any block above to inspect logical mapping & pointers.")
        self.block_info_lbl.setStyleSheet(
            f"background: {colors.INSET}; color: {colors.TEXT2}; padding: 6px 12px; border-radius: 4px;"
        )
        cluster_lay.addWidget(self.block_info_lbl)

        # Free space bitmap representation
        bitmap_box = QHBoxLayout()
        bitmap_box.setSpacing(8)
        lbl_bm = BodyLabel("Free Space Bitmap (0=Free, 1=Allocated):")
        lbl_bm.setStyleSheet(f"font-size: 11px; color: {colors.TEXT3}; font-weight: bold;")
        self.bitmap_display = LineEdit()
        self.bitmap_display.setReadOnly(True)
        self.bitmap_display.setStyleSheet(
            f"background: {colors.INSET}; color: {colors.GOLDEN}; font-family: 'Cascadia Mono'; font-size: 11px;"
        )
        bitmap_box.addWidget(lbl_bm)
        bitmap_box.addWidget(self.bitmap_display, 1)
        cluster_lay.addLayout(bitmap_box)

        root.addWidget(cluster_card)

        # Middle controls row (File creation & tools)
        ctrl_card = CardWidget()
        ctrl_card.setStyleSheet(f"background: {colors.PANEL}; border: 1px solid {colors.LINE}; border-radius: 8px;")
        ctrl_lay = QHBoxLayout(ctrl_card)
        ctrl_lay.setContentsMargins(16, 12, 16, 12)
        ctrl_lay.setSpacing(12)

        # File Name
        lbl_name = BodyLabel("File Name:")
        lbl_name.setStyleSheet(f"color: {colors.TEXT};")
        self.input_name = LineEdit()
        self.input_name.setPlaceholderText("e.g. document.pdf")
        self.input_name.setText("app.exe")
        self.input_name.setFixedWidth(130)

        # Size
        lbl_size = BodyLabel("Size (Blocks):")
        lbl_size.setStyleSheet(f"color: {colors.TEXT};")
        self.spin_size = SpinBox()
        self.spin_size.setRange(1, 32)
        self.spin_size.setValue(4)
        self.spin_size.setFixedWidth(80)

        # Method
        lbl_method = BodyLabel("Allocation Method:")
        lbl_method.setStyleSheet(f"color: {colors.TEXT};")
        self.combo_method = ComboBox()
        self.combo_method.addItems(["Contiguous", "Linked", "Indexed"])
        self.combo_method.setFixedWidth(130)

        # Buttons
        self.btn_allocate = PrimaryPushButton("Allocate File")
        self.btn_allocate.clicked.connect(self._on_allocate)

        self.btn_defrag = PushButton("Defragment")
        self.btn_defrag.clicked.connect(self._on_defragment)

        self.btn_preset = PushButton("Load Scenario")
        self.btn_preset.clicked.connect(self._load_sample_data)

        self.btn_clear = PushButton("Format Disk")
        self.btn_clear.clicked.connect(self._on_clear_disk)

        ctrl_lay.addWidget(lbl_name)
        ctrl_lay.addWidget(self.input_name)
        ctrl_lay.addWidget(lbl_size)
        ctrl_lay.addWidget(self.spin_size)
        ctrl_lay.addWidget(lbl_method)
        ctrl_lay.addWidget(self.combo_method)
        ctrl_lay.addWidget(self.btn_allocate)
        ctrl_lay.addSpacing(10)
        ctrl_lay.addWidget(self.btn_defrag)
        ctrl_lay.addWidget(self.btn_preset)
        ctrl_lay.addWidget(self.btn_clear)
        ctrl_lay.addStretch()

        root.addWidget(ctrl_card)

        # Bottom section: File Directory Table & Event Log
        tables_lay = QHBoxLayout()
        tables_lay.setSpacing(16)

        # File Directory Table Card
        dir_card = CardWidget()
        dir_card.setStyleSheet(f"background: {colors.PANEL}; border: 1px solid {colors.LINE}; border-radius: 8px;")
        dir_vbox = QVBoxLayout(dir_card)
        dir_vbox.setContentsMargins(14, 12, 14, 12)
        dir_vbox.setSpacing(8)

        dir_title = BodyLabel("File Directory Structure")
        dir_title.setStyleSheet(f"font-size: 13px; font-weight: bold; color: {colors.TEXT};")
        dir_vbox.addWidget(dir_title)

        self.dir_table = TableWidget()
        self.dir_table.setColumnCount(6)
        self.dir_table.setHorizontalHeaderLabels(["Name", "Size", "Method", "Start/Idx", "Blocks", "Action"])
        self.dir_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.dir_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.dir_table.setStyleSheet(
            f"QTableWidget {{ background: {colors.INSET}; gridline-color: {colors.LINE}; border: none; }}"
            f"QHeaderView::section {{ background: {colors.PANEL}; color: {colors.TEXT2}; font-weight: bold; padding: 4px; border: 1px solid {colors.LINE}; }}"
        )
        dir_vbox.addWidget(self.dir_table)
        tables_lay.addWidget(dir_card, 3)

        # Activity Log Card
        log_card = CardWidget()
        log_card.setStyleSheet(f"background: {colors.PANEL}; border: 1px solid {colors.LINE}; border-radius: 8px;")
        log_vbox = QVBoxLayout(log_card)
        log_vbox.setContentsMargins(14, 12, 14, 12)
        log_vbox.setSpacing(8)

        log_title = BodyLabel("Allocation & File System Activity Log")
        log_title.setStyleSheet(f"font-size: 13px; font-weight: bold; color: {colors.TEXT};")
        log_vbox.addWidget(log_title)

        self.log_table = TableWidget()
        self.log_table.setColumnCount(3)
        self.log_table.setHorizontalHeaderLabels(["Action", "File", "Details"])
        self.log_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.log_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.log_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.log_table.setStyleSheet(
            f"QTableWidget {{ background: {colors.INSET}; gridline-color: {colors.LINE}; border: none; }}"
            f"QHeaderView::section {{ background: {colors.PANEL}; color: {colors.TEXT2}; font-weight: bold; padding: 4px; border: 1px solid {colors.LINE}; }}"
        )
        log_vbox.addWidget(self.log_table)
        tables_lay.addWidget(log_card, 2)

        root.addLayout(tables_lay)

        self._refresh_all_views()

    def _load_sample_data(self):
        """Loads a realistic OS file layout with contiguous, linked, and indexed files."""
        self.sim = FileSystemSimulator(total_blocks=64)
        try:
            # 1. Contiguous kernel image
            self.sim.allocate("vmlinuz", 6, "Contiguous")
            # 2. Linked swap file
            self.sim.allocate("swap.sys", 8, "Linked")
            # 3. Contiguous user file
            self.sim.allocate("code.py", 4, "Contiguous")
            # 4. Indexed database file
            self.sim.allocate("users.db", 5, "Indexed")
            # 5. Delete code.py to create intentional hole demonstrating external fragmentation
            self.sim.delete_file("code.py")
            # 6. Another linked file
            self.sim.allocate("log.txt", 4, "Linked")
        except Exception:
            pass
        self._refresh_all_views()

    def _on_allocate(self):
        name = self.input_name.text().strip()
        size = self.spin_size.value()
        method = self.combo_method.currentText()

        if not name:
            InfoBar.warning("Input Error", "Please provide a valid file name.", parent=self, position=InfoBarPosition.TOP)
            return

        try:
            self.sim.allocate(name, size, method)
            InfoBar.success("File Allocated", f"Successfully allocated '{name}' ({size} blocks) via {method}.", parent=self, position=InfoBarPosition.TOP)
            # auto-increment name
            self.input_name.setText(f"file_{len(self.sim.files) + 1}.dat")
        except Exception as e:
            InfoBar.error("Allocation Failed", str(e), parent=self, position=InfoBarPosition.TOP)

        self._refresh_all_views()

    def _on_delete_file(self, name: str):
        try:
            self.sim.delete_file(name)
            InfoBar.success("File Deleted", f"File '{name}' removed and blocks reclaimed.", parent=self, position=InfoBarPosition.TOP)
        except Exception as e:
            InfoBar.error("Delete Error", str(e), parent=self, position=InfoBarPosition.TOP)
        self._refresh_all_views()

    def _on_defragment(self):
        try:
            step = self.sim.defragment()
            InfoBar.success("Disk Defragmented", step.details, parent=self, position=InfoBarPosition.TOP)
        except Exception as e:
            InfoBar.error("Defragment Error", str(e), parent=self, position=InfoBarPosition.TOP)
        self._refresh_all_views()

    def _on_clear_disk(self):
        self.sim = FileSystemSimulator(total_blocks=64)
        InfoBar.info("Disk Formatted", "All blocks formatted and reclaimed.", parent=self, position=InfoBarPosition.TOP)
        self._refresh_all_views()

    def _on_block_clicked(self, block_id: int):
        snapshot = self.sim.get_disk_blocks_snapshot()
        if 0 <= block_id < len(snapshot):
            blk = snapshot[block_id]
            if blk.file_name is None:
                self.block_info_lbl.setText(f"Block #{block_id}: [FREE / UNALLOCATED] Status: Available for allocation.")
            else:
                meta = self.sim.files.get(blk.file_name)
                method = meta.method if meta else "Unknown"
                if blk.is_index_block:
                    pointers = meta.blocks[1:] if meta else ()
                    self.block_info_lbl.setText(
                        f"Block #{block_id}: [INDEX BLOCK] File: '{blk.file_name}' ({method}) | "
                        f"Contains pointers to Data Blocks: {list(pointers)}"
                    )
                elif method == "Linked":
                    nxt_str = f"Block #{blk.next_block}" if blk.next_block is not None else "EOF (End-Of-File)"
                    self.block_info_lbl.setText(
                        f"Block #{block_id}: [DATA BLOCK] File: '{blk.file_name}' (Linked) | Next Block Pointer -> {nxt_str}"
                    )
                else:
                    self.block_info_lbl.setText(
                        f"Block #{block_id}: [DATA BLOCK] File: '{blk.file_name}' ({method}) | Total Size: {meta.size if meta else '?'} blocks."
                    )

    def _refresh_all_views(self):
        self.grid_visualizer.set_simulator(self.sim)

        # Update stats
        metrics = self.sim.get_fragmentation_metrics()
        self.stat_total.set_value(str(metrics["total_blocks"]))
        alloc_pct = round((metrics["allocated_blocks"] / metrics["total_blocks"]) * 100)
        self.stat_allocated.set_value(f"{metrics['allocated_blocks']}")
        self.stat_allocated.set_subtext(f"{alloc_pct}% in use")
        self.stat_free.set_value(f"{metrics['free_blocks']}")
        self.stat_free.set_subtext(f"{metrics['free_holes_count']} free chunks")
        self.stat_frag.set_value(f"{metrics['external_fragmentation_pct']}%")
        self.stat_frag.set_subtext(f"Largest hole: {metrics['largest_hole']} blks")

        # Update bitmap string
        bitmap_bits = "".join(str(b) for b in self.sim.get_bitmap())
        # format in 8-bit bytes
        chunks = [bitmap_bits[i:i+8] for i in range(0, len(bitmap_bits), 8)]
        self.bitmap_display.setText(" ".join(chunks))

        # Update directory table
        self.dir_table.setRowCount(0)
        for row, (name, meta) in enumerate(self.sim.files.items()):
            self.dir_table.insertRow(row)

            # Name with color badge
            item_name = QTableWidgetItem(name)
            item_name.setForeground(QColor(meta.color))
            self.dir_table.setItem(row, 0, item_name)

            self.dir_table.setItem(row, 1, QTableWidgetItem(f"{meta.size} blk"))
            self.dir_table.setItem(row, 2, QTableWidgetItem(meta.method))

            start_idx = str(meta.index_block) if meta.method == "Indexed" else str(meta.start_block)
            self.dir_table.setItem(row, 3, QTableWidgetItem(start_idx))

            blks_str = ", ".join(map(str, meta.blocks))
            self.dir_table.setItem(row, 4, QTableWidgetItem(blks_str))

            # Delete button
            btn_del = PushButton("Delete")
            btn_del.setFixedSize(60, 26)
            btn_del.clicked.connect(lambda _, n=name: self._on_delete_file(n))
            self.dir_table.setCellWidget(row, 5, btn_del)

        # Update activity log
        self.log_table.setRowCount(0)
        for row, step in enumerate(reversed(self.sim.history[-20:])):
            self.log_table.insertRow(row)
            act_item = QTableWidgetItem(step.action)
            if step.action == "ALLOCATE":
                act_item.setForeground(QColor(colors.SUCCESS))
            elif step.action == "DELETE":
                act_item.setForeground(QColor(colors.ERROR))
            else:
                act_item.setForeground(QColor(colors.GOLDEN))
            self.log_table.setItem(row, 0, act_item)
            self.log_table.setItem(row, 1, QTableWidgetItem(step.file_name))
            self.log_table.setItem(row, 2, QTableWidgetItem(step.details))
