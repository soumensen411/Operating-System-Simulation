"""Build script to create a standalone Windows executable (.exe) using PyInstaller.
Usage:
    python build_exe.py
"""
import subprocess
import sys


def build():
    print("Building OS-Simulation standalone executable...")
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--name=OS-Simulation",
        "--noconsole",
        "--onedir",
        "--clean",
        "--noconfirm",
        "--collect-all=qfluentwidgets",
        "--collect-all=pyqtgraph",
        "--add-data=assets;assets",
        "main.py",
    ]
    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd)
    if result.returncode == 0:
        print("\nSUCCESS! Executable created in: dist/OS-Simulation/OS-Simulation.exe")
        print("You can zip the 'dist/OS-Simulation' folder and share it with anyone!")
    else:
        print("\nBuild failed. Check the error logs above.")


if __name__ == "__main__":
    build()

