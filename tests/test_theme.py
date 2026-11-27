from PySide6.QtWidgets import QApplication

from styles import colors
from styles import design as T
from styles.stylesheet import app_qss, page_qss
from styles.theme import apply_theme, is_dark_theme, toggle_theme
from ui.main_window import MainWindow
from ui.pages.settings import SettingsPage


def _qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_apply_and_toggle_theme():
    _qapp()
    apply_theme(dark=True)
    assert is_dark_theme() is True
    assert colors.BG == "#101010"
    assert T.BG == "#101010"
    assert T.TEXT == "#F4F4F4"
    assert "#101010" in app_qss()
    assert "#F4F4F4" in page_qss()

    new_state = toggle_theme()
    assert new_state is False
    assert is_dark_theme() is False
    assert colors.BG == "#F5F6F8"
    assert T.BG == "#F5F6F8"
    assert T.PANEL == "#FFFFFF"
    assert T.TEXT == "#111827"
    assert "#F5F6F8" in app_qss()
    assert "#111827" in page_qss()

    # Restore default dark theme
    apply_theme(dark=True)
    assert is_dark_theme() is True


def test_theme_switches_stay_in_sync():
    app = _qapp()
    apply_theme(dark=True)

    win = MainWindow()
    settings = SettingsPage()
    app.processEvents()

    assert win.theme_nav.switch.isChecked() is False
    assert settings.theme_switch.isChecked() is False

    # Toggle via SettingsPage switch -> White theme
    settings.theme_switch.setChecked(True)
    app.processEvents()
    assert is_dark_theme() is False
    assert win.theme_nav.switch.isChecked() is True
    assert T.PANEL == "#FFFFFF"

    # Toggle back via sidebar switch -> Dark theme
    win.theme_nav.switch.setChecked(False)
    app.processEvents()
    assert is_dark_theme() is True
    assert settings.theme_switch.isChecked() is False
    assert T.BG == "#101010"

    win.close()
    settings.close()
