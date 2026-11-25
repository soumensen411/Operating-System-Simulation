"""Disk scheduling algorithms.

Exports
-------
ALGORITHMS : tuple of supported algorithm names.
simulate_disk : unified dispatcher for all disk scheduling algorithms.
"""
from __future__ import annotations

from algorithms.disk.clook import disk_clook
from algorithms.disk.cscan import disk_cscan
from algorithms.disk.fcfs import disk_fcfs
from algorithms.disk.look import disk_look
from algorithms.disk.scan import disk_scan
from algorithms.disk.sstf import disk_sstf
from core.models import DiskResult

ALGORITHMS = ("FCFS", "SSTF", "SCAN", "C-SCAN", "LOOK", "C-LOOK")

_DISPATCH = {
    "FCFS": disk_fcfs,
    "SSTF": disk_sstf,
    "SCAN": disk_scan,
    "C-SCAN": disk_cscan,
    "LOOK": disk_look,
    "C-LOOK": disk_clook,
}


def simulate_disk(
    requests: list[int],
    head: int,
    algorithm: str,
    direction: str = "right",
    disk_size: int = 200,
) -> DiskResult:
    """Run the named disk scheduling algorithm and return a DiskResult.

    Parameters
    ----------
    requests : list[int]
        Sequence of requested track numbers.
    head : int
        Initial head position.
    algorithm : str
        One of ``ALGORITHMS``.
    direction : str
        ``"right"`` (toward higher tracks) or ``"left"``.
    disk_size : int
        Total number of tracks (0 … disk_size-1).
    """
    if algorithm not in _DISPATCH:
        raise ValueError(f"Unknown algorithm: {algorithm}")
    if not requests:
        raise ValueError("At least one request is required.")
    if direction not in ("left", "right"):
        raise ValueError("Direction must be 'left' or 'right'.")
    if disk_size < 1:
        raise ValueError("Disk size must be at least 1 track.")
    if not 0 <= head < disk_size:
        raise ValueError(f"Head position {head} is outside the disk (0 to {disk_size - 1}).")
    bad = [t for t in requests if not 0 <= t < disk_size]
    if bad:
        raise ValueError(f"Track {bad[0]} is outside the disk (0 to {disk_size - 1}).")
    return _DISPATCH[algorithm](requests, head, direction=direction, disk_size=disk_size)
