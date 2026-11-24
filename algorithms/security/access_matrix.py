"""Access-control matrix with owner-controlled grant and revoke (no Qt).

Rows are protection domains, columns are objects. A cell holds a set of rights:
``r`` read, ``w`` write, ``x`` execute and ``o`` owner (may grant or revoke on that object).

Requests (one per line or separated by ``;``)::

    D1 read F1                 is D1 allowed to read F1
    D1 grant r F1 D2           D1 (owner of F1) gives D2 the read right on F1
    D1 revoke w F1 D2          D1 (owner of F1) takes the write right from D2
"""
from __future__ import annotations

from dataclasses import dataclass, field

RIGHTS = "rwxo"
WORDS = {"read": "r", "write": "w", "execute": "x", "exec": "x", "owner": "o"}

Matrix = dict[tuple[str, str], frozenset[str]]


@dataclass(frozen=True)
class AccessStep:
    index: int
    text: str
    granted: bool
    reason: str
    matrix: tuple[tuple[str, ...], ...]     # rights text per [domain][object]
    cell: tuple[int, int] | None            # (row, column) the request touched


@dataclass(frozen=True)
class AccessResult:
    domains: list[str]
    objects: list[str]
    steps: list[AccessStep]
    metrics: dict[str, float] = field(default_factory=dict)


def parse_rights(text: str) -> frozenset[str]:
    cleaned = text.strip().replace("-", "").lower()
    bad = sorted(set(cleaned) - set(RIGHTS))
    if bad:
        raise ValueError(f"Unknown right '{bad[0]}': use r, w, x or o")
    return frozenset(cleaned)


def rights_text(rights: frozenset[str]) -> str:
    return "".join(r for r in RIGHTS if r in rights)


def acl(domains: list[str], objects: list[str], matrix: Matrix, obj: str) -> list[tuple[str, str]]:
    """Access list of one object: the column of the matrix."""
    return [(d, rights_text(matrix.get((d, obj), frozenset()))) for d in domains
            if matrix.get((d, obj))]


def capabilities(domains: list[str], objects: list[str], matrix: Matrix,
                 domain: str) -> list[tuple[str, str]]:
    """Capability list of one domain: the row of the matrix."""
    return [(o, rights_text(matrix.get((domain, o), frozenset()))) for o in objects
            if matrix.get((domain, o))]


def parse_requests(text: str) -> list[tuple[str, ...]]:
    out: list[tuple[str, ...]] = []
    for raw in text.replace(";", "\n").splitlines():
        parts = raw.split()
        if not parts:
            continue
        if len(parts) == 3:
            right = WORDS.get(parts[1].lower(), parts[1].lower())
            if right not in "rwx" or len(right) != 1:
                raise ValueError(f"'{raw.strip()}': right must be read, write or execute")
            out.append((parts[0], "check", right, parts[2]))
        elif len(parts) == 5 and parts[1].lower() in ("grant", "revoke"):
            right = WORDS.get(parts[2].lower(), parts[2].lower())
            if len(right) != 1 or right not in RIGHTS:
                raise ValueError(f"'{raw.strip()}': unknown right '{parts[2]}'")
            out.append((parts[0], parts[1].lower(), right, parts[3], parts[4]))
        else:
            raise ValueError(f"'{raw.strip()}': use '<domain> read <object>' or "
                             "'<domain> grant r <object> <domain>'")
    if not out:
        raise ValueError("Enter at least one request")
    return out


def run_requests(domains: list[str], objects: list[str], matrix: Matrix,
                 requests: list[tuple[str, ...]]) -> AccessResult:
    cur: Matrix = dict(matrix)
    steps: list[AccessStep] = []
    granted = denied = changes = 0

    def snap() -> tuple[tuple[str, ...], ...]:
        return tuple(tuple(rights_text(cur.get((d, o), frozenset())) for o in objects)
                     for d in domains)

    for i, req in enumerate(requests):
        dom, kind, right, obj = req[0], req[1], req[2], req[3]
        text = f"{dom} {WORDS_REV.get(right, right)} {obj}" if kind == "check" else \
            f"{dom} {kind} {right} {obj} {req[4]}"
        if dom not in domains or obj not in objects or (kind != "check" and req[4] not in domains):
            bad = dom if dom not in domains else obj if obj not in objects else req[4]
            steps.append(AccessStep(i, text, False, f"'{bad}' is not in the matrix", snap(), None))
            denied += 1
            continue
        r, c = domains.index(dom), objects.index(obj)
        have = cur.get((dom, obj), frozenset())
        if kind == "check":
            ok = right in have
            reason = (f"{dom} holds {right} on {obj}" if ok else
                      f"{dom} has {rights_text(have) or 'no rights'} on {obj}, not {right}")
            granted += ok
            denied += not ok
            steps.append(AccessStep(i, text, ok, reason, snap(), (r, c)))
            continue
        if "o" not in have:
            denied += 1
            steps.append(AccessStep(i, text, False,
                                    f"{dom} is not an owner of {obj}, so it cannot {kind}",
                                    snap(), (r, c)))
            continue
        tgt = req[4]
        tcell = cur.get((tgt, obj), frozenset())
        cur[(tgt, obj)] = tcell | {right} if kind == "grant" else tcell - {right}
        changes += 1
        granted += 1
        verb = "gave" if kind == "grant" else "removed"
        prep = "to" if kind == "grant" else "from"
        steps.append(AccessStep(i, text, True, f"{dom} {verb} {right} {prep} {tgt} on {obj}",
                                snap(), (domains.index(tgt), c)))
    return AccessResult(list(domains), list(objects), steps,
                        {"granted": float(granted), "denied": float(denied),
                         "matrix_changes": float(changes)})


WORDS_REV = {"r": "read", "w": "write", "x": "execute", "o": "owner"}
