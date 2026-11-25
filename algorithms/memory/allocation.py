"""First/Best/Worst fit over fixed holes. A hole is split when a process is placed in it;
adjacent free holes are NOT merged (they are separate partitions)."""
from __future__ import annotations

from dataclasses import dataclass

STRATEGIES = ("First Fit", "Best Fit", "Worst Fit")


@dataclass(frozen=True)
class MemBlock:
    start: int
    size: int
    pid: str | None          # None = free


@dataclass(frozen=True)
class AllocStep:
    pid: str
    size: int
    start: int | None        # None = could not be placed
    layout: tuple[MemBlock, ...]
    note: str


@dataclass(frozen=True)
class AllocResult:
    strategy: str
    steps: list[AllocStep]
    layout: tuple[MemBlock, ...]
    allocation: dict[str, int | None]    # pid -> start address
    utilization: float                   # % of total memory allocated
    free_total: int
    largest_hole: int


def allocate(holes: list[int], processes: list[tuple[str, int]], strategy: str) -> AllocResult:
    if strategy not in STRATEGIES:
        raise ValueError(f"Unknown strategy: {strategy}")
    if not holes or any(h <= 0 for h in holes):
        raise ValueError("Hole sizes must be positive whole numbers.")
    if any(s <= 0 for _, s in processes):
        raise ValueError("Process sizes must be positive whole numbers.")
    if len({pid for pid, _ in processes}) != len(processes):
        raise ValueError("Process names must be unique.")

    layout: list[MemBlock] = []
    pos = 0
    for h in holes:
        layout.append(MemBlock(pos, h, None))
        pos += h
    total = pos
    steps: list[AllocStep] = []
    allocation: dict[str, int | None] = {}

    for pid, size in processes:
        fits = [(i, b) for i, b in enumerate(layout) if b.pid is None and b.size >= size]
        if not fits:
            allocation[pid] = None
            steps.append(AllocStep(pid, size, None, tuple(layout),
                                   f"{pid} ({size}): no free hole is large enough."))
            continue
        if strategy == "First Fit":
            idx = fits[0][0]
        elif strategy == "Best Fit":
            idx = min(fits, key=lambda f: (f[1].size, f[0]))[0]
        else:
            idx = min(fits, key=lambda f: (-f[1].size, f[0]))[0]
        b = layout[idx]
        layout[idx] = MemBlock(b.start, size, pid)
        if b.size > size:
            layout.insert(idx + 1, MemBlock(b.start + size, b.size - size, None))
        allocation[pid] = b.start
        steps.append(AllocStep(pid, size, b.start, tuple(layout),
                               f"{pid} ({size}) placed at {b.start} in the hole of size {b.size}."))

    used = sum(b.size for b in layout if b.pid)
    free = [b.size for b in layout if b.pid is None]
    return AllocResult(strategy, steps, tuple(layout), allocation, 100.0 * used / total,
                       sum(free), max(free, default=0))