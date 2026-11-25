"""FIFO, LRU and Optimal page replacement with one snapshot per page reference.
Victims are replaced in place (same frame slot). Optimal ties go to the lowest slot."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass

ALGORITHMS = ("FIFO", "LRU", "Optimal")


@dataclass(frozen=True)
class PageStep:
    index: int
    page: int
    frames: tuple[int | None, ...]
    hit: bool
    replaced: int | None        # page evicted by this reference, if any
    faults: int                 # running totals
    hits: int


@dataclass(frozen=True)
class PageResult:
    algorithm: str
    steps: list[PageStep]
    faults: int
    hits: int
    hit_ratio: float
    fault_ratio: float


def simulate_pages(refs: list[int], frames: int, algo: str) -> PageResult:
    if algo not in ALGORITHMS:
        raise ValueError(f"Unknown algorithm: {algo}")
    if not refs:
        raise ValueError("The page reference string is empty.")
    if any(r < 0 for r in refs):
        raise ValueError("Page numbers cannot be negative.")
    if frames < 1:
        raise ValueError("At least one frame is required.")

    slots: list[int | None] = [None] * frames
    order: deque[int] = deque()
    last_used: dict[int, int] = {}
    steps: list[PageStep] = []
    faults = hits = 0

    def next_use(page: int, after: int) -> float:
        for k in range(after + 1, len(refs)):
            if refs[k] == page:
                return k
        return float("inf")

    for i, pg in enumerate(refs):
        replaced = None
        if pg in slots:
            hit = True
            hits += 1
        else:
            hit = False
            faults += 1
            if None in slots:
                slot = slots.index(None)
            else:
                if algo == "FIFO":
                    victim = order.popleft()
                elif algo == "LRU":
                    victim = min(slots, key=lambda p: last_used[p])
                else:
                    victim = max(slots, key=lambda p: (next_use(p, i), -slots.index(p)))
                slot, replaced = slots.index(victim), victim
            slots[slot] = pg
            if algo == "FIFO":
                order.append(pg)
        last_used[pg] = i
        steps.append(PageStep(i, pg, tuple(slots), hit, replaced, faults, hits))

    n = len(refs)
    return PageResult(algo, steps, faults, hits, hits / n, faults / n)