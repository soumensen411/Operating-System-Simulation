"""Bar charts for the Algorithm Comparison page.

ComparisonCharts renders a grid of vertical bar charts — one per metric
in a Comparison.  Colors are sourced from the project's live PROCESS_COLORS
palette so they always match the active theme (dark / light).
"""
from __future__ import annotations

import math

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFontMetrics, QPainter, QPainterPath
from PySide6.QtWidgets import QFrame, QGridLayout, QSizePolicy, QVBoxLayout, QWidget

from services.comparison_service import Comparison
from styles import colors as C
from styles import design as T
from styles.theme import theme_signals

CHART_H   = 200    # canvas height per chart (excluding title/subtitle)
BAR_RADIUS = 4     # px corner radius on bar tops
LABEL_PAD  = 6     # gap between value label and bar top
AXIS_PAD   = 30    # space below X-axis labels
TOP_PAD    = 24    # space above highest bar (for value label)
LEFT_PAD   = 48    # Y-axis / left margin
RIGHT_PAD  = 12    # right margin


def _algo_colors(n: int) -> list[str]:
    """Return n theme-aware algorithm colors from PROCESS_COLORS."""
    palette = C.PROCESS_COLORS
    return [palette[i % len(palette)] for i in range(n)]


def _nice_max(value: float) -> float:
    """Round up to the nearest 'nice' number for the Y axis."""
    if value <= 0:
        return 1.0
    exp  = math.floor(math.log10(value))
    frac = value / (10 ** exp)
    nice = 1 if frac <= 1 else 2 if frac <= 2 else 5 if frac <= 5 else 10
    return nice * (10 ** exp)


class BarChart(QWidget):
    """One vertical bar chart for a single metric.

    Colors are re-fetched from the theme palette on every repaint so the
    chart is always consistent with the active theme.
    """

    def __init__(self, title: str, subtitle: str,
                 names: list[str], values: list[float],
                 decimals: int = 2, parent=None):
        super().__init__(parent)
        self._title    = title
        self._subtitle = subtitle
        self._names    = names
        self._values   = values
        self._decimals = decimals
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setFixedHeight(CHART_H + 54)   # chart + title + subtitle
        theme_signals.changed.connect(self.update)

    def set_data(self, names: list[str], values: list[float], decimals: int) -> None:
        self._names, self._values, self._decimals = names, values, decimals
        self.update()

    def paintEvent(self, _) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()

        # Fetch colors live from theme palette on every paint
        colors = _algo_colors(len(self._names))

        # ---- title + subtitle ----
        title_font = T.ui_font(14, medium=True)
        sub_font   = T.ui_font(12)
        p.setFont(title_font)
        p.setPen(QColor(T.TEXT))
        p.drawText(QRectF(0, 0, w, 22), Qt.AlignLeft | Qt.AlignVCenter, self._title)
        p.setFont(sub_font)
        p.setPen(QColor(T.TEXT2))
        p.drawText(QRectF(0, 22, w, 18), Qt.AlignLeft | Qt.AlignVCenter, self._subtitle)

        chart_top = 44
        chart_h   = CHART_H
        chart_w   = w - LEFT_PAD - RIGHT_PAD
        plot_h    = chart_h - TOP_PAD - AXIS_PAD

        if not self._values or max(self._values, default=0) == 0:
            return

        y_max = _nice_max(max(self._values))

        # ---- Y gridlines (4 steps) ----
        steps = 4
        p.setFont(T.mono_font(11))
        for i in range(steps + 1):
            frac = i / steps
            yv   = y_max * frac
            ypx  = chart_top + chart_h - AXIS_PAD - frac * plot_h
            p.setPen(QColor(T.LINE))
            p.drawLine(int(LEFT_PAD), int(ypx), int(LEFT_PAD + chart_w), int(ypx))
            p.setPen(QColor(T.TEXT3))
            lbl = f"{yv:.{max(0, self._decimals - 1)}f}" if yv < 100 else f"{yv:.0f}"
            p.drawText(QRectF(0, ypx - 8, LEFT_PAD - 4, 16),
                       Qt.AlignRight | Qt.AlignVCenter, lbl)

        # ---- bars ----
        n        = len(self._names)
        gap      = max(6, chart_w * 0.06 / max(n, 1))
        bar_w    = (chart_w - gap * (n + 1)) / n
        bar_w    = max(bar_w, 8)
        val_font  = T.mono_font(11)
        name_font = T.ui_font(11)

        for i, (name, val) in enumerate(zip(self._names, self._values)):
            col_hex = colors[i % len(colors)]
            x = LEFT_PAD + gap + i * (bar_w + gap)
            frac   = val / y_max if y_max > 0 else 0
            bar_px = max(4, frac * plot_h)
            y      = chart_top + chart_h - AXIS_PAD - bar_px

            # bar fill with rounded top corners
            path = QPainterPath()
            r = min(BAR_RADIUS, bar_w / 2, bar_px / 2)
            path.moveTo(x, y + r)
            path.quadTo(x, y, x + r, y)
            path.lineTo(x + bar_w - r, y)
            path.quadTo(x + bar_w, y, x + bar_w, y + r)
            path.lineTo(x + bar_w, chart_top + chart_h - AXIS_PAD)
            path.lineTo(x, chart_top + chart_h - AXIS_PAD)
            path.closeSubpath()
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(col_hex))
            p.drawPath(path)

            # value label above bar
            p.setFont(val_font)
            p.setPen(QColor(T.TEXT))
            val_str = f"{val:.{self._decimals}f}"
            p.drawText(QRectF(x - 10, y - LABEL_PAD - 14, bar_w + 20, 14),
                       Qt.AlignHCenter | Qt.AlignBottom, val_str)

            # name label below bar
            p.setFont(name_font)
            p.setPen(QColor(T.TEXT2))
            label_y = chart_top + chart_h - AXIS_PAD + 4
            p.drawText(QRectF(x - 10, label_y, bar_w + 20, AXIS_PAD - 4),
                       Qt.AlignHCenter | Qt.AlignTop, name)

        p.end()


