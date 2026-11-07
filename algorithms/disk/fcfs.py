"""First-Come, First-Served disk scheduling."""
from __future__ import annotations

from core.models import DiskStep, DiskResult


def disk_fcfs(
    requests: list[int],
    head: int,
    *,
    direction: str = "right",
    disk_size: int = 200,
) -> DiskResult:
    """Serve requests in the exact order they arrive.

    ``direction`` and ``disk_size`` are accepted for API consistency
    but are not used by FCFS.
    """
    sequence: list[int] = []
    seek_distances: list[int] = []
    steps: list[DiskStep] = []

    pending = list(requests)          # copy – will be mutated
    served: list[int] = []
    current = head

    for track in requests:
        seek = abs(current - track)
        pending.remove(track)
        served.append(track)

        steps.append(DiskStep(
            head_pos=current,
            target=track,
            seek=seek,
            pending=list(pending),
            served=list(served),
        ))

        sequence.append(track)
        seek_distances.append(seek)
        current = track

    total = sum(seek_distances)
    avg = total / len(seek_distances) if seek_distances else 0.0

    return DiskResult(
        algorithm="FCFS",
        sequence=sequence,
        seek_distances=seek_distances,
        total_seek=total,
        avg_seek=avg,
        steps=steps,
    )
