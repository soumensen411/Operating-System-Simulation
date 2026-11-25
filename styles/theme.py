from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication, QWidget
from qfluentwidgets import Theme, setTheme, setThemeColor

from styles import colors

_SETTINGS = QSettings("OS-Simulation", "OS-Simulation")
_DARK = True
_LISTENERS: list = []


def add_theme_listener(listener) -> None:
    """Register a callback that receives the new dark (bool) state on theme changes."""
    if listener not in _LISTENERS:
        _LISTENERS.append(listener)


def remove_theme_listener(listener) -> None:
    """Unregister a theme change callback."""
    if listener in _LISTENERS:
        _LISTENERS.remove(listener)


_DARK_TO_LIGHT = {
    "#101010": "#F7F8FA",
    "#141414": "#EFF1F4",
    "#222222": "#DCE1E8",
    "#A8A8A8": "#4B5666",
    "#FFFFFF": "#1B2430",
    "#1F1F1F": "#E9EDF2",
    "#242424": "#E4E8ED",
    "#1B1B1B": "#FBFCFE",
    "#282828": "#D3D9E1",
    "#202020": "#F2F4F7",
    "#383838": "#B7C0CD",
    "#1A1204": "#20232A",
    "#4A3A25": "#E7D6B6",
    "#333333": "#C6CCD5",
    "#444444": "#AEB7C4",
    "#F4F4F4": "#1A202C",
    "#707070": "#687386",
    "#3D3D3D": "#A0A8B5",
    "#1D3B23": "#DCEFE0",
    "#4A1B1B": "#F5DEDE",
    "#1B1C1F": "#FCFCFE",
    "#222327": "#F3F5F8",
    "#292B2F": "#D6DCE5",
    "#42454B": "#B9C1CD",
    "#2A2C31": "#E6EAF0",
    "#5C6068": "#6C7685",
    "#ECEDEF": "#151C27",
    "#B0B4BB": "#4E5A6B",
    "#8A8E96": "#707B8B",
}


def _replace_colors(value: str, replacements: dict[str, str]) -> str:
    for old, new in replacements.items():
        value = value.replace(old, new)
    return value


def is_dark_theme() -> bool:
    val = _SETTINGS.value("theme/dark", None)
    if val is not None:
        return str(val).lower() in ("true", "1") if not isinstance(val, bool) else val
    return _DARK



def apply_theme(dark: bool | None = None) -> None:
    """Apply and persist the application-wide light or dark theme."""
    global _DARK
    if dark is None:
        dark = is_dark_theme()
    dark = bool(dark)

    app = QApplication.instance()
    setTheme(Theme.DARK if dark else Theme.LIGHT)
    setThemeColor(colors.GOLDEN)

    if app:
        replacements = {} if dark == _DARK else (
            _DARK_TO_LIGHT if not dark else {light: deep for deep, light in _DARK_TO_LIGHT.items()}
        )
        if replacements:
            for name, module in tuple(sys.modules.items()):
                if name.startswith(("styles.", "ui.", "visualization.")) and module:
                    for attr, value in tuple(vars(module).items()):
                        if isinstance(value, str):
                            updated = _replace_colors(value, replacements)
                            if updated != value:
                                setattr(module, attr, updated)

            for widget in app.allWidgets():
                if isinstance(widget, QWidget):
                    style = widget.styleSheet()
                    if style:
                        widget.setStyleSheet(_replace_colors(style, replacements))
                    if hasattr(widget, "setCustomBackgroundColor"):
                        from styles import design

                        widget.setCustomBackgroundColor(design.BG, design.BG)
                    if hasattr(widget, "setBackground"):
                        widget.setBackground("#101010" if dark else "#F7F8FA")
                    widget.update()

        qss_file = Path(__file__).parent / "app.qss"
        if qss_file.exists():
            custom_qss = qss_file.read_text(encoding="utf-8")
            if not dark:
                custom_qss = _replace_colors(custom_qss, _DARK_TO_LIGHT)
            app.setStyleSheet(custom_qss)

    _DARK = dark
    _SETTINGS.setValue("theme/dark", dark)

    for listener in list(_LISTENERS):
        try:
            listener(dark)
        except Exception:
            pass

