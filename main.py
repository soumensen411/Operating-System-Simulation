import sys

from PySide6.QtWidgets import QApplication

from styles.theme import apply_theme
from ui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    apply_theme(dark=True)
    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())