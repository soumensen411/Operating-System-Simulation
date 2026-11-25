"""Unified CPU scheduling engine.

Each algorithm is a policy: given the ready list, choose who runs next,
and for how long. Tie-breaking everywhere: arrival time, then input order.
Lower priority number = higher priority.
"""
from __future__ import annotations

from collections import deque

from core.models import CpuResult, CpuStep, Process, ProcessStats, Segment

ALGORITHMS = ("FCFS", "SJF", "SRTF", "Priority", "RR")


def validate(procs: list[Process], quantum: int | None = None, algo: str = "") -> None:
    if not procs:
        raise ValueError("At least one process is required.")
    if len({p.pid for p in procs}) != len(procs):
        raise ValueError("Process IDs must be unique.")
    for p in procs:
        if p.burst <= 0:
            raise ValueError(f"{p.pid}: burst time must be > 0.")
        if p.arrival < 0:
            raise ValueError(f"{p.pid}: arrival time must be >= 0.")
    if algo == "RR" and (quantum is None or quantum <= 0):
        raise ValueError("Round Robin needs a time quantum > 0.")


def simulate(procs: list[Process], algo: str, *, quantum: int | None = None,
             preemptive: bool = False) -> CpuResult:
    """Run `algo` and return segments, per-step snapshots, stats and metrics.

    `preemptive` applies to Priority (SRTF is always preemptive, SJF never).
    """
    if algo not in ALGORITHMS:
        raise ValueError(f"Unknown algorithm: {algo}")
    validate(procs, quantum, algo)

    order = {p.pid: i for i, p in enumerate(procs)}
    by_id = {p.pid: p for p in procs}
    pending = sorted(procs, key=lambda p: (p.arrival, order[p.pid]))
    remaining = {p.pid: p.burst for p in procs}
    first_run: dict[str, int] = {}
    finish: dict[str, int] = {}

    ready: list[str] = []          # list used as queue (FCFS/RR) or pool
    rr_queue: deque[str] = deque()
    segments: list[Segment] = []
    steps: list[CpuStep] = []
    done: list[str] = []
    t, prev, i = 0, None, 0        # i indexes `pending`

    def admit(upto: int) -> None:
        nonlocal i
        while i < len(pending) and pending[i].arrival <= upto:
            (rr_queue if algo == "RR" else ready).append(pending[i].pid)
            i += 1

    def pick() -> str:
        if algo == "RR":
            return rr_queue.popleft()
        if algo == "FCFS":
            key = lambda q: (by_id[q].arrival, order[q])
        elif algo in ("SJF", "SRTF"):
            key = lambda q: (remaining[q], by_id[q].arrival, order[q])
        else:  # Priority
            key = lambda q: (by_id[q].priority, by_id[q].arrival, order[q])
        best = min(ready, key=key)
        ready.remove(best)
        return best

    def queue_view(running: str | None) -> tuple[str, ...]:
        if algo == "RR":
            return tuple(rr_queue)
        return tuple(sorted(ready, key=lambda q: order[q]))

    def add_segment(pid: str | None, start: int, end: int) -> None:
        if segments and segments[-1].pid == pid and segments[-1].end == start:
            last = segments[-1]
            segments[-1] = Segment(pid, last.start, end)   # merge contiguous
        else:
            segments.append(Segment(pid, start, end))

    while len(done) < len(procs):
        admit(t)
        if not (rr_queue if algo == "RR" else ready):
            # Idle: jump to next arrival
            nxt = pending[i].arrival
            steps.append(CpuStep(t, None, (), dict(remaining), tuple(done), False))
            add_segment(None, t, nxt)
            t, prev = nxt, None
            continue

        pid = pick()
        first_run.setdefault(pid, t)
        steps.append(CpuStep(t, pid, queue_view(pid), dict(remaining), tuple(done),
                             prev is not None and prev != pid))

        # How long may `pid` run before the next decision point?
        run = remaining[pid]
        next_arrival = pending[i].arrival if i < len(pending) else None
        if algo == "RR":
            run = min(run, quantum)
        elif algo == "SRTF" or (algo == "Priority" and preemptive):
            if next_arrival is not None:
                run = min(run, next_arrival - t)
                # Only stop early if the arrival could actually preempt; handled
                # by re-picking at the next iteration (cheap and always correct).

        add_segment(pid, t, t + run)
        t += run
        remaining[pid] -= run
        admit(t)   # arrivals up to and including t enter BEFORE the preempted process

        if remaining[pid] == 0:
            finish[pid] = t
            done.append(pid)
        elif algo == "RR":
            rr_queue.append(pid)
        else:
            ready.append(pid)
        prev = pid

    stats = []
    for p in procs:
        ct = finish[p.pid]
        tat = ct - p.arrival
        stats.append(ProcessStats(p.pid, ct, tat, tat - p.burst, first_run[p.pid] - p.arrival))

    n = len(procs)
    makespan = max(finish.values())
    first_arrival = min(p.arrival for p in procs)
    # Idle before the first arrival is outside the measured span, so don't subtract it twice.
    idle = sum(s.end - s.start for s in segments if s.pid is None and s.start >= first_arrival)
    span = makespan - first_arrival
    metrics = {
        "avg_waiting": sum(s.waiting for s in stats) / n,
        "avg_turnaround": sum(s.turnaround for s in stats) / n,
        "avg_response": sum(s.response for s in stats) / n,
        "cpu_utilization": 100.0 * (span - idle) / span if span else 100.0,
        "throughput": n / span if span else float(n),
    }
    return CpuResult(algo + ("(P)" if algo == "Priority" and preemptive else ""),
                     segments, steps, stats, metrics)