class LegendBar(QWidget):
    """Colour-swatch legend — always pulls colors live from the theme palette."""

    def __init__(self, names: list[str], parent=None):
        super().__init__(parent)
        self._names = names
        self.setFixedHeight(28)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        theme_signals.changed.connect(self.update)

    def set_names(self, names: list[str]) -> None:
        self._names = names
        self.update()

    def sizeHint(self) -> QSize:
        return QSize(400, 28)

    def paintEvent(self, _) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        font = T.ui_font(12)
        p.setFont(font)
        fm   = QFontMetrics(font)
        colors = _algo_colors(len(self._names))
        x = 0
        swatch, gap, item_gap = 12, 6, 20
        for name, col_hex in zip(self._names, colors):
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(col_hex))
            p.drawRoundedRect(int(x), 8, swatch, swatch, 2, 2)
            p.setPen(QColor(T.TEXT2))
            p.drawText(int(x + swatch + gap), 20, name)
            x += swatch + gap + fm.horizontalAdvance(name) + item_gap
        p.end()


class ComparisonCharts(QWidget):
    """Grid of bar charts, one per metric column, plus a shared legend.

    No internal scroll area — the outer PageShell scroll handles the page.
    Colors are always pulled live from the theme palette.
    """

    COLS = 2        # charts per row

    def __init__(self, parent=None):
        super().__init__(parent)
        self._names: list[str] = []
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self._grid_widget = QWidget()
        self._grid_lay = QGridLayout(self._grid_widget)
        self._grid_lay.setContentsMargins(0, 0, 0, 0)
        self._grid_lay.setHorizontalSpacing(16)
        self._grid_lay.setVerticalSpacing(16)
        outer.addWidget(self._grid_widget)

        self._legend = LegendBar([])
        outer.addSpacing(8)
        outer.addWidget(self._legend)

        self._charts: list[BarChart] = []

    def set_comparison(self, c: Comparison) -> None:
        names = [row[0] for row in c.rows]
        self._names = names
        self._legend.set_names(names)

        # Clear old charts
        while self._grid_lay.count():
            item = self._grid_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._charts = []

        for idx, col in enumerate(c.columns):
            values   = [row[1][col.key] for row in c.rows]
            subtitle = "lower is better" if col.lower_is_better else "higher is better"
            chart    = BarChart(col.label, subtitle, names, values, col.decimals)
            row, gcol = divmod(idx, self.COLS)
            self._grid_lay.addWidget(chart, row, gcol)
            self._charts.append(chart)

        for c_idx in range(self.COLS):
            self._grid_lay.setColumnStretch(c_idx, 1)


