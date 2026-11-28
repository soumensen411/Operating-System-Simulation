<div align="center">

# Operating System Simulation Studio

**An interactive desktop simulator that makes core operating-system algorithms visible, steppable, and comparable.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PySide6](https://img.shields.io/badge/UI-PySide6%20%2B%20Fluent-41CD52?logo=qt&logoColor=white)](https://doc.qt.io/qtforpython-6/)
[![Tests](https://img.shields.io/badge/tests-397%20passing-brightgreen)](#testing-and-quality)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux-blue)](#platform-support)
[![Status](https://img.shields.io/badge/status-educational-orange)](#limitations)

<img src="assets/images/screenshots/dashboard.png" alt="System Dashboard" width="900">

</div>

---

## Table of Contents

1. [Overview](#overview)
2. [The Problem It Solves](#the-problem-it-solves)
3. [Key Features](#key-features)
4. [Screenshots](#screenshots)
5. [Algorithms and Concepts](#algorithms-and-concepts)
   - [CPU Scheduling](#1-cpu-scheduling)
   - [Deadlock Avoidance: Banker's Algorithm](#2-deadlock-avoidance-bankers-algorithm)
   - [Memory Management](#3-memory-management)
   - [Disk Scheduling](#4-disk-scheduling)
   - [Process Synchronization](#5-process-synchronization)
   - [File System Allocation](#6-file-system-allocation)
   - [Protection and Security](#7-protection-and-security)
   - [Algorithm Comparison](#8-algorithm-comparison)
6. [System Architecture](#system-architecture)
7. [Workflow](#workflow)
8. [Getting Started](#getting-started)
9. [Usage Guide](#usage-guide)
10. [Project Structure](#project-structure)
11. [Testing and Quality](#testing-and-quality)
12. [Building a Windows Executable](#building-a-windows-executable)
13. [Platform Support](#platform-support)
14. [Limitations](#limitations)
15. [Contributing](#contributing)
16. [Author](#author)
17. [License](#license)

---

## Overview

**Operating System Simulation Studio** is a Python desktop application for learning, teaching, and demonstrating how an operating system makes decisions. You enter your own data (processes, memory holes, disk requests, resource matrices, operation sequences), run an algorithm, and then **step through every intermediate state** with animated timelines, memory maps, disk-head sweeps, and resource tables.

It covers the classic topics of an Operating Systems course in one consistent interface: CPU scheduling, deadlock avoidance, memory management, disk scheduling, synchronization, file systems, and protection.

> **Note:** This is an *educational simulator*. It does not implement a kernel and does not control real processes or hardware resources.

## The Problem It Solves

Operating-system algorithms are usually taught with static diagrams and hand-calculated tables. That approach has real drawbacks:

| Pain point | How this project addresses it |
|---|---|
| Algorithms are abstract and hard to *see* in motion | Every module has **step-by-step playback** (play, pause, step, speed) with animated visualizations |
| Hand calculation is slow and error-prone | Results and metrics are computed instantly and checked against independent reference implementations in the test suite |
| It is hard to know *which* algorithm is better | The **Algorithm Comparison** module runs every algorithm on the same input and ranks them by any metric |
| Textbook examples are fixed | You can enter **your own inputs** and get validation messages for invalid data |
| Results are lost after a study session | Runs are stored in a local **SQLite history** and summarized on the dashboard; comparison tables export to **CSV** |

The project is aimed at **students** learning OS fundamentals, **instructors** who want a live classroom demo, and anyone preparing for exams or interviews.

## Key Features

- **Nine simulation modules** under one Fluent-style desktop UI with a collapsible sidebar and keyboard shortcuts (`Ctrl+1` to `Ctrl+9` open a module, `Ctrl+0` returns to the dashboard).
- **Step-by-step playback** with a shared transport bar: restart, previous, play/pause, next, and speed control.
- **Rich visualizations:** Gantt-style schedule, memory maps, disk-arm sweep, resource matrices, block maps, and performance charts.
- **Per-run metrics:** waiting, turnaround, response time, utilization, throughput, page faults, seek distance, fragmentation, and more.
- **Side-by-side comparison** of CPU, page-replacement, and disk algorithms, with CSV export.
- **Dashboard and history:** run trace per module, headline metrics, and quick-launch cards, backed by a local SQLite database.
- **Light and dark themes** that can be switched live from the sidebar.
- **Qt-independent algorithm layer:** the `algorithms/` and `core/` packages contain no GUI code, so they can be unit-tested headlessly and reused elsewhere.
- **Thorough testing:** 397 automated tests, including differential tests against naive oracles on thousands of random inputs.

## Screenshots

> All screenshots below are captured from the running application (dark theme). Image files live in [`assets/images/screenshots/`](assets/images/screenshots/).

### Dashboard and Task Manager

| Dashboard | Task Manager |
|:---:|:---:|
| <img src="assets/images/screenshots/dashboard.png" alt="Dashboard" width="440"> | <img src="assets/images/screenshots/task-manager.png" alt="Task Manager" width="440"> |
| Run trace, headline metrics, and module cards | Process list and live CPU/memory charts |

### CPU Scheduling and Banker's Algorithm

| CPU Scheduling | Banker's Algorithm |
|:---:|:---:|
| <img src="assets/images/screenshots/cpu-scheduling.png" alt="CPU Scheduling" width="440"> | <img src="assets/images/screenshots/bankers.png" alt="Banker's Algorithm" width="440"> |
| Gantt timeline with per-process metrics | Work/Need/Allocation walkthrough and safe sequence |

### Memory Management

| Allocation | Paging |
|:---:|:---:|
| <img src="assets/images/screenshots/memory-allocation.png" alt="Memory Allocation" width="440"> | <img src="assets/images/screenshots/memory-paging.png" alt="Paging" width="440"> |
| First / Best / Worst Fit on a memory map | Page and frame tables, address translation |

| Segmentation | Page Replacement |
|:---:|:---:|
| <img src="assets/images/screenshots/memory-segmentation.png" alt="Segmentation" width="440"> | <img src="assets/images/screenshots/memory-page-replacement.png" alt="Page Replacement" width="440"> |
| Named segments and offset translation | FIFO / LRU / Optimal with hit and fault tracking |

### Disk, Synchronization, File System, Security, Comparison

| Disk Scheduling | Process Synchronization |
|:---:|:---:|
| <img src="assets/images/screenshots/disk-scheduling.png" alt="Disk Scheduling" width="440"> | <img src="assets/images/screenshots/synchronization.png" alt="Process Synchronization" width="440"> |
| Disk-arm sweep and seek distance | Semaphore, buffer, lock, and queue state |

| File System | Protection and Security |
|:---:|:---:|
| <img src="assets/images/screenshots/file-system.png" alt="File System" width="440"> | <img src="assets/images/screenshots/security.png" alt="Protection and Security" width="440"> |
| Block map and directory tree | Access matrix, ACLs, and capability lists |

<div align="center">

| Algorithm Comparison |
|:---:|
| <img src="assets/images/screenshots/comparison.png" alt="Algorithm Comparison" width="640"> |
| Rank every algorithm on one input and export to CSV |

</div>

## Algorithms and Concepts

### 1. CPU Scheduling

**Concept.** The CPU scheduler decides which ready process runs next. Different policies trade off fairness, responsiveness, and throughput.

| Algorithm | Type | Selection rule | Strength | Weakness |
|---|---|---|---|---|
| **FCFS** (First Come, First Served) | Non-preemptive | Earliest arrival first | Simple, no starvation | Convoy effect: short jobs wait behind long ones |
| **SJF** (Shortest Job First) | Non-preemptive | Smallest burst time | Minimizes average waiting time among non-preemptive policies | Needs burst estimates; long jobs can starve |
| **SRTF** (Shortest Remaining Time First) | Preemptive | Smallest *remaining* time | Best average waiting time | Frequent context switches; starvation of long jobs |
| **Priority** | Preemptive or non-preemptive (selectable) | Lowest number = highest priority | Models importance of tasks | Starvation without aging |
| **Round Robin** | Preemptive | Fixed time quantum, rotating queue | Fair, good response time | Performance depends heavily on the quantum |

**Metrics reported:** completion, turnaround (`completion - arrival`), waiting (`turnaround - burst`), and response time per process, plus average waiting/turnaround/response, CPU utilization, and throughput.

**Example.** For the built-in sample (P1: arrival 0, burst 7; P2: 2, 4; P3: 4, 1; P4: 5, 4), the simulator produces:

| Algorithm | Avg. waiting | Avg. turnaround | Avg. response |
|---|---:|---:|---:|
| FCFS | 4.75 | 8.75 | 4.75 |
| SJF | 4.00 | 8.00 | 4.00 |
| SRTF | 3.00 | 7.00 | 0.50 |
| Priority (non-preemptive) | 5.50 | 9.50 | 5.50 |
| Priority (preemptive) | 5.25 | 9.25 | 4.25 |
| Round Robin (q = 2) | 5.00 | 9.00 | 1.50 |

### 2. Deadlock Avoidance: Banker's Algorithm

**Concept.** Before granting resources, the system checks whether the resulting state is *safe*, meaning there exists some order in which every process can finish. If no safe order exists, the request is delayed.

```mermaid
flowchart TD
    A([Start]) --> B["Need = Max - Allocation<br/>Work = Available<br/>Finish[i] = false"]
    B --> C{"Exists i with<br/>Finish[i] = false<br/>and Need[i] <= Work?"}
    C -- Yes --> D["Work = Work + Allocation[i]<br/>Finish[i] = true<br/>append Pi to safe sequence"]
    D --> C
    C -- No --> E{"All Finish[i]<br/>true?"}
    E -- Yes --> F([SAFE STATE<br/>show safe sequence])
    E -- No --> G([UNSAFE STATE])
```

**Features in this project**

- **Safety algorithm** with a step-by-step walkthrough of `Work`, `Need`, and `Allocation`.
- **Resource-request algorithm:** a request is validated against the process's remaining declared need and the current availability, then checked for safety of the resulting state. Outcomes are *granted*, *must wait*, *unsafe*, or *invalid*.
- **Multi-instance** resource types and a **single-instance deadlock-cycle** example.
- **Resource-allocation graph** with cycle detection. In the multi-instance case the graph uses claim (Need) edges, so a cycle there is a *warning*, not proof of deadlock.

### 3. Memory Management

| Technique | Concept | What the simulator shows |
|---|---|---|
| **Contiguous allocation** | Place each process in a free hole. **First Fit** takes the first hole that fits; **Best Fit** the smallest that fits; **Worst Fit** the largest. | Memory map, utilization, free memory, largest hole, unplaced processes |
| **Paging** | Split a process into fixed-size pages mapped to physical frames, eliminating external fragmentation. | Page and frame tables, internal fragmentation, logical-to-physical address translation |
| **Segmentation** | Split a process into variable-size logical segments (code, data, stack) with a base and limit each. | Segment placement with a chosen strategy, segment + offset translation, limit-violation faults |
| **Page replacement** | When memory is full, choose a victim page. **FIFO** evicts the oldest; **LRU** the least recently used; **Optimal** the one used farthest in the future. | Per-reference frame state, hits, faults, and replaced page |

**Example: allocation.** Holes `100 500 200 300 600`, processes `212 417 112 426`:

| Strategy | P4 (426) placed? | Memory utilization |
|---|:---:|---:|
| First Fit | No | 43.6% |
| Best Fit | **Yes** | **68.6%** |
| Worst Fit | No | 43.6% |

**Example: page replacement.** The classic 20-reference string `7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1` with 3 frames:

| Algorithm | Page faults | Hits |
|---|---:|---:|
| FIFO | 15 | 5 |
| LRU | 12 | 8 |
| Optimal | 9 | 11 |

**Belady's anomaly:** FIFO can fault *more* with more frames. Try the reference string `1 2 3 4 1 2 5 1 2 3 4 5` with 3 frames (9 faults) and then 4 frames (10 faults).

### 4. Disk Scheduling

**Concept.** Disk scheduling orders pending track requests to reduce total **seek distance**, the dominant cost on a mechanical disk.

| Algorithm | Behavior |
|---|---|
| **FCFS** | Serve requests in arrival order |
| **SSTF** | Always serve the request closest to the current head position |
| **SCAN** (elevator) | Sweep in one direction to the disk edge, then reverse |
| **C-SCAN** | Sweep in one direction to the edge, jump back to the start, sweep again (return jump counted in distance) |
| **LOOK** | Like SCAN, but reverse at the last request instead of the disk edge |
| **C-LOOK** | Like C-SCAN, but jump from the last request to the first |

**Example.** Queue `98 183 37 122 14 124 65 67`, head at `53`, disk size `200`, moving right:

| Algorithm | Total seek distance |
|---|---:|
| FCFS | 640 |
| SSTF | 236 |
| SCAN | 331 |
| C-SCAN | 382 |
| LOOK | 299 |
| C-LOOK | 322 |

### 5. Process Synchronization

**Concept.** When processes share data, access must be coordinated to avoid race conditions. The module executes a **deterministic, scripted sequence** of operations and shows the resulting state at each step.

| Technique | Problem addressed | Input format (example) |
|---|---|---|
| **Counting semaphore** | Controlled access to a limited number of resources via `wait` (P) and `signal` (V) | Initial value plus operations |
| **Producer-Consumer** (bounded buffer) | Producers must wait when the buffer is full; consumers must wait when it is empty | `P P C` |
| **Readers-Writers** | Many readers may read concurrently; a writer needs exclusive access | `R:1 W:3` |
| **Peterson's solution** | Software-only mutual exclusion for two processes using `flag[]` and `turn` | `P0:enter P1:enter P0:exit P1:exit` |

Blocked operations are queued and resume when the counterpart frees a slot or item. Impossible sequences (for example, exiting a critical section that was never entered) are rejected with a clear error.

### 6. File System Allocation

**Concept.** A file system must map files onto disk blocks. The module runs create, delete, and read operations on a block device.

| Method | Idea | Trade-off |
|---|---|---|
| **Contiguous** | A file occupies consecutive blocks | Fast sequential and direct access; suffers external fragmentation |
| **Linked** | Each block points to the next | No external fragmentation; slow random access |
| **Indexed** | An index block lists all data blocks | Efficient direct access; index overhead |

The page shows a **block map**, external fragmentation, index overhead, head jumps per read, and a **directory tree** built from file paths.

### 7. Protection and Security

- **Access matrix:** edit a matrix of domains x objects, then step through `read`, `grant`, and `revoke` requests. **Access Control Lists** (column view) and **capability lists** (row view) are derived from it.
- **POSIX permissions:** evaluate permission bits, symbolic modes, class precedence (owner, group, other), and the effect of **umask**.
- **Password strength:** entropy estimate and time-to-crack for three attacker models, plus a salted **PBKDF2** demonstration. This is practice data only and nothing is stored.

### 8. Algorithm Comparison

Runs **every** CPU scheduling, page replacement, or disk scheduling algorithm on a single input, ranks them by the chosen metric, and exports the table to **CSV**.

## System Architecture

The project follows a layered design. The algorithm layer is pure Python with no Qt dependency, which is what makes it independently testable.

```mermaid
flowchart LR
    subgraph UI["UI Layer (PySide6 + Fluent Widgets)"]
        MW[MainWindow] --> DB_[Dashboard]
        MW --> PG["Module Pages<br/>CPU - Banker's - Memory - Disk<br/>Sync - File System - Security<br/>Comparison - Task Manager"]
        PG --> CMP["Reusable Components<br/>Gantt - Tables - Transport bar"]
    end

    subgraph SVC["Services"]
        PB[PlaybackController]
        HS[HistoryService]
        CS[ComparisonService]
        ES[ExportService]
        SM[SystemMonitor]
    end

    subgraph CORE["Algorithm Layer (Qt-free)"]
        ALG["algorithms/<br/>cpu_scheduling - bankers - memory<br/>disk - synchronization<br/>filesystem - security"]
        MOD["core/<br/>models - validation"]
    end

    VIZ["visualization/<br/>charts and graph widgets"]
    SQL[("SQLite<br/>data/os_simulator.db")]

    PG -- "validated input" --> ALG
    ALG -- "result snapshots" --> PG
    ALG --- MOD
    PG --> PB
    PG --> VIZ
    PG --> HS --> SQL
    DB_ --> HS
    PG --> CS --> ES
    PG --> SM
```

**Design principles**

- **Separation of concerns:** pages gather and validate input, call the algorithm, then hand the returned *snapshots* to visualizers and the playback controller.
- **Snapshot-based simulation:** each algorithm returns an ordered list of steps, which is what lets the UI move forward and backward through a run.
- **Headless-testable core:** algorithm tests run without any display.

## Workflow

### Application workflow

```mermaid
sequenceDiagram
    actor U as User
    participant P as Module Page
    participant A as Algorithm (Qt-free)
    participant PB as PlaybackController
    participant V as Visualization
    participant H as HistoryService

    U->>P: Enter or edit input
    U->>P: Click Run
    P->>P: Validate input
    alt invalid input
        P-->>U: Show error message
    else valid input
        P->>A: simulate(input)
        A-->>P: Result + ordered step snapshots
        P->>PB: Load steps
        P->>H: Record run (module, algorithm, metrics, runtime)
        loop Play / Step / Rewind
            U->>PB: Control playback
            PB->>V: Render snapshot N
            V-->>U: Animated state
        end
    end
```

### Typical study session

```mermaid
flowchart LR
    A["Open a module<br/>(Ctrl + 1..9)"] --> B["Load sample or<br/>enter your own data"]
    B --> C[Run simulation]
    C --> D["Step through<br/>each state"]
    D --> E["Read metrics<br/>and fragments"]
    E --> F["Open Algorithm Comparison<br/>to rank alternatives"]
    F --> G["Export CSV /<br/>review dashboard history"]
```

## Getting Started

### Prerequisites

- **Python 3.10 or later** and `pip`
- A graphical desktop session to launch the GUI (the algorithm tests run headlessly)

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/soumensen411/Operating-System-Simulation-Project.git
cd Operating-System-Simulation-Project

# 2. Create and activate a virtual environment
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# Linux / macOS
source .venv/bin/activate

# 3. Install dependencies
python -m pip install --upgrade pip
python -m pip install -r requirements.txt        # application only
# or, for development (adds pytest, pytest-qt, Ruff, PyInstaller):
python -m pip install -r requirements-dev.txt
```

If PowerShell blocks activation, call the interpreter directly: `.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt`.

### Run

```bash
python main.py
```

On Windows you can also double-click **`run.bat`**. It creates the virtual environment and installs dependencies on first run, then starts the app without a console window.

### Technology stack

| Area | Technology |
|---|---|
| Language | Python 3.10+ |
| Desktop UI | PySide6 (Qt for Python), PySide6-Fluent-Widgets |
| Charts | PyQtGraph, Matplotlib, NumPy |
| Icons / system data | qtawesome, psutil |
| Persistence | SQLite (standard library) |
| Testing and linting | pytest, pytest-qt, Ruff |
| Packaging | PyInstaller |
| CI | GitHub Actions |

## Usage Guide

| Module | How to use it |
|---|---|
| **CPU Scheduling** | Edit the process table (PID, arrival, burst, priority), pick an algorithm, set the Round Robin quantum or enable preemption for Priority, then **Run simulation**. Lower priority numbers run first. |
| **Banker's Algorithm** | Edit the Allocation, Maximum, and Available matrices, then **Check safety**. Use *Submit request* to test a resource request for a chosen process. |
| **Memory Management** | Choose **Allocation**, **Paging**, **Segmentation**, or **Page replacement** from the selector. Segments use `name:size` format; page references are space-separated integers. |
| **Disk Scheduling** | Enter track requests separated by spaces or commas, set head position, disk size, and direction, then choose an algorithm. |
| **Process Synchronization** | Select a technique and supply its operation sequence (the expected format is shown on the page). |
| **File System** | Choose an allocation method and run create, delete, and read operations on the block device. |
| **Protection and Security** | Edit the access matrix and step through requests, check permission bits and umask, or test password strength. |
| **Algorithm Comparison** | Choose CPU, page replacement, or disk; run all algorithms on one input; sort by metric; export to CSV. |
| **Task Manager** | Browse the process list and CPU/memory history, and add or remove simulator-managed sample entries. |

**Keyboard shortcuts:** `Ctrl+1` to `Ctrl+9` open modules, `Ctrl+0` opens the dashboard.

## Project Structure

```text
.
├── algorithms/            # OS algorithm implementations (Qt-free)
│   ├── bankers/           #   safety check, requests, resource-allocation graph
│   ├── cpu_scheduling/    #   engine + FCFS, SJF, SRTF, Priority, Round Robin
│   ├── disk/              #   FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK
│   ├── filesystem/        #   contiguous / linked / indexed allocation, directory tree
│   ├── memory/            #   allocation, paging, segmentation, page replacement
│   ├── security/          #   access matrix, POSIX permissions, authentication
│   └── synchronization/   #   semaphore, producer-consumer, readers-writers, Peterson
├── app/                   # Application metadata and setup
├── assets/                # Images (screenshots), icons, fonts
├── core/                  # Shared data models, validation, exceptions
├── database/              # SQLite connection and schema
├── services/              # Playback, history, comparison, export, system monitor
├── styles/                # Theme, colors, and stylesheets (dark and light)
├── tests/                 # pytest suite (algorithms, architecture, UI)
├── ui/                    # Main window, dashboard, pages, reusable components
├── visualization/         # Timeline, memory, disk, resource, and performance views
├── main.py                # Desktop entry point
├── build_exe.py           # PyInstaller build script
├── run.bat                # Windows launcher
├── requirements.txt       # Runtime dependencies
└── requirements-dev.txt   # Runtime + development dependencies
```

Simulation history is stored in `data/os_simulator.db` (created on demand and local to your checkout). Set the `OSSIM_DB_PATH` environment variable to use a different file.

## Testing and Quality

The suite contains **397 tests** covering algorithms, UI wiring, playback, theming, history, and architecture rules.

```bash
pytest                 # run everything (set QT_QPA_PLATFORM=offscreen on a headless machine)
ruff check .           # lint
```

Verification approach (details in [`AUDIT_REPORT.md`](AUDIT_REPORT.md)):

- **Known-answer tests** with hand-computed expected values for each algorithm.
- **Differential testing:** each algorithm is compared with an independent naive oracle on thousands of random inputs (CPU, page replacement, memory allocation, Banker's, disk, file system, access matrix, permissions).
- **Mutation testing** of the `algorithms/` package to confirm the tests detect real defects.
- **Isolated test database** (`OSSIM_DB_PATH`) so tests never touch your real history.

GitHub Actions runs the core algorithm tests on Python 3.12 for every push and pull request.

## Building a Windows Executable

```bash
python build_exe.py
```

The script produces an **onedir** build at `dist/OS-Simulation/OS-Simulation.exe`. Distribute the whole `dist/OS-Simulation` folder (or a zip of it), not just the `.exe`.

## Platform Support

| Component | Windows | Linux |
|---|:---:|:---:|
| Algorithms and tests | Yes | Yes |
| Desktop UI (all simulation modules) | Yes | Yes (graphical session required) |
| Task Manager live system metrics | Full | Limited: relies on Windows APIs where available |

Windows is the primary target platform for the full experience.

## Limitations

- This is an **educational simulator**: it does not implement a kernel or execute real schedules.
- Synchronization modules run **deterministic scripted sequences**, not real concurrent threads.
- The Task Manager page mixes real Windows metrics (when available) with simulator-managed sample processes and illustrative values. It does not terminate real system processes.
- Disk conventions: SCAN and C-SCAN travel to the disk edge only when requests remain beyond the head; C-SCAN counts the return jump in seek distance.
- There is no command-line simulation interface; use the desktop app or import the `algorithms` modules directly from Python.

## Contributing

Contributions are welcome.

1. Fork the repository and create a feature branch.
2. Keep `algorithms/` and `core/` free of Qt imports.
3. Add or update tests in `tests/` for any logic change.
4. Run `pytest` and `ruff check .` before opening a pull request.
5. For UI changes, describe the affected page and include a screenshot.

To refresh the README images, replace the files in `assets/images/screenshots/` using the same file names.

## Author

**Soumen**, Computer Science student, aspiring data scientist.
GitHub: [@soumensen411](https://github.com/soumensen411)

## License

No license file is included in this repository yet. Add a `LICENSE` file (for example MIT) to define how others may use and contribute to the project.
