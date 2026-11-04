"""Shared immutable data types for simulations (no Qt imports)."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Process:
    pid: str
    arrival: int
    burst: int
    priority: int = 0


@dataclass(frozen=True)
class Segment:
    """One contiguous CPU interval. pid is None for idle time."""
    pid: str | None
    start: int
    end: int


@dataclass(frozen=True)
class CpuStep:
    """Immutable snapshot taken at the start of each segment."""
    time: int
    running: str | None            # None = CPU idle
    ready_queue: tuple[str, ...]   # in dispatch order at this moment
    remaining: dict[str, int]
    completed: tuple[str, ...]
    context_switch: bool           # True if running differs from previous process


@dataclass(frozen=True)
class ProcessStats:
    pid: str
    completion: int
    turnaround: int
    waiting: int
    response: int


@dataclass(frozen=True)
class CpuResult:
    algorithm: str
    segments: list[Segment]
    steps: list[CpuStep]
    stats: list[ProcessStats]
    metrics: dict[str, float] = field(default_factory=dict)