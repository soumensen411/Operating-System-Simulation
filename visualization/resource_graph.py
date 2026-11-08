"""Process/resource graph supporting both Single-Instance and Multi-Instance Resource Allocation Graphs (RAG).

Textbook standard specification:
- Process: Drawn as a Circle.
- Resource Type: Drawn as a Rectangle containing instance dots (● for allocated, ○ for available).
- Assignment Edge (Holding): Originates from an allocated instance dot inside the Resource rectangle and points to the Process circle.
- Request Edge (Waiting): Originates from the Process circle border and points to the Resource rectangle border.
"""
from __future__ import annotations
import math
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QWidget
from styles import colors

P_RADIUS = 26.0      # Process circle radius (52px diameter)
R_WIDTH = 90.0       # Resource rectangle width (accommodates multiple instance dots)
R_HEIGHT = 48.0      # Resource rectangle height
DOT_RADIUS = 4.2     # Instance dot radius


def rect_intersection(center: QPointF, half_w: float, half_h: float, target: QPointF) -> QPointF:
    """Calculate the boundary intersection point of a rectangle centered at `center` with a ray towards `target`."""
    dx = target.x() - center.x()
    dy = target.y() - center.y()
    if dx == 0 and dy == 0:
        return center
    scale_x = half_w / abs(dx) if dx != 0 else float("inf")
    scale_y = half_h / abs(dy) if dy != 0 else float("inf")
    scale = min(scale_x, scale_y)
    return QPointF(center.x() + dx * scale, center.y() + dy * scale)


def draw_arrow_head(p: QPainter, tip: QPointF, ux: float, uy: float, color: str, size: float = 11.0):
    perp_x, perp_y = -uy, ux
    p1 = tip
    p2 = QPointF(tip.x() - ux * size + perp_x * (size * 0.45), tip.y() - uy * size + perp_y * (size * 0.45))
    p3 = QPointF(tip.x() - ux * size - perp_x * (size * 0.45), tip.y() - uy * size - perp_y * (size * 0.45))
    poly = QPolygonF([p1, p2, p3])
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    p.drawPolygon(poly)


