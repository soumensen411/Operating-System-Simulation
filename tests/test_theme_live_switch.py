"""A live dark->light switch must restyle widgets that captured colors at construction."""
import re

import pytest
from PySide6.QtWidgets import QAbstractButton, QWidget

from styles import colors
from styles.theme import apply_theme


@pytest.fixture(autouse=True)
def _restore_dark(qapp):
    apply_theme(True)
    yield
    apply_theme(True)


def _ink_contrast(page, spin_field) -> int:
    """Largest luminance gap inside the field's rectangle on the rendered page (visible digits)."""
    from PySide6.QtCore import QRect
    field = spin_field.spin.parentWidget()
    top_left = field.mapTo(page, field.rect().topLeft())
    full = page.grab().toImage()
    dpr = full.devicePixelRatio()        # Windows display scaling (125%, 150%...) enlarges the image
    r = QRect(top_left, field.size()).adjusted(4, 4, -4, -4)
    img = full.copy(round(r.x() * dpr), round(r.y() * dpr), round(r.width() * dpr),
                    round(r.height() * dpr))
    lum = lambda c: (c.red() * 299 + c.green() * 587 + c.blue() * 114) // 1000   # noqa: E731
    bg = lum(img.pixelColor(1, 1))
    return max(abs(lum(img.pixelColor(x, y)) - bg)
               for x in range(img.width()) for y in range(img.height()))


def test_spin_field_digits_stay_visible_after_live_switch(qtbot):
    # Regression: the digits stayed near-white on a white field (blank spin boxes in light mode).
    from ui.pages.disk_scheduling import DiskSchedulingPage
    page = DiskSchedulingPage()
    qtbot.addWidget(page)
    page.resize(1100, 700)
    page.show()
    qtbot.waitExposed(page)
    qtbot.wait(100)
    spin = page.head_spin
    assert _ink_contrast(page, spin) > 100, "digits invisible in dark (test setup problem)"
    apply_theme(False)
    qtbot.wait(100)
    assert _ink_contrast(page, spin) > 100, "digits are invisible in the light theme"
    apply_theme(True)
    qtbot.wait(100)
    assert _ink_contrast(page, spin) > 100, "digits are invisible after switching back to dark"


def test_no_dark_only_colors_left_after_switching_to_light(qtbot):
    from ui.main_window import MainWindow
    win = MainWindow()
    qtbot.addWidget(win)
    win.show()
    pages = [win.stackedWidget.widget(i) for i in range(win.stackedWidget.count())]
    for page in pages:                                   # exercise every page's result state
        win.switchTo(page)
        for b in page.findChildren(QAbstractButton):
            if b.isVisible() and b.isEnabled() and b.text().strip().lower() in (
                    "run simulation", "run", "check safety", "run all", "compare",
                    "run allocation", "run requests"):
                b.click()
                break
    apply_theme(False)
    dark_only = {v.lower() for v in colors.DARK_PALETTE.values() if isinstance(v, str)} - {
        v.lower() for v in colors.LIGHT_PALETTE.values() if isinstance(v, str)}
    stale = []
    for page in pages:
        for w in [page] + page.findChildren(QWidget):
            found = {h.lower() for h in re.findall(r"#[0-9a-fA-F]{6}\b", w.styleSheet())}
            if found & dark_only:
                stale.append((page.objectName(), type(w).__name__, sorted(found & dark_only)))
    assert not stale, stale