class RankingBarChart(QWidget):
    """Single bar chart used in the Ranking section — updates per metric tab.

    Shows only the currently selected metric with per-algorithm colours from
    the project theme palette.  Best bar is highlighted with a subtle glow ring.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._title    = ""
        self._subtitle = ""
        self._names:  list[str]   = []
        self._values: list[float] = []
        self._decimals = 2
        self._best:   set[str]    = set()
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setFixedHeight(CHART_H + 54)
        theme_signals.changed.connect(self.update)

    def set_data(self, title: str, subtitle: str,
                 names: list[str], values: list[float],
                 decimals: int, best: set[str]) -> None:
        self._title    = title
        self._subtitle = subtitle
        self._names    = names
        self._values   = values
        self._decimals = decimals
        self._best     = best
        self.update()

    def paintEvent(self, _) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = self.width()

        colors = _algo_colors(len(self._names))

        # title + subtitle
        p.setFont(T.ui_font(14, medium=True))
        p.setPen(QColor(T.TEXT))
        p.drawText(QRectF(0, 0, w, 22), Qt.AlignLeft | Qt.AlignVCenter, self._title)
        p.setFont(T.ui_font(12))
        p.setPen(QColor(T.TEXT2))
        p.drawText(QRectF(0, 22, w, 18), Qt.AlignLeft | Qt.AlignVCenter, self._subtitle)

        chart_top = 44
        chart_h   = CHART_H
        chart_w   = w - LEFT_PAD - RIGHT_PAD
        plot_h    = chart_h - TOP_PAD - AXIS_PAD

        if not self._values or max(self._values, default=0) == 0:
            return

        y_max = _nice_max(max(self._values))

        # Y gridlines
        p.setFont(T.mono_font(11))
        for i in range(5):
            frac = i / 4
            yv   = y_max * frac
            ypx  = chart_top + chart_h - AXIS_PAD - frac * plot_h
            p.setPen(QColor(T.LINE))
            p.drawLine(int(LEFT_PAD), int(ypx), int(LEFT_PAD + chart_w), int(ypx))
            p.setPen(QColor(T.TEXT3))
            lbl = f"{yv:.{max(0, self._decimals - 1)}f}" if yv < 100 else f"{yv:.0f}"
            p.drawText(QRectF(0, ypx - 8, LEFT_PAD - 4, 16),
                       Qt.AlignRight | Qt.AlignVCenter, lbl)

        # bars
        n         = len(self._names)
        gap       = max(6, chart_w * 0.06 / max(n, 1))
        bar_w     = (chart_w - gap * (n + 1)) / n
        bar_w     = max(bar_w, 8)
        base_y    = chart_top + chart_h - AXIS_PAD

        for i, (name, val) in enumerate(zip(self._names, self._values)):
            col_hex = colors[i % len(colors)]
            is_best = name in self._best
            x = LEFT_PAD + gap + i * (bar_w + gap)
            frac   = val / y_max if y_max > 0 else 0
            bar_px = max(4, frac * plot_h)
            y      = base_y - bar_px

            # Glow ring behind best bar
            if is_best:
                glow = QColor(col_hex)
                glow.setAlpha(40)
                p.setPen(Qt.NoPen)
                p.setBrush(glow)
                p.drawRoundedRect(QRectF(x - 3, y - 3, bar_w + 6, bar_px + 6), 6, 6)

            # bar
            path = QPainterPath()
            r = min(BAR_RADIUS, bar_w / 2, bar_px / 2)
            path.moveTo(x, y + r)
            path.quadTo(x, y, x + r, y)
            path.lineTo(x + bar_w - r, y)
            path.quadTo(x + bar_w, y, x + bar_w, y + r)
            path.lineTo(x + bar_w, base_y)
            path.lineTo(x, base_y)
            path.closeSubpath()
            bar_color = QColor(col_hex)
            if not is_best:
                bar_color.setAlpha(180)
            p.setPen(Qt.NoPen)
            p.setBrush(bar_color)
            p.drawPath(path)

            # value label
            p.setFont(T.mono_font(11))
            p.setPen(QColor(T.TEXT) if is_best else QColor(T.TEXT2))
            p.drawText(QRectF(x - 10, y - LABEL_PAD - 14, bar_w + 20, 14),
                       Qt.AlignHCenter | Qt.AlignBottom,
                       f"{val:.{self._decimals}f}")

            # name label
            p.setFont(T.ui_font(11, medium=is_best))
            p.setPen(QColor(T.TEXT) if is_best else QColor(T.TEXT2))
            p.drawText(QRectF(x - 10, base_y + 4, bar_w + 20, AXIS_PAD - 4),
                       Qt.AlignHCenter | Qt.AlignTop, name)

        p.end()
