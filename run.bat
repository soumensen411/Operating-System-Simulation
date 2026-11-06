@echo off
title OS Simulation
cd /d "%~dp0"

echo Checking Python environment...
if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    python -m venv .venv
    echo Installing dependencies...
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
)

echo Starting Operating System Simulator...
start "" ".\.venv\Scripts\pythonw.exe" main.py
exit

