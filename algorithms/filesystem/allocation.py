"""Contiguous, linked and indexed file allocation on a block device.

Operations (one per line or separated by ``;``)::

    create /home/a.txt 5     allocate 5 data blocks
    delete /home/a.txt       free every block of the file
    read /home/a.txt         walk the file and count head jumps

Allocation always picks the lowest free blocks (contiguous: first fit).
"""
from __future__ import annotations

from dataclasses import dataclass, field

METHODS = ("Contiguous", "Linked", "Indexed")
INDEX_CAPACITY = 4          # data-block pointers that fit in one index block
MAX_BLOCKS = 256


@dataclass(frozen=True)
class FileInfo:
    name: str
    size: int                       # data blocks
    blocks: tuple[int, ...]         # data blocks in file order
    index_blocks: tuple[int, ...]   # empty unless the method is Indexed
    extents: int                    # runs of consecutive blocks


@dataclass(frozen=True)
class FsStep:
    index: int
    op: str
    ok: bool
    note: str
    owners: tuple[str | None, ...]  # file name per block, None = free
    index_blocks: tuple[int, ...]   # blocks that hold index data, not file data
    touched: tuple[int, ...]        # blocks used by this operation
    files: tuple[FileInfo, ...]


@dataclass(frozen=True)
class FsResult:
    method: str
    total_blocks: int
    steps: list[FsStep]
    metrics: dict[str, float] = field(default_factory=dict)


def parse_ops(text: str) -> list[tuple[str, str, int]]:
    """Parse operation text into ``(kind, name, size)`` tuples."""
    ops: list[tuple[str, str, int]] = []
    for raw in text.replace(";", "\n").splitlines():
        line = raw.strip()
        if not line:
            continue
        parts = line.split()
        kind = parts[0].lower()
        if kind not in ("create", "delete", "read"):
            raise ValueError(f"'{line}': start with create, delete or read")
        if len(parts) < 2:
            raise ValueError(f"'{line}': a file name is required")
        if kind == "create":
            if len(parts) != 3 or not parts[2].isdigit() or int(parts[2]) < 1:
                raise ValueError(f"'{line}': use create <name> <blocks>, blocks >= 1")
            ops.append((kind, parts[1], int(parts[2])))
        else:
            if len(parts) != 2:
                raise ValueError(f"'{line}': use {kind} <name>")
            ops.append((kind, parts[1], 0))
    if not ops:
        raise ValueError("Enter at least one operation")
    return ops


def _extents(blocks: tuple[int, ...]) -> int:
    return 1 + sum(1 for a, b in zip(blocks, blocks[1:]) if b != a + 1) if blocks else 0


def _free_runs(used: list[bool]) -> list[tuple[int, int]]:
    runs, start = [], None
    for i, u in enumerate(used + [True]):
        if not u and start is None:
            start = i
        elif u and start is not None:
            runs.append((start, i - start))
            start = None
    return runs


def _jumps(path: list[int]) -> int:
    return sum(1 for a, b in zip(path, path[1:]) if b != a + 1)


