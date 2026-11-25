"""Banker's algorithm: safety check, resource request, safe-sequence enumeration.

Convention: the safety scan makes repeated passes over P0..Pn-1 in index order and
lets every process that fits finish immediately (the classic textbook scan).
"""
from __future__ import annotations

from dataclasses import dataclass

Matrix = list[list[int]]


@dataclass(frozen=True)
class BankerStep:
    """Snapshot after evaluating one process (evaluating=None for start/end)."""
    evaluating: int | None
    work: tuple[int, ...]
    finished: tuple[bool, ...]
    sequence: tuple[int, ...]
    note: str


@dataclass(frozen=True)
class SafetyResult:
    safe: bool
    sequence: tuple[int, ...]
    need: tuple[tuple[int, ...], ...]
    steps: list[BankerStep]
    reason: str


@dataclass(frozen=True)
class RequestResult:
    granted: bool
    stage: str          # "invalid" | "wait" | "unsafe" | "granted"
    reason: str
    allocation: Matrix  # state after the decision (unchanged if denied)
    available: list[int]
    safety: SafetyResult | None


def _r(j: int) -> str:
    return chr(65 + j)


def fmt_seq(seq) -> str:
    return "<" + ", ".join(f"P{i}" for i in seq) + ">"


def validate(alloc: Matrix, maximum: Matrix, available: list[int]) -> tuple[int, int]:
    """Return (processes, resource types) or raise ValueError describing the problem."""
    if not alloc or not alloc[0]:
        raise ValueError("At least one process and one resource type are required.")
    n, m = len(alloc), len(alloc[0])
    if (len(maximum) != n or len(available) != m
            or any(len(r) != m for r in alloc + maximum)):
        raise ValueError("Allocation, Maximum and Available dimensions do not match.")
    if any(v < 0 for r in alloc + maximum for v in r) or any(v < 0 for v in available):
        raise ValueError("Values cannot be negative.")
    for i in range(n):
        for j in range(m):
            if alloc[i][j] > maximum[i][j]:
                raise ValueError(f"Invalid state: P{i} holds {alloc[i][j]} of {_r(j)} "
                                 f"but its maximum is {maximum[i][j]}.")
    return n, m


def check_safety(alloc: Matrix, maximum: Matrix, available: list[int]) -> SafetyResult:
    """Run the safety algorithm and record every evaluation as a step."""
    n, m = validate(alloc, maximum, available)
    need = tuple(tuple(maximum[i][j] - alloc[i][j] for j in range(m)) for i in range(n))
    work, finished, seq = list(available), [False] * n, []
    steps = [BankerStep(None, tuple(work), tuple(finished), (), "Start: Work = Available.")]

    progress = True
    while progress and len(seq) < n:
        progress = False
        for i in range(n):
            if finished[i]:
                continue
            if all(need[i][j] <= work[j] for j in range(m)):
                prev_work = list(work)
                work = [w + a for w, a in zip(work, alloc[i])]
                finished[i], progress = True, True
                seq.append(i)
                note = (f"P{i}: Need {list(need[i])} <= Work {prev_work} (Satisfied). "
                        f"P{i} executes, finishes, and releases {alloc[i]} -> New Work = {work}.")
            else:
                short = ", ".join(f"{_r(j)} (needs {need[i][j]}, free {work[j]})" for j in range(m) if need[i][j] > work[j])
                note = f"P{i}: Need {list(need[i])} exceeds Work {work} in {short}; skipped for now."
            steps.append(BankerStep(i, tuple(work), tuple(finished), tuple(seq), note))

    safe = len(seq) == n
    if safe:
        reason = f"SAFE. Safe sequence: {fmt_seq(seq)}"
    else:
        stuck = ", ".join(f"P{i}" for i in range(n) if not finished[i])
        reason = f"UNSAFE. No remaining process can finish. Stuck: {stuck}."
    steps.append(BankerStep(None, tuple(work), tuple(finished), tuple(seq), reason))
    return SafetyResult(safe, tuple(seq), need, steps, reason)


def request_resources(alloc: Matrix, maximum: Matrix, available: list[int],
                      pid: int, request: list[int]) -> RequestResult:
    """Resource-request algorithm: validate, check availability, test safety."""
    n, m = validate(alloc, maximum, available)
    if not 0 <= pid < n:
        raise ValueError("Unknown process.")
    if len(request) != m or any(v < 0 for v in request):
        raise ValueError(f"The request needs {m} non-negative whole numbers.")

    same = ([row[:] for row in alloc], list(available))
    need_i = [maximum[pid][j] - alloc[pid][j] for j in range(m)]
    for j in range(m):
        if request[j] > need_i[j]:
            return RequestResult(False, "invalid",
                f"Denied: P{pid} asks for {request[j]} of {_r(j)} but its remaining Need is "
                f"{need_i[j]}. It would exceed its declared maximum claim.", *same, None)
    for j in range(m):
        if request[j] > available[j]:
            return RequestResult(False, "wait",
                f"P{pid} must wait: it asks for {request[j]} of {_r(j)} but only "
                f"{available[j]} is available.", *same, None)

    new_alloc = [row[:] for row in alloc]
    new_alloc[pid] = [a + r for a, r in zip(alloc[pid], request)]
    new_avail = [a - r for a, r in zip(available, request)]
    trial = check_safety(new_alloc, maximum, new_avail)
    if trial.safe:
        return RequestResult(True, "granted",
            f"Granted: the system stays safe. {trial.reason}", new_alloc, new_avail, trial)
    return RequestResult(False, "unsafe",
        f"Denied: granting it would leave the system unsafe ({trial.reason})", *same, trial)


def all_safe_sequences(alloc: Matrix, maximum: Matrix, available: list[int],
                       limit: int = 1000) -> list[tuple[int, ...]]:
    """Enumerate every safe sequence (capped at `limit`) to show there can be several."""
    n, m = validate(alloc, maximum, available)
    need = [[maximum[i][j] - alloc[i][j] for j in range(m)] for i in range(n)]
    out: list[tuple[int, ...]] = []

    def dfs(work: list[int], done: frozenset, seq: list[int]) -> None:
        if len(out) >= limit:
            return
        if len(seq) == n:
            out.append(tuple(seq))
            return
        for i in range(n):
            if i not in done and all(need[i][j] <= work[j] for j in range(m)):
                dfs([w + a for w, a in zip(work, alloc[i])], done | {i}, seq + [i])

    dfs(list(available), frozenset(), [])
    return out