"""Directory tree built from slash-separated file names (no Qt)."""
from __future__ import annotations


def build_tree(names: list[str]) -> list[tuple[int, str, bool]]:
    """Return ``(depth, label, is_directory)`` rows in tree order.

    ``/home/ann/a.txt`` and ``notes.txt`` are both accepted; a name without a slash lives
    in the root directory. Directories come before files at every level.
    """
    root: dict = {}
    for name in names:
        parts = [p for p in name.split("/") if p]
        node = root
        for i, part in enumerate(parts):
            if i == len(parts) - 1:
                node.setdefault(part, None)
            else:
                node = node.setdefault(part, {})
    rows: list[tuple[int, str, bool]] = [(0, "/", True)]

    def walk(node: dict, depth: int) -> None:
        dirs = sorted(k for k, v in node.items() if v is not None)
        files = sorted(k for k, v in node.items() if v is None)
        for d in dirs:
            rows.append((depth, d + "/", True))
            walk(node[d], depth + 1)
        for f in files:
            rows.append((depth, f, False))

    walk(root, 1)
    return rows