def simulate_fs(method: str, total_blocks: int, ops: list[tuple[str, str, int]]) -> FsResult:
    if method not in METHODS:
        raise ValueError(f"Unknown method: {method}")
    if not 4 <= total_blocks <= MAX_BLOCKS:
        raise ValueError(f"Disk size must be between 4 and {MAX_BLOCKS} blocks")

    used = [False] * total_blocks
    owner: list[str | None] = [None] * total_blocks
    idx_marks: set[int] = set()
    files: dict[str, FileInfo] = {}
    steps: list[FsStep] = []
    failed = reads = read_jumps = 0

    def snapshot(i, text, ok, note, touched):
        steps.append(FsStep(i, text, ok, note, tuple(owner), tuple(sorted(idx_marks)),
                            tuple(touched), tuple(files.values())))

    for i, (kind, name, size) in enumerate(ops):
        text = f"{kind} {name}" + (f" {size}" if kind == "create" else "")
        if kind == "create":
            if name in files:
                failed += 1
                snapshot(i, text, False, f"{name} already exists", [])
                continue
            free = [b for b in range(total_blocks) if not used[b]]
            n_index = -(-size // INDEX_CAPACITY) if method == "Indexed" else 0
            need = size + n_index
            if method == "Contiguous":
                run = next((s for s, ln in _free_runs(used) if ln >= size), None)
                chosen = list(range(run, run + size)) if run is not None else []
                if not chosen:
                    best = max((ln for _, ln in _free_runs(used)), default=0)
                    failed += 1
                    if len(free) < size:
                        why = f"Not enough free space: needs {size} blocks, {len(free)} free"
                    else:
                        why = (f"No run of {size} free blocks (largest run {best}, "
                               f"{len(free)} free in total): external fragmentation")
                    snapshot(i, text, False, why, [])
                    continue
                data, index = chosen, []
            else:
                if len(free) < need:
                    failed += 1
                    snapshot(i, text, False,
                             f"Needs {need} blocks but only {len(free)} are free", [])
                    continue
                index = free[:n_index]
                data = free[n_index:n_index + size]
            for b in data + index:
                used[b], owner[b] = True, name
            idx_marks.update(index)
            info = FileInfo(name, size, tuple(data), tuple(index), _extents(tuple(data)))
            files[name] = info
            note = f"Allocated blocks {format_blocks(data)}"
            if index:
                note += f" plus index {format_blocks(index)}"
            if method == "Contiguous":
                note += " as one extent"
            elif info.extents > 1:
                note += f", split over {info.extents} extents"
            snapshot(i, text, True, note, data + index)
        elif kind == "delete":
            info = files.pop(name, None)
            if info is None:
                failed += 1
                snapshot(i, text, False, f"{name} does not exist", [])
                continue
            freed = list(info.blocks + info.index_blocks)
            for b in freed:
                used[b], owner[b] = False, None
                idx_marks.discard(b)
            snapshot(i, text, True, f"Freed {len(freed)} blocks", freed)
        else:
            info = files.get(name)
            if info is None:
                failed += 1
                snapshot(i, text, False, f"{name} does not exist", [])
                continue
            path = list(info.index_blocks[:1]) + list(info.blocks)
            if method == "Indexed":
                path = list(info.index_blocks) + list(info.blocks)
            jumps = _jumps(path)
            reads += 1
            read_jumps += jumps
            how = {"Contiguous": "sequential, the start block is enough",
                   "Linked": "follow each block's pointer in order",
                   "Indexed": "read the index first, then any block directly"}[method]
            snapshot(i, text, True,
                     f"Read {len(path)} blocks with {jumps} head jump{'s' * (jumps != 1)} "
                     f"({how})", path)

    runs = _free_runs(used)
    free_n = sum(ln for _, ln in runs)
    largest = max((ln for _, ln in runs), default=0)
    metrics = {
        "used_blocks": float(total_blocks - free_n),
        "free_blocks": float(free_n),
        "utilization": 100.0 * (total_blocks - free_n) / total_blocks,
        "largest_free_run": float(largest),
        "external_fragmentation": 100.0 * (1 - largest / free_n) if free_n else 0.0,
        "overhead_blocks": float(len(idx_marks)),
        "failed_ops": float(failed),
        "avg_head_jumps": read_jumps / reads if reads else 0.0,
    }
    return FsResult(method, total_blocks, steps, metrics)


def format_blocks(blocks: list[int]) -> str:
    if not blocks:
        return "-"
    out, start, prev = [], blocks[0], blocks[0]
    for b in blocks[1:] + [None]:
        if b is not None and b == prev + 1:
            prev = b
            continue
        out.append(str(start) if start == prev else f"{start}-{prev}")
        if b is not None:
            start = prev = b
    return ", ".join(out)
