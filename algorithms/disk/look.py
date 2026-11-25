"""LOOK disk scheduling."""
from __future__ import annotations

from algorithms.disk.common import split_at_head
from core.models import DiskResult, DiskStep


def disk_look(
    requests: list[int],
    head: int,
    *,
    direction: str = "right",
    disk_size: int = 200,
) -> DiskResult:
    """Like SCAN but reverses at the last request in each direction (no boundary).

    ``disk_size`` is accepted for API consistency but is not used by LOOK.
    """
    sequence: list[int] = []
    seek_distances: list[int] = []
    steps: list[DiskStep] = []

    pending_list = list(requests)
    served: list[int] = []
    current = head

    left, right = split_at_head(requests, head, direction)
    left, right = sorted(left, reverse=True), sorted(right)

    if direction == "right":
        ordered = right + left          # serve right ascending, then left descending
    else:
        ordered = left + right          # serve left descending, then right ascending

    for track in ordered:
        seek = abs(current - track)
        pending_list.remove(track)
        served.append(track)

        steps.append(DiskStep(
            head_pos=current,
            target=track,
            seek=seek,
            pending=list(pending_list),
            served=list(served),
        ))

        sequence.append(track)
        seek_distances.append(seek)
        current = track

    total = sum(seek_distances)
    avg = total / len(seek_distances) if seek_distances else 0.0

    return DiskResult(
        algorithm="LOOK",
        sequence=sequence,
        seek_distances=seek_distances,
        total_seek=total,
        avg_seek=avg,
        steps=steps,
    )
