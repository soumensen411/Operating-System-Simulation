"""SQLite connection and schema. All queries elsewhere use ? parameters."""
import os
import sqlite3
from pathlib import Path

# OSSIM_DB_PATH lets tests and scripts use a throwaway database instead of the real history.
DB_PATH = Path(os.environ.get("OSSIM_DB_PATH")
               or Path(__file__).resolve().parent.parent / "data" / "os_simulator.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS simulations (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    module     TEXT NOT NULL,
    algorithm  TEXT NOT NULL,
    inputs     TEXT NOT NULL,
    metrics    TEXT NOT NULL,
    exec_ms    REAL NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE INDEX IF NOT EXISTS idx_sim_created ON simulations(created_at);
CREATE TABLE IF NOT EXISTS saved_configs (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    module     TEXT NOT NULL,
    name       TEXT NOT NULL,
    data       TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
"""


def connect(path: Path | str = DB_PATH) -> sqlite3.Connection:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    return conn