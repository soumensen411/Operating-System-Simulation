from qfluentwidgets import Theme, setTheme, setThemeColor

from styles import colors


def apply_theme(dark: bool = True) -> None:
    setTheme(Theme.DARK if dark else Theme.LIGHT)
    setThemeColor(colors.ACCENT)