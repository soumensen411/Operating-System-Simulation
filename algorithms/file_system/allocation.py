"""File Allocation Simulation: Contiguous, Linked, and Indexed Allocation methods,
Free Space Management (Bitmap/Bit Vector), and Defragmentation.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from core.models import FileBlock, FileMetadata, FileSystemStep

# Distinct high-contrast palette for files on the disk cluster map (matching dark theme)
FILE_COLORS = [
    "#F2A437",  # Signature Golden
    "#52C46A",  # Emerald Green
    "#4A90E2",  # Sky Blue
    "#9B51E0",  # Royal Violet
    "#E2574A",  # Crimson Coral
    "#E2B93B",  # Amber Yellow
    "#20C997",  # Teal Cyan
    "#FD7E14",  # Burnt Orange
    "#6F42C1",  # Deep Purple
    "#0DCAF0",  # Electric Cyan
]


class FileSystemSimulator:
    """Simulates disk block allocation, directory tracking, and free space management."""

    def __init__(self, total_blocks: int = 64):
        if total_blocks < 8 or total_blocks > 512:
            raise ValueError("Total blocks must be between 8 and 512.")
        self.total_blocks = total_blocks
        self.files: Dict[str, FileMetadata] = {}
        # block_id -> (file_name, is_index, next_block)
        self.blocks: List[Optional[Tuple[str, bool, Optional[int]]]] = [None] * total_blocks
        self.history: List[FileSystemStep] = []
        self._color_index = 0

    @property
    def free_blocks_count(self) -> int:
        return sum(1 for b in self.blocks if b is None)

    @property
    def allocated_blocks_count(self) -> int:
        return self.total_blocks - self.free_blocks_count

    def get_bitmap(self) -> List[int]:
        """Returns 0 for free block, 1 for allocated block."""
        return [0 if b is None else 1 for b in self.blocks]

    def get_free_block_indices(self) -> List[int]:
        return [i for i, b in enumerate(self.blocks) if b is None]

    def _next_color(self) -> str:
        color = FILE_COLORS[self._color_index % len(FILE_COLORS)]
        self._color_index += 1
        return color

    def allocate(self, name: str, size: int, method: str) -> FileSystemStep:
        """Allocate a file using 'Contiguous', 'Linked', or 'Indexed' allocation."""
        name = name.strip()
        if not name:
            raise ValueError("File name cannot be empty.")
        if name in self.files:
            raise ValueError(f"File '{name}' already exists.")
        if size <= 0:
            raise ValueError("File size must be at least 1 block.")

        method = method.capitalize()
        if method not in ("Contiguous", "Linked", "Indexed"):
            raise ValueError(f"Unknown allocation method '{method}'.")

        if method == "Contiguous":
            return self._allocate_contiguous(name, size)
        elif method == "Linked":
            return self._allocate_linked(name, size)
        else:
            return self._allocate_indexed(name, size)

    def _allocate_contiguous(self, name: str, size: int) -> FileSystemStep:
        """Find the first contiguous run of free blocks of length `size` (First Fit)."""
        start = None
        count = 0
        for i, b in enumerate(self.blocks):
            if b is None:
                if count == 0:
                    start = i
                count += 1
                if count == size:
                    break
            else:
                count = 0
                start = None

        if count < size or start is None:
            # Check if total free space exists to diagnose external fragmentation
            if self.free_blocks_count >= size:
                raise ValueError(
                    f"Contiguous allocation failed: {size} blocks requested. "
                    f"External fragmentation detected ({self.free_blocks_count} total free blocks exist, but none contiguous)."
                )
            raise ValueError(
                f"Contiguous allocation failed: Disk full ({self.free_blocks_count} free blocks, {size} needed)."
            )

        allocated_indices = tuple(range(start, start + size))
        color = self._next_color()
        for idx in allocated_indices:
            self.blocks[idx] = (name, False, None)

        meta = FileMetadata(
            name=name,
            size=size,
            method="Contiguous",
            blocks=allocated_indices,
            start_block=start,
            index_block=None,
            color=color,
        )
        self.files[name] = meta

        step = FileSystemStep(
            step_num=len(self.history) + 1,
            action="ALLOCATE",
            file_name=name,
            affected_blocks=allocated_indices,
            free_blocks_count=self.free_blocks_count,
            details=f"Contiguously allocated {size} blocks from block {start} to {start + size - 1}.",
        )
        self.history.append(step)
        return step

    def _allocate_linked(self, name: str, size: int) -> FileSystemStep:
        """Allocate `size` blocks scattered anywhere on disk, chaining each to the next."""
        free_indices = self.get_free_block_indices()
        if len(free_indices) < size:
            raise ValueError(
                f"Linked allocation failed: Disk full ({len(free_indices)} free blocks, {size} needed)."
            )

        allocated = free_indices[:size]
        color = self._next_color()

        for i, block_idx in enumerate(allocated):
            nxt = allocated[i + 1] if i + 1 < len(allocated) else None
            self.blocks[block_idx] = (name, False, nxt)

        meta = FileMetadata(
            name=name,
            size=size,
            method="Linked",
            blocks=tuple(allocated),
            start_block=allocated[0],
            index_block=None,
            color=color,
        )
        self.files[name] = meta

        chain_str = " -> ".join(map(str, allocated))
        step = FileSystemStep(
            step_num=len(self.history) + 1,
            action="ALLOCATE",
            file_name=name,
            affected_blocks=tuple(allocated),
            free_blocks_count=self.free_blocks_count,
            details=f"Linked allocated {size} blocks: {chain_str}.",
        )
        self.history.append(step)
        return step

    def _allocate_indexed(self, name: str, size: int) -> FileSystemStep:
        """Allocate 1 Index Block + `size` data blocks."""
        needed = size + 1
        free_indices = self.get_free_block_indices()
        if len(free_indices) < needed:
            raise ValueError(
                f"Indexed allocation failed: {needed} blocks needed (1 index + {size} data), but only {len(free_indices)} free."
            )

        index_block = free_indices[0]
        data_blocks = free_indices[1:needed]
        all_blocks = [index_block] + data_blocks
        color = self._next_color()

        # Mark index block
        self.blocks[index_block] = (name, True, None)
        # Mark data blocks
        for b in data_blocks:
            self.blocks[b] = (name, False, None)

        meta = FileMetadata(
            name=name,
            size=size,
            method="Indexed",
            blocks=tuple(all_blocks),
            start_block=None,
            index_block=index_block,
            color=color,
        )
        self.files[name] = meta

        data_str = ", ".join(map(str, data_blocks))
        step = FileSystemStep(
            step_num=len(self.history) + 1,
            action="ALLOCATE",
            file_name=name,
            affected_blocks=tuple(all_blocks),
            free_blocks_count=self.free_blocks_count,
            details=f"Indexed allocation: Index block {index_block} points to data blocks [{data_str}].",
        )
        self.history.append(step)
        return step

    def delete_file(self, name: str) -> FileSystemStep:
        """Reclaim all blocks occupied by file `name`."""
        if name not in self.files:
            raise ValueError(f"File '{name}' does not exist.")

        meta = self.files.pop(name)
        affected = meta.blocks

        for idx in affected:
            self.blocks[idx] = None

        step = FileSystemStep(
            step_num=len(self.history) + 1,
            action="DELETE",
            file_name=name,
            affected_blocks=affected,
            free_blocks_count=self.free_blocks_count,
            details=f"Deleted file '{name}' and freed {len(affected)} blocks ({list(affected)}).",
        )
        self.history.append(step)
        return step

    def defragment(self) -> FileSystemStep:
        """Compact all allocated blocks contiguously towards block 0."""
        if not self.files:
            step = FileSystemStep(
                step_num=len(self.history) + 1,
                action="DEFRAGMENT",
                file_name="All",
                affected_blocks=(),
                free_blocks_count=self.free_blocks_count,
                details="Defragmentation skipped: No files on disk.",
            )
            self.history.append(step)
            return step

        new_blocks: List[Optional[Tuple[str, bool, Optional[int]]]] = [None] * self.total_blocks
        new_files: Dict[str, FileMetadata] = {}
        cursor = 0

        for name, meta in self.files.items():
            file_block_count = len(meta.blocks)
            if cursor + file_block_count > self.total_blocks:
                raise RuntimeError("Defragmentation block overflow.")

            allocated_range = tuple(range(cursor, cursor + file_block_count))
            if meta.method == "Contiguous":
                for b_idx in allocated_range:
                    new_blocks[b_idx] = (name, False, None)
                new_files[name] = FileMetadata(
                    name=name,
                    size=meta.size,
                    method=meta.method,
                    blocks=allocated_range,
                    start_block=cursor,
                    index_block=None,
                    color=meta.color,
                )
            elif meta.method == "Linked":
                for i, b_idx in enumerate(allocated_range):
                    nxt = allocated_range[i + 1] if i + 1 < len(allocated_range) else None
                    new_blocks[b_idx] = (name, False, nxt)
                new_files[name] = FileMetadata(
                    name=name,
                    size=meta.size,
                    method=meta.method,
                    blocks=allocated_range,
                    start_block=cursor,
                    index_block=None,
                    color=meta.color,
                )
            elif meta.method == "Indexed":
                idx_b = allocated_range[0]
                data_b = allocated_range[1:]
                new_blocks[idx_b] = (name, True, None)
                for b in data_b:
                    new_blocks[b] = (name, False, None)
                new_files[name] = FileMetadata(
                    name=name,
                    size=meta.size,
                    method=meta.method,
                    blocks=allocated_range,
                    start_block=None,
                    index_block=idx_b,
                    color=meta.color,
                )
            cursor += file_block_count

        self.blocks = new_blocks
        self.files = new_files

        step = FileSystemStep(
            step_num=len(self.history) + 1,
            action="DEFRAGMENT",
            file_name="All",
            affected_blocks=tuple(range(0, cursor)),
            free_blocks_count=self.free_blocks_count,
            details=f"Defragmented disk. All active files compacted into blocks 0 to {cursor - 1}. Contiguous free space: blocks {cursor} to {self.total_blocks - 1}.",
        )
        self.history.append(step)
        return step

    def get_fragmentation_metrics(self) -> dict:
        """Calculate external fragmentation and largest contiguous hole."""
        runs = []
        current_run = 0
        for b in self.blocks:
            if b is None:
                current_run += 1
            else:
                if current_run > 0:
                    runs.append(current_run)
                    current_run = 0
        if current_run > 0:
            runs.append(current_run)

        free_total = sum(runs)
        largest = max(runs) if runs else 0
        frag_percent = 0.0
        if free_total > 0:
            frag_percent = round((1.0 - (largest / free_total)) * 100, 1)

        return {
            "total_blocks": self.total_blocks,
            "allocated_blocks": self.allocated_blocks_count,
            "free_blocks": self.free_blocks_count,
            "free_holes_count": len(runs),
            "largest_hole": largest,
            "external_fragmentation_pct": frag_percent,
        }

    def get_disk_blocks_snapshot(self) -> List[FileBlock]:
        """Returns snapshot of all blocks for UI rendering."""
        res: List[FileBlock] = []
        for i, b in enumerate(self.blocks):
            if b is None:
                res.append(FileBlock(block_id=i))
            else:
                fname, is_idx, nxt = b
                color = self.files[fname].color if fname in self.files else None
                res.append(FileBlock(
                    block_id=i,
                    file_name=fname,
                    is_index_block=is_idx,
                    next_block=nxt,
                    color=color,
                ))
        return res
