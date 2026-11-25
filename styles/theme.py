"""Theme application and runtime dark/white theme switching."""
from __future__ import annotations

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QApplication
from qfluentwidgets import Theme, setTheme, setThemeColor

from styles import colors
from styles.stylesheet import app_qss


class _ThemeSignals(QObject):
    changed = Signal(bool)  # True = dark theme, False = white (light) theme


theme_signals = _ThemeSignals()


def is_dark_theme() -> bool:
    return colors.is_dark()


def apply_theme(dark: bool = True) -> None:
    """Apply dark or white (light) theme across qfluentwidgets, color tokens, and QSS."""
    colors.set_dark_theme(dark)
    setTheme(Theme.DARK if dark else Theme.LIGHT)
    setThemeColor(colors.GOLDEN)

    app = QApplication.instance()
    if app:
        app.setStyleSheet(app_qss())

    theme_signals.changed.emit(bool(dark))


def toggle_theme() -> bool:
    """Toggle between dark and white theme, returning the new `dark` state."""
    new_dark = not is_dark_theme()
    apply_theme(dark=new_dark)
    return new_dark
