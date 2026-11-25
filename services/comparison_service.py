"""Run several algorithms on the same input and rank them (no Qt)."""
from __future__ import annotations

from dataclasses import dataclass

from algorithms.cpu_scheduling.engine import simulate
from algorithms.disk import ALGORITHMS as DISK_ALGOS
from algorithms.disk import simulate_disk
from algorithms.memory.page_replacement import ALGORITHMS as PAGE_ALGOS
from algorithms.memory.page_replacement import simulate_pages
from core.models import Process


@dataclass(frozen=True)
class Column:
    key: str
    label: str
    decimals: int = 2
    lower_is_better: bool = True


@dataclass(frozen=True)
class Comparison:
    title: str
    columns: tuple[Column, ...]
    rows: tuple[tuple[str, dict[str, float]], ...]      # (algorithm, values)

    def best(self, key: str) -> set[str]:
        """Algorithms that tie for the best value of a column."""
        col = next(c for c in self.columns if c.key == key)
        vals = [(name, v[key]) for name, v in self.rows]
        target = (min if col.lower_is_better else max)(v for _, v in vals)
        return {n for n, v in vals if abs(v - target) < 1e-9}

    def table(self) -> tuple[list[str], list[list[str]]]:
        header = ["Algorithm"] + [c.label for c in self.columns]
        body = [[name] + [f"{v[c.key]:.{c.decimals}f}" for c in self.columns]
                for name, v in self.rows]
        return header, body


CPU_COLUMNS = (
    Column("avg_waiting", "Avg waiting"),
    Column("avg_turnaround", "Avg turnaround"),
    Column("avg_response", "Avg response"),
    Column("cpu_utilization", "CPU utilization %", 1, False),
    Column("throughput", "Throughput", 3, False),
)


def compare_cpu(procs: list[Process], quantum: int = 2) -> Comparison:
    runs = [("FCFS", {}), ("SJF", {}), ("SRTF", {}), ("Priority", {}),
            ("Priority (P)", {"preemptive": True}), ("RR", {"quantum": quantum})]
    rows = []
    for name, kw in runs:
        algo = "Priority" if name.startswith("Priority") else name
        res = simulate(procs, algo, **kw)
        rows.append((name, {c.key: res.metrics[c.key] for c in CPU_COLUMNS}))
    return Comparison("CPU scheduling", CPU_COLUMNS, tuple(rows))


PAGE_COLUMNS = (
    Column("faults", "Page faults", 0),
    Column("hits", "Hits", 0, False),
    Column("hit_ratio", "Hit ratio %", 1, False),
)


def compare_pages(refs: list[int], frames: int) -> Comparison:
    rows = []
    for name in PAGE_ALGOS:
        res = simulate_pages(refs, frames, name)
        rows.append((name, {"faults": float(res.faults), "hits": float(res.hits),
                            "hit_ratio": res.hit_ratio * 100}))
    return Comparison("Page replacement", PAGE_COLUMNS, tuple(rows))


DISK_COLUMNS = (
    Column("total_seek", "Total seek", 0),
    Column("avg_seek", "Avg seek per move", 1),
)


def compare_disk(requests: list[int], head: int, disk_size: int,
                 direction: str = "right") -> Comparison:
    rows = []
    for name in DISK_ALGOS:
        res = simulate_disk(requests, head, name, direction=direction, disk_size=disk_size)
        rows.append((name, {"total_seek": float(res.total_seek), "avg_seek": res.avg_seek}))
    return Comparison("Disk head movement", DISK_COLUMNS, tuple(rows))
