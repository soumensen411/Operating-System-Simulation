from pathlib import Path
from PySide6.QtWidgets import QApplication
from qfluentwidgets import Theme, setTheme, setThemeColor
from styles import colors


def apply_theme(dark: bool = True) -> None:
    setTheme(Theme.DARK if dark else Theme.LIGHT)
    setThemeColor(colors.ACCENT)

    # Load custom glassmorphism stylesheet
    qss_file = Path(__file__).parent / "app.qss"
    if qss_file.exists():
        with open(qss_file, "r", encoding="utf-8") as f:
            custom_qss = f.read()

        app = QApplication.instance()
        if app:
            existing = app.styleSheet() or ""
            app.setStyleSheet(existing + "\n" + custom_qss)
