# Operating System Simulation Studio

An interactive desktop application for learning and demonstrating operating-system concepts. Enter process, memory, disk, synchronization, or resource-allocation data; run a simulation; then step through snapshots and visualizations to see how each algorithm changes system state. It is an educational simulator, not an operating system or a tool for managing real processes.

## Contents

- [Features](#features)
- [Technology](#technology)
- [Requirements](#requirements)
- [Installation](#installation)
- [Running the application](#running-the-application)
- [Using the modules](#using-the-modules)
- [Project layout](#project-layout)
- [Simulation history and data](#simulation-history-and-data)
- [Tests and code quality](#tests-and-code-quality)
- [Build a Windows executable](#build-a-windows-executable)
- [Platform notes and limitations](#platform-notes-and-limitations)
- [Contributing](#contributing)

## Features

- **CPU scheduling:** FCFS, SJF, SRTF, Priority (preemptive or non-preemptive), and Round Robin. View the schedule as a Gantt-style timeline, inspect process-by-process completion, turnaround, waiting, and response times, and review average metrics, CPU utilization, and throughput.
- **Banker's algorithm:** check whether a resource state is safe, step through the Work/Need/Allocation calculations, inspect safe sequences, submit a resource request, and visualize resource allocation and waiting edges. The interface includes multi-instance resources and a single-instance deadlock-cycle example.
- **Memory management:** simulate First Fit, Best Fit, and Worst Fit allocation; construct page and frame tables and translate logical addresses; place segments and translate segment offsets; and compare FIFO, LRU, and Optimal page replacement with hit/fault counts and step-by-step frame playback.
- **Disk scheduling:** compare FCFS, SSTF, SCAN, C-SCAN, LOOK, and C-LOOK using a configurable request queue, initial head position, disk size, and direction. Review total and average seek distance while stepping through the head movement.
- **Process synchronization:** explore counting semaphores, the bounded-buffer Producer–Consumer problem, Readers–Writers, and Peterson's solution. Playback shows each operation and the related queue, buffer, lock, or semaphore state.
- **Task Manager-style view:** inspect a process table and rolling CPU/memory performance charts, filter the displayed process list, and add or remove simulator-managed sample processes.
- **Dashboard and history:** see recent runs, algorithm usage, daily activity, and simulation runtimes. Results are stored locally in SQLite.
- **Playback controls:** supported simulations expose step navigation and play/pause controls to make intermediate states inspectable.

- **File system:** run create, delete, and read operations on a block device with contiguous, linked, or indexed allocation. A block map shows where every file lands, with external fragmentation, index overhead, and head jumps per read, plus a directory tree built from the file paths.
- **Protection and security:** edit an access-control matrix and step through read, grant, and revoke requests, with access lists and capability lists derived from it; check POSIX-style permission bits and umask results; and estimate password strength with a salted PBKDF2 demonstration. Practice data only, nothing is stored.
- **Algorithm comparison:** run every CPU scheduling, page replacement, or disk scheduling algorithm on one input, rank them by any metric, and export the table to CSV.
- **Dashboard:** a run trace with one lane per module, headline metrics, and quick launch cards. `Ctrl+1` to `Ctrl+9` open a module and `Ctrl+0` returns to the dashboard.

## Technology

- **Language:** Python 3.10 or later
- **Desktop UI:** PySide6 and QFluentWidgets
- **Charts and numerical display:** PyQtGraph, Matplotlib, and NumPy
- **Persistence:** SQLite (Python standard library)
- **Tests and linting:** pytest, pytest-qt, and Ruff
- **Packaging:** PyInstaller

## Requirements

- Python **3.10+** and `pip`.
- Windows is the intended platform for the full desktop application. In particular, the Task Manager-style system monitor uses Windows APIs through `ctypes` and imports `winreg`.
- A graphical desktop session is required to launch the GUI. The algorithm tests are designed to run headlessly.

## Installation

From the repository root, create and activate a virtual environment, then install the development dependencies (which include the runtime requirements):

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

If PowerShell prevents environment activation, either adjust your local execution policy or use the environment's interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

For an application-only installation, install `requirements.txt` instead. `requirements-dev.txt` includes those runtime packages plus pytest, pytest-qt, Ruff, and PyInstaller.

## Running the application

With the virtual environment active:

```powershell
python main.py
```

On Windows, `run.bat` is also provided. It creates a `.venv` and installs `requirements.txt` if that environment does not exist, then starts the application without opening a console window:

```bat
run.bat
```

The main window opens on the dashboard. Select a module from the navigation, edit its inputs, and run a simulation. The pages provide sample values and validation messages to help you get started.

## Using the modules

### CPU Scheduling

The sample process table can be edited or reset, and processes can be added or removed. Choose an algorithm, configure the Round Robin quantum when applicable, or enable preemption for Priority scheduling. The results include an animated timeline and per-process and aggregate statistics. Lower numeric priority values are treated as higher priority by the scheduling engine.

### Banker's Algorithm

Edit the Allocation, Maximum, and Available matrices, then run a safety check. Use the playback controls to follow each process evaluation and see the resulting safe sequence, if one exists. Resource requests are checked against the process's remaining declared need, current availability, and the safety of the resulting state.

### Memory Management

Choose one of the four techniques from the page selector:

- **Allocation:** enter free-hole and process sizes and select First Fit, Best Fit, or Worst Fit. The page animates placements and reports utilization, remaining free memory, largest hole, and unplaced processes.
- **Paging:** provide process size, page size, frame count, and any already occupied frames. Inspect the page/frame tables, internal fragmentation, and utilization; use address translation to map a logical address.
- **Segmentation:** provide a memory size and named `name:size` segments, select an allocation strategy, and optionally translate a segment plus offset.
- **Page replacement:** enter a page-reference string, frame count, and FIFO, LRU, or Optimal. Step through each reference to see hits, faults, and replaced pages.

### Disk Scheduling

Enter track requests separated by spaces or commas, set the starting head and disk size, choose the scan direction where relevant, and select FCFS, SSTF, SCAN, C-SCAN, LOOK, or C-LOOK. Playback displays the service order and seek distance for each step.

### Process Synchronization

Select a technique and supply its operation sequence. The input format is shown on the page; examples include `P P C` for Producer–Consumer, `R:1 W:3` for Readers–Writers, and `P0:enter P1:enter` for Peterson's solution. The displayed sequence is a deterministic educational model of the supplied operations, not a real concurrent workload.

### Task Manager-style view

The Processes tab shows a filterable list and supports adding or removing entries maintained by the simulator. The Performance tab shows CPU and memory history. This page is for demonstration: it does not provide general-purpose operating-system process control, and simulated process entries are not real Windows processes.

## Project layout

```text
.
├── algorithms/       # Operating-system algorithm implementations, independent of Qt
│   ├── bankers/      # Safety checks, requests, and safe-sequence logic
│   ├── cpu_scheduling/ # Scheduling engine and policies
│   ├── disk/         # Disk-head scheduling algorithms
│   ├── filesystem/   # Block allocation and directory tree
│   ├── security/     # Access matrix, permissions, password strength
│   ├── memory/       # Allocation, paging, segmentation, page replacement
│   └── synchronization/ # Semaphore and classic synchronization simulations
├── app/              # Application metadata and setup
├── assets/           # UI assets
├── core/             # Shared data models, validation, and exceptions
├── database/         # SQLite connection/schema setup
├── services/         # Simulation history, playback, and system monitoring
├── styles/           # Theme, colors, and application stylesheets
├── tests/            # pytest tests for algorithms, architecture, and UI
├── ui/               # Main window, dashboard, components, and module pages
├── visualization/    # Timeline, memory, disk, resource, and performance views
├── main.py           # Desktop application entry point
├── requirements.txt  # Runtime dependencies
└── requirements-dev.txt # Runtime plus development dependencies
```

### Architecture

`main.py` creates the Qt application, applies the dark theme, and opens `ui.main_window.MainWindow`. The window assembles the dashboard and module pages. UI pages collect and validate inputs, call the corresponding implementation in `algorithms/`, then pass the returned result snapshots to visualization widgets and `services/playback_controller.py`. The `algorithms/` and `core/` packages are intended to remain independent of Qt so their logic can be tested in headless environments.

## Simulation history and data

Simulation runs are recorded by `services/history_service.py` in a local SQLite database at:

```text
data/os_simulator.db
```

The database is created on demand. History includes the module and algorithm, serialized input and metrics, execution time, and timestamp. The dashboard reads this data to populate recent-run tables and activity charts. The database is local to the checkout; do not commit personal run history unless you explicitly intend to share it.

## Tests and code quality

Tests use a throwaway history database (`OSSIM_DB_PATH`, set in `tests/conftest.py`), so running them never touches your real `data/os_simulator.db`. Headless runs need `QT_QPA_PLATFORM=offscreen`. See `AUDIT_REPORT.md` for the verification report.

Install `requirements-dev.txt`, then run from the repository root:

```powershell
pytest
ruff check .
```

The pytest configuration discovers `tests/test_*.py`. The GitHub Actions CI workflow runs the core algorithm tests on Python 3.12 without installing the desktop UI dependencies:

```bash
python -m pytest tests/test_cpu_scheduling.py tests/test_bankers.py tests/test_memory.py tests/test_disk.py tests/test_synchronization.py
```

## Build a Windows executable

With the development dependencies installed, build the PyInstaller distribution with:

```powershell
python build_exe.py
```

On success, the executable is created at `dist/OS-Simulation/OS-Simulation.exe`. The script builds an **onedir** distribution; share the complete `dist/OS-Simulation` folder (or a zip of that folder), not only the executable.

## Platform notes and limitations

- The project is an educational simulator and does not implement a kernel, execute simulated CPU schedules, or control actual operating-system resource allocation.
- The Task Manager-style page combines Windows system metrics (when the APIs are available) with simulator-managed process entries and illustrative values. Its process controls do not terminate arbitrary system processes.
- The full GUI is intended for Windows. The algorithm-focused test suite is the most portable part of the project and avoids starting the GUI.
- The Task Manager reads Windows-only system data, so it needs Windows to run.
- This project has no documented command-line simulation interface; run simulations through the desktop application or call algorithm modules from Python code.

## Contributing

Contributions are welcome. For changes to simulation logic, keep the algorithms and shared models free of Qt dependencies where practical, add or update focused tests in `tests/`, and run `pytest` and `ruff check .` before opening a pull request. For UI changes, include a clear description of the affected page and any platform assumptions.
