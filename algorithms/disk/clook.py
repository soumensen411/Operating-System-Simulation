"""C-LOOK (circular LOOK) disk scheduling."""
from __future__ import annotations

from algorithms.disk.common import split_at_head
from core.models import DiskResult, DiskStep


def disk_clook(
    requests: list[int],
    head: int,
    *,
    direction: str = "right",
    disk_size: int = 200,
) -> DiskResult:
    """Like C-SCAN, but the arm only travels as far as the last request in each sweep.

    After the final request in the sweep direction the head jumps straight to the furthest
    request on the other side. That jump is counted in the seek distance.
    ``disk_size`` is accepted for API consistency but is not used.
    """
    left, right = split_at_head(requests, head, direction)
    left, right = sorted(left), sorted(right)
    if direction == "right":
        ordered = right + left
    else:
        ordered = sorted(left, reverse=True) + sorted(right, reverse=True)

    sequence: list[int] = []
    seek_distances: list[int] = []
    steps: list[DiskStep] = []
    pending = list(requests)
    served: list[int] = []
    current = head

    for track in ordered:
        seek = abs(current - track)
        pending.remove(track)
        served.append(track)
        steps.append(DiskStep(current, track, seek, list(pending), list(served)))
        sequence.append(track)
        seek_distances.append(seek)
        current = track

    total = sum(seek_distances)
    avg = total / len(seek_distances) if seek_distances else 0.0
    return DiskResult("C-LOOK", sequence, seek_distances, total, avg, steps)
