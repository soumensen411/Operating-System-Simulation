"""Paging: page table, frame table, internal fragmentation, address translation."""
from __future__ import annotations

from dataclasses import dataclass
from math import ceil


@dataclass(frozen=True)
class PagingResult:
    process_size: int
    page_size: int
    num_pages: int
    page_table: dict[int, int]                 # page -> frame
    frame_table: tuple[str | None, ...]        # per frame: "page k", "other", or None (free)
    internal_fragmentation: int
    utilization: float                         # % of frames in use

    def translate(self, logical: int) -> int:
        """Logical address -> physical address, or ValueError if outside the process."""
        if not 0 <= logical < self.process_size:
            raise ValueError(f"Logical address {logical} is outside the process (size {self.process_size}).")
        page, offset = divmod(logical, self.page_size)
        return self.page_table[page] * self.page_size + offset


def paging(process_size: int, page_size: int, total_frames: int,
           occupied: frozenset[int] = frozenset()) -> PagingResult:
    if process_size <= 0 or page_size <= 0 or total_frames <= 0:
        raise ValueError("Process size, page size and frame count must be positive.")
    if any(not 0 <= f < total_frames for f in occupied):
        raise ValueError("An occupied frame number is outside memory.")
    pages = ceil(process_size / page_size)
    free = [f for f in range(total_frames) if f not in occupied]
    if len(free) < pages:
        raise ValueError(f"Not enough free frames: need {pages}, only {len(free)} free.")
    table = {p: free[p] for p in range(pages)}
    frames: list[str | None] = [("other" if f in occupied else None) for f in range(total_frames)]
    for p, f in table.items():
        frames[f] = f"page {p}"
    return PagingResult(process_size, page_size, pages, table, tuple(frames),
                        pages * page_size - process_size,
                        100.0 * (len(occupied) + pages) / total_frames)