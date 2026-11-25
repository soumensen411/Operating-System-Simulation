"""About: what the app is, what it is built with, which modules exist."""
from __future__ import annotations

from app.config import APP_NAME
from ui.components.page_shell import PageShell
from ui.components.widgets import label, panel


class AboutPage(PageShell):
    def __init__(self, ready: list[str], planned: list[str], parent=None):
        super().__init__("about", "About", "An interactive simulator for operating system concepts",
                         parent=parent)
        box, lay = panel()
        lay.addWidget(label(APP_NAME, "sectionTitle"))
        lay.addWidget(label("Enter your own data, step through each algorithm, and watch its "
                            "internal state change.", "pageSub"))
        lay.addSpacing(8)
        lay.addWidget(label("Ready", "caption"))
        lay.addWidget(label(", ".join(ready) or "none"))
        if planned:
            lay.addWidget(label("Planned", "caption"))
            lay.addWidget(label(", ".join(planned)))
        lay.addSpacing(8)
        lay.addWidget(label("Built with", "caption"))
        lay.addWidget(label("Python, PySide6, QFluentWidgets, PyQtGraph, SQLite"))
        self.content.addWidget(box)
        self.content.addStretch()
