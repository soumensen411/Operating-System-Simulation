"""Segmentation: place segments contiguously (reusing the allocation strategies) and translate."""
from __future__ import annotations

from dataclasses import dataclass

from algorithms.memory.allocation import allocate


@dataclass(frozen=True)
class SegmentationResult:
    segment_table: dict[str, tuple[int, int]]     # name -> (base, limit)
    unplaced: tuple[str, ...]
    utilization: float

    def translate(self, segment: str, offset: int) -> int:
        if segment not in self.segment_table:
            raise ValueError(f"Segment '{segment}' is not in memory.")
        base, limit = self.segment_table[segment]
        if not 0 <= offset < limit:
            raise ValueError(f"Segmentation fault: offset {offset} is outside '{segment}' (limit {limit}).")
        return base + offset


def segmentation(memory_size: int, segments: list[tuple[str, int]],
                 strategy: str = "First Fit") -> SegmentationResult:
    r = allocate([memory_size], segments, strategy)
    sizes = dict(segments)
    table = {n: (a, sizes[n]) for n, a in r.allocation.items() if a is not None}
    return SegmentationResult(table, tuple(n for n, a in r.allocation.items() if a is None),
                              r.utilization)