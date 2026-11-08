"""Honest placeholder for modules that have no code yet."""
from __future__ import annotations

from ui.components.page_shell import PageShell
from ui.components.widgets import label, panel

PLANNED = {
    "disk": ("Disk scheduling",
             "Head-movement policies with an animated path across the cylinders",
             ["FCFS", "SSTF", "SCAN", "C-SCAN", "LOOK", "C-LOOK"]),
    "sync": ("Process synchronization",
             "Controlled, replayable simulations of the classic coordination problems",
             ["Producer-consumer", "Readers-writers", "Semaphore", "Critical section"]),
    "compare": ("Algorithm comparison",
                "Run several algorithms on the same input and compare the metrics side by side",
                ["CPU scheduling metrics", "Page replacement faults and hits",
                 "Disk head movement", "CSV export"]),
}


class PlannedModulePage(PageShell):
    def __init__(self, key: str, parent=None):
        title, summary, items = PLANNED[key]
        super().__init__(key, title, "Planned module", parent=parent)
        box, lay = panel()
        lay.addWidget(label("Not built yet", "sectionTitle"))
        lay.addWidget(label(summary, "pageSub"))
        lay.addSpacing(8)
        lay.addWidget(label("Will include", "caption"))
        for it in items:
            lay.addWidget(label(it))
        self.content.addWidget(box)
        self.content.addStretch()
