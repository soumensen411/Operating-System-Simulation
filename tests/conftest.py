"""Shared pytest setup."""
import gc
import os
import tempfile
from pathlib import Path

import pytest

# Must be set before any app module imports database.database, so test runs never touch the
# real simulation history.
os.environ["OSSIM_DB_PATH"] = str(Path(tempfile.mkdtemp(prefix="ossim-test-")) / "history.db")


@pytest.fixture(scope="session", autouse=True)
def _close_qt_widgets_before_exit():
    """Close every page the tests opened before the interpreter tears Qt down.

    Without this, live widgets (each owns timers and a PlaybackController) outlive the
    QApplication and Python's exit-time destruction order randomly segfaults.
    """
    yield
    try:
        from PySide6.QtWidgets import QApplication
    except ImportError:
        return
    app = QApplication.instance()
    if app is None:
        return
    for widget in app.topLevelWidgets():
        widget.close()
        widget.deleteLater()
    app.processEvents()
    gc.collect()
