"""SCAN (Elevator) disk scheduling."""
from __future__ import annotations

from algorithms.disk.common import split_at_head
from core.models import DiskResult, DiskStep


def disk_scan(
    requests: list[int],
    head: int,
    *,
    direction: str = "right",
    disk_size: int = 200,
) -> DiskResult:
    """Move in ``direction``, serve requests, go to the disk edge, then reverse.

    The head always travels to the physical boundary (0 or disk_size-1) before
    reversing.  The boundary travel is included in the total seek distance
    even though the boundary itself may not be an actual request.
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
        first_pass = right
        boundary = disk_size - 1
        second_pass = left
    else:
        first_pass = left
        boundary = 0
        second_pass = right

    def _serve(track: int) -> None:
        nonlocal current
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

    # First pass: serve requests in the current direction.
    for track in first_pass:
        _serve(track)

    # Move head to boundary if there are requests in the opposite direction.
    # The boundary travel cost is added to the seek of the first request
    # after reversal: we record the head position as the boundary so that
    # the step correctly shows the head at the boundary.
    if second_pass:
        # Add boundary travel to total seek.
        boundary_seek = abs(current - boundary)
        seek_distances.append(boundary_seek)
        # Record a step for the boundary visit (not a request, but shows head movement).
        steps.append(DiskStep(
            head_pos=current,
            target=boundary,
            seek=boundary_seek,
            pending=list(pending_list),
            served=list(served),
        ))
        sequence.append(boundary)
        current = boundary

    # Second pass: serve requests in the reverse direction.
    for track in second_pass:
        _serve(track)

    total = sum(seek_distances)
    avg = total / len(seek_distances) if seek_distances else 0.0

    return DiskResult(
        algorithm="SCAN",
        sequence=sequence,
        seek_distances=seek_distances,
        total_seek=total,
        avg_seek=avg,
        steps=steps,
    )
