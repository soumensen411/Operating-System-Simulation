"""POSIX-style file permission checks (no Qt, no real file access)."""
from __future__ import annotations

BITS = {"r": 4, "w": 2, "x": 1}
CLASSES = ("owner", "group", "other")


def parse_mode(text: str) -> int:
    """Accept octal (``754`` or ``0754``) or symbolic (``rwxr-xr--``) permissions."""
    t = text.strip()
    if len(t) == 9 and set(t) <= set("rwx-"):
        mode = 0
        for i, ch in enumerate(t):
            if ch != "-":
                if ch != "rwx"[i % 3]:
                    raise ValueError(f"'{t}': expected r, w or x in position {i + 1}")
                mode |= BITS[ch] << (6 - 3 * (i // 3))
        return mode
    if t.isdigit() and 3 <= len(t) <= 4 and set(t) <= set("01234567"):
        return int(t, 8) & 0o777
    raise ValueError(f"'{t}': use octal like 754 or symbolic like rwxr-xr--")


def to_symbolic(mode: int) -> str:
    return "".join(ch if mode & (BITS[ch] << shift) else "-"
                   for shift in (6, 3, 0) for ch in "rwx")


def to_octal(mode: int) -> str:
    return f"{mode & 0o777:03o}"


def apply_umask(base: int, umask: int) -> int:
    """Permissions of a new file or directory: ``base`` with the umask bits cleared."""
    return base & ~umask & 0o777


def check_access(mode: int, owner: int, group: int, uid: int, gids: list[int],
                 right: str) -> tuple[bool, str, str]:
    """Return ``(granted, class, reason)``. The first matching class decides, as in POSIX."""
    if right not in BITS:
        raise ValueError("Right must be r, w or x")
    if uid == 0:
        any_x = bool(mode & 0o111)
        if right == "x" and not any_x:
            return False, "root", "root may execute only when some execute bit is set"
        return True, "root", "root bypasses read and write checks"
    if uid == owner:
        cls, shift = "owner", 6
    elif group in gids:
        cls, shift = "group", 3
    else:
        cls, shift = "other", 0
    bits = (mode >> shift) & 7
    ok = bool(bits & BITS[right])
    held = "".join(ch for ch in "rwx" if bits & BITS[ch]) or "no permissions"
    return ok, cls, (f"Matches the {cls} class, which has {held}; "
                     f"{right} is {'allowed' if ok else 'not allowed'}")
