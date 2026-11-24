"""Stores and aggregates simulation history (single source for the dashboard)."""
import json
from pathlib import Path

from database.database import DB_PATH, connect


class HistoryService:
    def __init__(self, db_path: Path | str | None = None):
        self.path = Path(db_path or DB_PATH)
        self._conn = connect(self.path)

    def record(self, module: str, algorithm: str, inputs: dict,
               metrics: dict, exec_ms: float) -> None:
        with self._conn:
            self._conn.execute(
                "INSERT INTO simulations(module, algorithm, inputs, metrics, exec_ms) "
                "VALUES (?, ?, ?, ?, ?)",
                (module, algorithm, json.dumps(inputs), json.dumps(metrics), exec_ms))

    def _all(self, sql: str, args: tuple = ()) -> list[tuple]:
        return [tuple(r) for r in self._conn.execute(sql, args).fetchall()]

    def clear(self) -> None:
        """Delete every stored simulation (saved configurations are kept)."""
        with self._conn:
            self._conn.execute("DELETE FROM simulations")

    def total(self) -> int:
        return self._all("SELECT COUNT(*) FROM simulations")[0][0]

    def avg_exec_ms(self) -> float:
        return self._all("SELECT AVG(exec_ms) FROM simulations")[0][0] or 0.0

    def recent(self, limit: int = 8) -> list[tuple]:
        return self._all("SELECT created_at, module, algorithm, exec_ms FROM simulations "
                         "ORDER BY id DESC LIMIT ?", (limit,))

    def algorithm_usage(self, limit: int = 8) -> list[tuple[str, int]]:
        return self._all("SELECT algorithm, COUNT(*) c FROM simulations "
                         "GROUP BY algorithm ORDER BY c DESC, algorithm LIMIT ?", (limit,))

    def module_usage(self) -> list[tuple[str, int]]:
        return self._all("SELECT module, COUNT(*) c FROM simulations "
                         "GROUP BY module ORDER BY c DESC")

    def daily_counts(self, days: int = 14) -> list[tuple[str, int]]:
        return self._all("SELECT date(created_at) d, COUNT(*) FROM simulations "
                         "WHERE created_at >= datetime('now', 'localtime', ?) "
                         "GROUP BY d ORDER BY d", (f"-{days} days",))

    def today_count(self) -> int:
        return self._all("SELECT COUNT(*) FROM simulations "
                         "WHERE date(created_at) = date('now', 'localtime')")[0][0]

    def min_exec_ms(self) -> float:
        return self._all("SELECT MIN(exec_ms) FROM simulations")[0][0] or 0.0

    def recent_runs(self, limit: int = 60) -> list[tuple[str, str, float, str]]:
        """Newest ``limit`` runs, oldest first: (module, algorithm, exec_ms, created_at)."""
        rows = self._all("SELECT module, algorithm, exec_ms, created_at FROM simulations "
                         "ORDER BY id DESC LIMIT ?", (limit,))
        return rows[::-1]

    def exec_times(self, limit: int = 30) -> list[float]:
        rows = self._all("SELECT exec_ms FROM simulations ORDER BY id DESC LIMIT ?", (limit,))
        return [r[0] for r in reversed(rows)]


_instance: HistoryService | None = None


def get_history() -> HistoryService:
    """Shared instance, created lazily so importing never touches the disk."""
    global _instance
    if _instance is None:
        _instance = HistoryService()
    return _instance