def compute_instance_dot_positions(center: QPointF, rw: float, rh: float, total: int) -> list[QPointF]:
    """Calculate positions of all instance dots inside a resource rectangle."""
    if total <= 1:
        return [center]
    if total <= 5:
        # Single horizontal row centered vertically
        spacing = min(15.0, (rw - 20) / total)
        start_x = center.x() - (total - 1) * spacing / 2
        return [QPointF(start_x + k * spacing, center.y()) for k in range(total)]

    # 2 rows for 6-12 instances
    cols = min(6, (total + 1) // 2)
    spacing_x = min(13.0, (rw - 18) / cols)
    spacing_y = 13.0
    start_x = center.x() - (cols - 1) * spacing_x / 2
    dots = []
    for k in range(total):
        r = k // cols
        c = k % cols
        dots.append(QPointF(start_x + c * spacing_x, center.y() - spacing_y / 2 + r * spacing_y))
    return dots


class ResourceGraph(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(400)
        self._alloc: list[list[int]] = []
        self._need: list[list[int]] = []
        self._avail: list[int] = []
        self._hi = -1
        self._finished: tuple[bool, ...] = ()
        self._status: str | None = None
        self._mode: str | None = None

    def set_state(self, alloc: list[list[int]], need: list[list[int]], avail: list[int] | None = None) -> None:
        self._alloc = alloc
        self._need = need
        self._avail = list(avail) if avail else []
        n = len(alloc)
        m = len(alloc[0]) if alloc else 0
        self.setMinimumHeight(max(400, 60 + max(n, m) * 54))
        self.update()

    def set_highlight(self, process: int, finished: tuple[bool, ...] = ()) -> None:
        self._hi = process
        self._finished = finished
        self.update()

    def set_status(self, status: str | None) -> None:
        """Set state: 'safe', 'deadlock' or None."""
        self._status = status
        self.update()

    def set_mode(self, mode: str | None) -> None:
        """Set 'single', 'multi' or None."""
        self._mode = mode
        self.update()

    def _has_cycle(self) -> bool:
        """Simple cycle check for 2x2 deadlock demonstration."""
        if len(self._alloc) == 2 and len(self._alloc[0]) == 2:
            a = self._alloc
            nd = self._need
            c1 = (a[0][0] > 0 and nd[0][1] > 0 and a[1][1] > 0 and nd[1][0] > 0)
            c2 = (a[0][1] > 0 and nd[0][0] > 0 and a[1][0] > 0 and nd[1][1] > 0)
            return c1 or c2
        return False

    def _get_resource_totals(self) -> list[int]:
        n = len(self._alloc)
        m = len(self._alloc[0]) if self._alloc else 0
        totals = []
        for j in range(m):
            allocated = sum(self._alloc[i][j] for i in range(n))
            free = self._avail[j] if (self._avail and j < len(self._avail)) else 0
            totals.append(max(1, allocated + free))
        return totals

    def _draw_edge_label(self, p: QPainter, start: QPointF, end: QPointF, text: str,
                         border_color: str, fraction: float = 0.5):
        lx = start.x() + (end.x() - start.x()) * fraction
        ly = start.y() + (end.y() - start.y()) * fraction

        fm = p.fontMetrics()
        tw = fm.horizontalAdvance(text) + 16
        th = fm.height() + 6
        box = QRectF(lx - tw / 2, ly - th / 2, tw, th)

        p.setPen(QPen(QColor(border_color), 1.2))
        p.setBrush(QColor(colors.BG2))
        p.drawRoundedRect(box, 5, 5)

        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(QColor(colors.TEXT))
        p.drawText(box, Qt.AlignCenter, text)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        from PySide6.QtGui import QLinearGradient
        bg = QLinearGradient(0, 0, self.width(), self.height())
        bg.setColorAt(0, QColor(colors.BG2))
        bg.setColorAt(1, QColor(colors.BG))
        p.fillRect(self.rect(), bg)

        n = len(self._alloc)
        m = len(self._alloc[0]) if self._alloc else 0
        if not n or not m:
            p.setPen(QColor(colors.TEXT2))
            p.setFont(QFont("Segoe UI", 10))
            p.drawText(self.rect(), Qt.AlignCenter, "No graph data available")
            return

        cx = self.width() / 2
        cy = (self.height() - 50) / 2 + 10
        rx = min(self.width() * 0.36, 320)
        ry = min(self.height() * 0.32, 140)

        # 1. Compute Node Positions
        if n == 2 and m == 2:
            # Classic diamond layout
            pp = [QPointF(cx - rx, cy), QPointF(cx + rx, cy)]
            rp = [QPointF(cx, cy - ry), QPointF(cx, cy + ry)]
        else:
            # Semicircular balanced bipartite layout: Resources on top arc, Processes on bottom arc
            if m == 1:
                rp = [QPointF(cx, cy - ry)]
            else:
                rp = [QPointF(cx + rx * math.cos(-math.pi + (j + 1) * math.pi / (m + 1)),
                              cy + ry * math.sin(-math.pi + (j + 1) * math.pi / (m + 1)))
                      for j in range(m)]

            if n == 1:
                pp = [QPointF(cx, cy + ry)]
            else:
                pp = [QPointF(cx + rx * math.cos(math.pi - (i + 1) * math.pi / (n + 1)),
                              cy + ry * math.sin(math.pi - (i + 1) * math.pi / (n + 1)))
                      for i in range(n)]

        p_names = [f"P{i+1}" if (n == 2 and m == 2) else f"P{i}" for i in range(n)]
        r_names = [f"R{j+1}" for j in range(m)]

        # 2. Compute instance dots per resource type
        totals = self._get_resource_totals()
        if self._mode == "single":
            totals = [1] * m
            is_multi = False
        elif self._mode == "multi":
            is_multi = True
        else:
            is_multi = any(t > 1 for t in totals)
        resource_dots = [compute_instance_dot_positions(rp[j], R_WIDTH, R_HEIGHT, totals[j]) for j in range(m)]

        # Map allocated instance dots to processes
        # dot_assignments[j][dot_idx] = process_idx or None (if available)
        dot_assignments = []
        for j in range(m):
            assignments = []
            cur_dot = 0
            for i in range(n):
                alloc_count = self._alloc[i][j]
                for _ in range(alloc_count):
                    if cur_dot < len(resource_dots[j]):
                        assignments.append(i)
                        cur_dot += 1
            while len(assignments) < len(resource_dots[j]):
                assignments.append(None)  # Free/available instance
            dot_assignments.append(assignments)

        # 3. Draw Edges
        p.setFont(QFont("Segoe UI", 9))
        for i in range(n):
            is_fin = self._finished and i < len(self._finished) and self._finished[i]
            is_eval = (i == self._hi)

            for j in range(m):
                alloc_val = self._alloc[i][j]
                need_val = self._need[i][j]

                # (A) Multi-instance Assignment Edges: R_j (instance dot) -> P_i
                if alloc_val > 0 and not is_fin:
                    assigned_dots = [resource_dots[j][idx] for idx, owner in enumerate(dot_assignments[j]) if owner == i]
                    # If multiple instances, draw from assigned dot(s)
                    dot_origin = assigned_dots[0] if assigned_dots else rp[j]

                    dx = pp[i].x() - dot_origin.x()
                    dy = pp[i].y() - dot_origin.y()
                    d = math.hypot(dx, dy) or 1.0
                    ux, uy = dx / d, dy / d

                    has_both = (alloc_val > 0 and need_val > 0)
                    off = QPointF(-uy * 8, ux * 8) if has_both else QPointF(0, 0)
                    start_pt = dot_origin + off
                    end_pt = QPointF(pp[i].x() - ux * P_RADIUS, pp[i].y() - uy * P_RADIUS) + off

                    edge_color = colors.WARNING if is_eval else "#22C55E"
                    pen = QPen(QColor(edge_color), 2.2 if is_eval else 1.8)
                    p.setPen(pen)
                    p.drawLine(start_pt, end_pt)
                    draw_arrow_head(p, end_pt, ux, uy, edge_color, size=11.0)

                    unit_str = f" ({alloc_val} units)" if alloc_val > 1 else ""
                    self._draw_edge_label(p, start_pt, end_pt,
                                          f"{p_names[i]} is holding {r_names[j]}{unit_str}",
                                          edge_color, 0.48)

                # (B) Request Edge: P_i -> R_j (points to resource rectangle border)
                if need_val > 0 and not is_fin:
                    dx = rp[j].x() - pp[i].x()
                    dy = rp[j].y() - pp[i].y()
                    d = math.hypot(dx, dy) or 1.0
                    ux, uy = dx / d, dy / d

                    has_both = (alloc_val > 0 and need_val > 0)
                    off = QPointF(uy * 8, -ux * 8) if has_both else QPointF(0, 0)
                    start_pt = QPointF(pp[i].x() + ux * P_RADIUS, pp[i].y() + uy * P_RADIUS) + off
                    end_pt = rect_intersection(rp[j], R_WIDTH / 2, R_HEIGHT / 2, start_pt)

                    edge_color = colors.WARNING if is_eval else colors.INFO
                    pen = QPen(QColor(edge_color), 2.2 if is_eval else 1.8)
                    p.setPen(pen)
                    p.drawLine(start_pt, end_pt)
                    draw_arrow_head(p, end_pt, ux, uy, edge_color, size=11.0)

                    unit_str = f" ({need_val} units)" if need_val > 1 else ""
                    self._draw_edge_label(p, start_pt, end_pt,
                                          f"{p_names[i]} is waiting for {r_names[j]}{unit_str}",
                                          edge_color, 0.48)

        # 4. Draw Process Nodes (Circles)
        for i, c in enumerate(pp):
            is_eval = (i == self._hi)
            is_fin = self._finished and i < len(self._finished) and self._finished[i]

            if is_eval:
                border_color = colors.WARNING
                border_width = 3.2
                fill_color = QColor(242, 163, 58, 220)  # amber accent
            elif is_fin:
                border_color = "#22C55E"
                border_width = 2.0
                fill_color = QColor(34, 197, 94, 220)
            else:
                border_color = "#4ADE80"
                border_width = 2.0
                fill_color = QColor(22, 101, 52)  # rich dark mint

            p.setPen(QPen(QColor(border_color), border_width))
            p.setBrush(fill_color)
            p.drawEllipse(c, P_RADIUS, P_RADIUS)

            lbl = p_names[i]
            if is_fin:
                lbl += " ✓"
            p.setFont(QFont("Segoe UI", 11, QFont.Bold))
            p.setPen(QColor(colors.TEXT))
            p.drawText(QRectF(c.x() - P_RADIUS - 6, c.y() - P_RADIUS, 2 * P_RADIUS + 12, 2 * P_RADIUS),
                       Qt.AlignCenter, lbl)

        # 5. Draw Resource Nodes (Rectangles with Multi-Instance Dots)
        for j, c in enumerate(rp):
            r_rect = QRectF(c.x() - R_WIDTH / 2, c.y() - R_HEIGHT / 2, R_WIDTH, R_HEIGHT)

            # Mint-green filled rectangle
            p.setPen(QPen(QColor("#4ADE80"), 2.0))
            p.setBrush(QColor(22, 101, 52))
            p.drawRoundedRect(r_rect, 6, 6)

            # Resource name and total instances outside rectangle
            total_k = totals[j]
            res_label = f"{r_names[j]} ({chr(65+j)})" if m > 2 else r_names[j]
            if total_k > 1:
                res_label += f" [{total_k}]"

            p.setFont(QFont("Segoe UI", 11, QFont.Bold))
            p.setPen(QColor(colors.TEXT))
            if c.y() <= cy:
                lbl_rect = QRectF(c.x() - R_WIDTH / 2 - 10, r_rect.top() - 22, R_WIDTH + 20, 18)
            else:
                lbl_rect = QRectF(c.x() - R_WIDTH / 2 - 10, r_rect.bottom() + 4, R_WIDTH + 20, 18)
            p.drawText(lbl_rect, Qt.AlignCenter, res_label)

            # Draw instance dots inside rectangle
            # Allocated dots = filled solid green; Free/available dots = hollow circle
            dots = resource_dots[j]
            assignments = dot_assignments[j]
            for idx, dot_pt in enumerate(dots):
                owner = assignments[idx] if idx < len(assignments) else None
                is_allocated = (owner is not None)
                # Check if the owner process is finished (then resources are released/available)
                if is_allocated and self._finished and owner < len(self._finished) and self._finished[owner]:
                    is_allocated = False

                if is_allocated:
                    # Allocated dot (solid bright green)
                    p.setPen(QPen(QColor("#14532D"), 1.0))
                    p.setBrush(QColor("#4ADE80"))
                    p.drawEllipse(dot_pt, DOT_RADIUS, DOT_RADIUS)
                else:
                    # Free/available dot (hollow circle)
                    p.setPen(QPen(QColor("#94A3B8"), 1.4))
                    p.setBrush(QColor("#0F172A"))
                    p.drawEllipse(dot_pt, DOT_RADIUS - 0.5, DOT_RADIUS - 0.5)

        # 6. Title & Legend at the bottom
        bottom_rect = QRectF(16, self.height() - 44, self.width() - 32, 20)
        legend_rect = QRectF(16, self.height() - 24, self.width() - 32, 18)

        kind_str = "MULTI-INSTANCE" if is_multi else "SINGLE INSTANCE"
        p.setFont(QFont("Segoe UI", 10, QFont.Bold))

        if self._status == "deadlock" or (not is_multi and self._has_cycle()):
            p.setPen(QColor(colors.ERROR))
            p.drawText(bottom_rect, Qt.AlignCenter, f"{kind_str} RESOURCE TYPE WITH DEADLOCK")
        elif self._status == "safe":
            p.setPen(QColor(colors.SUCCESS))
            p.drawText(bottom_rect, Qt.AlignCenter, f"{kind_str} RESOURCE TYPE — SAFE STATE (NO DEADLOCK)")
        else:
            p.setPen(QColor(colors.TEXT))
            p.drawText(bottom_rect, Qt.AlignCenter, f"{kind_str} RESOURCE ALLOCATION GRAPH (RAG)")

        p.setFont(QFont("Segoe UI", 8))
        p.setPen(QColor(colors.TEXT2))
        p.drawText(legend_rect, Qt.AlignCenter,
                   "● Allocated Instance Dot    ○ Available Instance Dot    "
                   "□ Resource Type (Multi-Instance)    ○ Process    → Holding Edge    → Request Edge")
