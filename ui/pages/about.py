"""About: what the app is, what it is built with, which modules exist."""
from __future__ import annotations

from app.config import APP_NAME
from ui.components.page_shell import PageShell
from ui.components.widgets import label, panel


MODULES = [
    ("CPU Scheduling",
     "Decides which ready process runs next on the CPU.",
     "Algorithms: FCFS, SJF, SRTF, Round Robin, Priority (preemptive/non-preemptive). "
     "Example: processes P1(0,6), P2(1,3), P3(2,4) under SJF -> order P1,P3,P2, "
     "avg waiting = (0+5+1)/3 = 2."),
    ("Banker's Algorithm",
     "Deadlock avoidance: checks if granting a request keeps the system in a safe state.",
     "Example: 3 processes, 3 resource types; Available=[3,3,2], Allocation=[[0,1,0],"
     "[2,0,0],[3,0,2]], Need=[[7,4,3],[1,2,2],[0,0,0]] -> safe sequence P2,P1,P3."),
    ("Memory Management",
     "Allocation (First/Best/Worst Fit), paging, segmentation, page replacement.",
     "Example: holes [100,500,200,300,600]; request 212 -> Best Fit picks hole 300; "
     "FIFO replacement on reference string 7,0,1,2,0,3,0,4 with 3 frames -> 6 page faults."),
    ("Disk Scheduling",
     "Orders disk I/O requests to minimize seek distance.",
     "Example: head at 53, requests 98,183,37,122,14,124,65,67; SCAN sweeps "
     "up then down -> total seek ~208 cylinders."),
    ("Process Synchronization",
     "Coordinates concurrent processes sharing resources.",
     "Example: producer-consumer with buffer size 5; semaphore mutex/empty/full; "
     "trace shows producer waits when buffer full, consumer waits when empty."),
    ("File System",
     "Allocates disk blocks to files (contiguous, linked, indexed).",
     "Example: file of 5 blocks; indexed allocation stores block pointers in an index "
     "block, supporting direct and random access."),
    ("Protection & Security",
     "Access control: capabilities, ACLs, rings, authentication.",
     "Example: user Alice has read on file X; Bob's request for write is denied; "
     "audit log records the attempt."),
    ("Algorithm Comparison",
     "Runs multiple algorithms on identical input and ranks by a chosen metric.",
     "Example: same 4 processes compared across FCFS/SJF/RR -> SJF minimizes avg "
     "waiting time; export results to CSV."),
]


class AboutPage(PageShell):
    def __init__(self, ready: list[str], planned: list[str], parent=None):
        super().__init__("about", "About", "An interactive simulator for operating system concepts",
                         parent=parent)
        box, lay = panel()
        lay.addWidget(label(APP_NAME, "sectionTitle"))
        lay.addWidget(label("Enter your own data, step through each algorithm, and watch its "
                            "internal state change.", "pageSub"))
        lay.addSpacing(8)

        lay.addWidget(label("Overview", "caption"))
        lay.addWidget(label("A Python desktop application for learning, teaching, and demonstrating "
                            "how an operating system makes decisions. Covers the classic topics of "
                            "an Operating Systems course in one consistent interface."))
        lay.addSpacing(8)

        lay.addWidget(label("Modules", "caption"))
        for name, concept, example in MODULES:
            if ready and name not in ready:
                continue
            lay.addWidget(label(name, "sectionTitle"))
            lay.addWidget(label(concept, "pageSub"))
            lay.addWidget(label(example))
            lay.addSpacing(6)
        if planned:
            lay.addWidget(label("Planned", "caption"))
            for m in planned:
                lay.addWidget(label(f"- {m}"))
        lay.addSpacing(8)

        lay.addWidget(label("Features", "caption"))
        for f in [
            "Step-by-step playback: restart, previous, play/pause, next, speed control",
            "Rich visualizations: Gantt, memory maps, disk-arm sweep, resource matrices",
            "Per-run metrics: waiting, turnaround, response, utilization, throughput, page faults",
            "Side-by-side comparison of CPU, page-replacement, and disk algorithms with CSV export",
            "Dashboard and history backed by local SQLite",
            "Light and dark themes switchable live from the sidebar",
            "Qt-independent algorithm layer in algorithms/ and core/",
        ]:
            lay.addWidget(label(f"- {f}"))
        lay.addSpacing(8)

        lay.addWidget(label("Built with", "caption"))
        lay.addWidget(label("Python, PySide6, QFluentWidgets, PyQtGraph, SQLite"))
        lay.addSpacing(8)

        lay.addWidget(label("Shortcuts", "caption"))
        lay.addWidget(label("Ctrl+1..9 open a module, Ctrl+0 returns to the dashboard."))
        lay.addSpacing(8)

        lay.addWidget(label("Testing", "caption"))
        lay.addWidget(label("397 automated tests, including differential tests against naive "
                            "oracles on thousands of random inputs."))
        self.content.addWidget(box)
        self.content.addStretch()