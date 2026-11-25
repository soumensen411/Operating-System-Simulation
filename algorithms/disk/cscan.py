"""C-SCAN (circular SCAN) disk scheduling."""
from __future__ import annotations

from algorithms.disk.common import split_at_head
from core.models import DiskResult, DiskStep


def disk_cscan(
    requests: list[int],
    head: int,
    *,
    direction: str = "right",
    disk_size: int = 200,
) -> DiskResult:
    """Sweep in one direction only, then jump to the other end and keep sweeping.

    The head runs to the physical edge (``disk_size - 1`` going right, ``0`` going left),
    returns to the opposite edge, and continues in the same direction. Both the run to the
    edge and the return jump are counted in the seek distance, because the arm really
    travels that far. Requests are only served on the sweep.
    """
    sequence: list[int] = []
    seek_distances: list[int] = []
    steps: list[DiskStep] = []
    pending = list(requests)
    served: list[int] = []
    current = head

    left, right = split_at_head(requests, head, direction)
    left, right = sorted(left), sorted(right)
    last = disk_size - 1

    if direction == "right":
        first, edge, jump_to, second = right, last, 0, left
    else:
        first, edge, jump_to, second = sorted(left, reverse=True), 0, last, sorted(
            right, reverse=True)

    def move(track: int, is_request: bool) -> None:
        nonlocal current
        seek = abs(current - track)
        if is_request:
            pending.remove(track)
            served.append(track)
        steps.append(DiskStep(current, track, seek, list(pending), list(served)))
        sequence.append(track)
        seek_distances.append(seek)
        current = track

    for track in first:
        move(track, True)
    if second:
        move(edge, False)          # run to the edge
        move(jump_to, False)       # return to the opposite edge
        for track in second:
            move(track, True)

    total = sum(seek_distances)
    avg = total / len(seek_distances) if seek_distances else 0.0
    return DiskResult("C-SCAN", sequence, seek_distances, total, avg, steps)
