"""Disk scheduling algorithms.

Exports
-------
ALGORITHMS : tuple of supported algorithm names.
simulate_disk : unified dispatcher for all disk scheduling algorithms.
"""
from __future__ import annotations

from algorithms.disk.fcfs import disk_fcfs
from algorithms.disk.sstf import disk_sstf
from algorithms.disk.scan import disk_scan
from algorithms.disk.look import disk_look
from core.models import DiskResult

ALGORITHMS = ("FCFS", "SSTF", "SCAN", "LOOK")

_DISPATCH = {
    "FCFS": disk_fcfs,
    "SSTF": disk_sstf,
    "SCAN": disk_scan,
    "LOOK": disk_look,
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
    return _DISPATCH[algorithm](requests, head, direction=direction, disk_size=disk_size)
