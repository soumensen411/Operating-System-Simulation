"""Directory tree built from slash-separated file names (no Qt)."""
from __future__ import annotations


def build_tree(names: list[str]) -> list[tuple[int, str, bool]]:
    """Return ``(depth, label, is_directory)`` rows in tree order.

    ``/home/ann/a.txt`` and ``notes.txt`` are both accepted; a name without a slash lives
    in the root directory. Directories come before files at every level.
    """
    def new_node() -> dict:
        return {"dirs": {}, "files": set()}

    root = new_node()
    for name in names:
        parts = [p for p in name.split("/") if p]
        if not parts:
            continue
        node = root
        for part in parts[:-1]:
            node = node["dirs"].setdefault(part, new_node())
        node["files"].add(parts[-1])   # a name may be both a file and a directory: both show
    rows: list[tuple[int, str, bool]] = [(0, "/", True)]

    def walk(node: dict, depth: int) -> None:
        for d in sorted(node["dirs"]):
            rows.append((depth, d + "/", True))
            walk(node["dirs"][d], depth + 1)
        for f in sorted(node["files"]):
            rows.append((depth, f, False))

    walk(root, 1)
    return rows
