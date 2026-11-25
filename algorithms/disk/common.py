"""Helpers shared by the sweeping disk algorithms."""
from __future__ import annotations


def split_at_head(requests: list[int], head: int, direction: str) -> tuple[list[int], list[int]]:
    """Return ``(left, right)`` of the head, unsorted.

    A request exactly at the head belongs to the side swept first, so it is served at once
    (seek 0) instead of after a full sweep and return.
    """
    if direction == "left":
        return [t for t in requests if t <= head], [t for t in requests if t > head]
    return [t for t in requests if t < head], [t for t in requests if t >= head]
