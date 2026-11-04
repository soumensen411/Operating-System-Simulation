from PySide6.QtCore import QEvent, Qt
from qfluentwidgets import SpinBox as QFSpinBox
from styles import colors


class SpinBox(QFSpinBox):
    """Fluent SpinBox with fixed internal lineEdit layout and styling.

    Fixes the QFluentWidgets upstream bug where the internal QLineEdit subcontrol
    collapses to 1px width in dark theme mode.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(110)
        self.lineEdit().setStyleSheet(
            f"color: {colors.TEXT}; font-size: 13px; font-weight: 500; background: transparent; border: none; padding-left: 8px;"
        )
        self.lineEdit().setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.lineEdit().installEventFilter(self)
        self._fix_geometry()

    def eventFilter(self, watched, event):
        if watched == self.lineEdit() and event.type() in (QEvent.Resize, QEvent.Move):
            self._fix_geometry()
        return super().eventFilter(watched, event)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._fix_geometry()

    def paintEvent(self, e):
        self._fix_geometry()
        super().paintEvent(e)

    def showEvent(self, e):
        super().showEvent(e)
        self._fix_geometry()

    def _fix_geometry(self):
        btn_w = 72
        if hasattr(self, "upButton") and hasattr(self, "downButton"):
            btn_w = self.upButton.width() + self.downButton.width() + 10
        target_w = max(28, self.width() - btn_w - 6)
        target_h = max(16, self.height() - 4)
        if self.lineEdit().geometry().width() != target_w:
            self.lineEdit().setGeometry(4, 2, target_w, target_h)
