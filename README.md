# OS-Simulation

A desktop application scaffold for exploring operating system algorithms. The
project is organized into Qt-free algorithm and core packages, application
services, visualizations, and a PySide6 user interface.

## Setup

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```

## Run

```powershell
python main.py
```

## Test and lint

```powershell
pytest
ruff check .
```

Algorithm and core modules are intended to remain independent of Qt so their
tests can run in headless CI.
