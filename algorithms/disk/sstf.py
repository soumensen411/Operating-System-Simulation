"""Shortest Seek Time First disk scheduling."""
from __future__ import annotations

from core.models import DiskResult, DiskStep


def disk_sstf(
    requests: list[int],
    head: int,
    *,
    direction: str = "right",
    disk_size: int = 200,
) -> DiskResult:
    """Always move to the nearest pending request.

    Ties are broken by choosing the lower track number.
    ``direction`` and ``disk_size`` are accepted for API consistency
    but are not used by SSTF.
    """
    sequence: list[int] = []
    seek_distances: list[int] = []
    steps: list[DiskStep] = []

    pending = list(requests)
    served: list[int] = []
    current = head

    while pending:
        # Pick the nearest track; on tie, prefer the lower track number.
        nearest = min(pending, key=lambda t: (abs(t - current), t))
        seek = abs(current - nearest)
        pending.remove(nearest)
        served.append(nearest)

        steps.append(DiskStep(
            head_pos=current,
            target=nearest,
            seek=seek,
            pending=list(pending),
            served=list(served),
        ))

        sequence.append(nearest)
        seek_distances.append(seek)
        current = nearest

    total = sum(seek_distances)
    avg = total / len(seek_distances) if seek_distances else 0.0

    return DiskResult(
        algorithm="SSTF",
        sequence=sequence,
        seek_distances=seek_distances,
        total_seek=total,
        avg_seek=avg,
        steps=steps,
    )
