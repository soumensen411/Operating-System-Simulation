"""Desktop application entry point."""

import sys

from PySide6.QtWidgets import QApplication

from app.config import APP_NAME
from ui.main_window import MainWindow


def main() -> int:
    application = QApplication(sys.argv)
    application.setApplicationName(APP_NAME)
    window = MainWindow()
    window.show()
    return application.exec()
