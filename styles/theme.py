"""Theme application and runtime dark/white theme switching."""
from __future__ import annotations

import re

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import QApplication, QWidget
from qfluentwidgets import Theme, setTheme, setThemeColor

from styles import colors
from styles.stylesheet import app_qss


class _ThemeSignals(QObject):
    changed = Signal(bool)  # True = dark theme, False = white (light) theme


theme_signals = _ThemeSignals()


def is_dark_theme() -> bool:
    return colors.is_dark()


def _retint_stylesheets(old: dict, new: dict) -> None:
    """Remap old-palette hex colors in widget stylesheets to the same token in the new palette.

    Many widgets build ``color: #xxxxxx`` strings from tokens when they are created or updated;
    those strings would otherwise keep the previous theme's colors after a live switch.
    """
    mapping = {v.lower(): new[k] for k, v in old.items()
               if isinstance(v, str) and v.startswith("#") and isinstance(new.get(k), str)
               and v.lower() != new[k].lower()}
    if not mapping:
        return
    pattern = re.compile("|".join(re.escape(k) for k in mapping), re.IGNORECASE)
    for top in QApplication.topLevelWidgets():
        for w in [top] + top.findChildren(QWidget):
            ss = w.styleSheet()
            if ss:
                fixed = pattern.sub(lambda m: mapping[m.group(0).lower()], ss)
                if fixed != ss:
                    w.setStyleSheet(fixed)


def apply_theme(dark: bool = True) -> None:
    """Apply dark or white (light) theme across qfluentwidgets, color tokens, and QSS."""
    app = QApplication.instance()
    if app:
        app.setOverrideCursor(Qt.WaitCursor)   # the switch re-polishes ~1,400 widgets (~1 s)
    try:
        was_dark = colors.is_dark()
        colors.set_dark_theme(dark)
        if app and was_dark != bool(dark):
            old, new = (colors.DARK_PALETTE, colors.LIGHT_PALETTE) if was_dark else (
                colors.LIGHT_PALETTE, colors.DARK_PALETTE)
            _retint_stylesheets(old, new)
        setTheme(Theme.DARK if dark else Theme.LIGHT)
        setThemeColor(colors.GOLDEN)

        if app:
            app.setStyleSheet(app_qss())

        theme_signals.changed.emit(bool(dark))
    finally:
        if app:
            app.restoreOverrideCursor()


def toggle_theme() -> bool:
    """Toggle between dark and white theme, returning the new `dark` state."""
    new_dark = not is_dark_theme()
    apply_theme(dark=new_dark)
    return new_dark
