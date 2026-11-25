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


# ── Synchronization models ─────────────────────────────────────────

@dataclass(frozen=True)
class SyncStep:
    """Immutable snapshot for a synchronization simulation step."""
    time: int
    action: str                         # human-readable description of the action
    active_thread: str | None           # which process/thread is executing

    # Semaphore fields
    semaphore_value: int | None = None
    blocked_queue: tuple[str, ...] = ()

    # Producer-consumer fields
    buffer: tuple[str, ...] = ()
    buffer_size: int | None = None
    empty_sem: int | None = None        # semaphore tracking empty slots
    full_sem: int | None = None         # semaphore tracking full slots

    # Readers-writers fields
    read_count: int | None = None
    mutex_locked: bool | None = None
    rw_mutex_locked: bool | None = None
    active_readers: tuple[str, ...] = ()
    active_writers: tuple[str, ...] = ()

    # Peterson's / critical-section fields
    flag: tuple[bool, ...] = ()
    turn: int | None = None
    in_cs: str | None = None            # who is in the critical section
    waiting: tuple[str, ...] = ()       # who is blocked waiting


@dataclass(frozen=True)
class SyncResult:
    """Result of a synchronization simulation."""
    algorithm: str
    description: str
    steps: list[SyncStep]
    metrics: dict[str, object] = field(default_factory=dict)


# ── Disk scheduling ──────────────────────────────────────────────────────


@dataclass(frozen=True)
class DiskStep:
    """Snapshot of one head movement in a disk scheduling simulation."""
    head_pos: int                   # current head position before this move
    target: int                     # track being served
    seek: int                       # |head_pos - target|
    pending: list[int]              # remaining unserved requests
    served: list[int]               # already served requests (including target)


@dataclass(frozen=True)
class DiskResult:
    """Complete result of a disk scheduling simulation."""
    algorithm: str
    sequence: list[int]             # order of track visits
    seek_distances: list[int]       # distance for each seek
    total_seek: int
    avg_seek: float
    steps: list[DiskStep]           # for playback animation


# ── File System models ───────────────────────────────────────────


@dataclass(frozen=True)
class FileBlock:
    """Snapshot of a single disk block."""
    block_id: int
    file_name: str | None = None
    is_index_block: bool = False
    next_block: int | None = None
    color: str | None = None


@dataclass(frozen=True)
class FileMetadata:
    name: str
    size: int                       # in blocks
    method: str                     # "Contiguous", "Linked", "Indexed"
    blocks: tuple[int, ...]
    start_block: int | None = None
    index_block: int | None = None
    color: str = "#F2A437"


@dataclass(frozen=True)
class FileSystemStep:
    step_num: int
    action: str                     # "ALLOCATE", "DELETE", "DEFRAGMENT", "READ"
    file_name: str
    affected_blocks: tuple[int, ...]
    free_blocks_count: int
    details: str


# ── Protection & Security models ─────────────────────────────────


@dataclass(frozen=True)
class SecurityStep:
    subject: str
    object_name: str
    operation: str                  # "Read", "Write", "Execute"
    granted: bool
    reason: str
    model_used: str                 # "Access Matrix", "ACL", "Capability List", "RBAC"


@dataclass(frozen=True)
class SecurityResult:
    subject: str
    object_name: str
    operation: str
    granted: bool
    model_used: str
    audit_trail: list[str]
