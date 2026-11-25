"""Readers-Writers problem simulation (readers preference / first readers-writers).

The classic solution uses two semaphores:
- ``mutex``    — protects the ``read_count`` variable.
- ``rw_mutex`` — ensures exclusive access for writers; also acquired by the
  first reader and released by the last reader.

Readers preference means a stream of readers can starve writers.

This is a scripted, step-by-step model (not real threads): every event arrives in turn and
starts if the lock allows it, otherwise it waits; then active operations finish in order and
waiters are admitted (waiting readers before waiting writers).
"""
from __future__ import annotations

from core.models import SyncResult, SyncStep


def simulate(sequence: list[tuple[str, int]]) -> SyncResult:
    """Run a readers-writers simulation.

    Parameters
    ----------
    sequence : list[tuple[str, int]]
        Each entry is ``(kind, arrival_time)`` where *kind* is ``"R"`` (reader) or ``"W"``
        (writer). Events are ordered by arrival time (readers first on a tie, then input
        order); ids R1, R2, ... / W1, W2, ... follow input order.
    """
    if not sequence:
        raise ValueError("At least one event is required.")
    for kind, _ in sequence:
        if kind not in ("R", "W"):
            raise ValueError(f"Unknown event kind '{kind}'; use 'R' or 'W'.")

    read_count = 0
    rw_locked = False
    active_readers: list[str] = []
    active_writers: list[str] = []
    waiting_readers: list[str] = []
    waiting_writers: list[str] = []
    steps: list[SyncStep] = []
    step_time = 0

    def snap(action: str, thread: str | None) -> None:
        steps.append(SyncStep(
            time=step_time, action=action, active_thread=thread, read_count=read_count,
            mutex_locked=False, rw_mutex_locked=rw_locked,
            active_readers=tuple(active_readers), active_writers=tuple(active_writers),
            waiting=tuple(waiting_readers + waiting_writers)))

    def release() -> str:
        """rw_mutex is free: admit all waiting readers, else the next waiting writer."""
        nonlocal read_count, rw_locked
        if waiting_readers:
            ids = waiting_readers[:]
            waiting_readers.clear()
            active_readers.extend(ids)
            read_count += len(ids)
            rw_locked = True
            return f"; rw_mutex released → {', '.join(ids)} start READING"
        if waiting_writers:
            wid = waiting_writers.pop(0)
            active_writers.append(wid)
            rw_locked = True
            return f"; rw_mutex released → {wid} enters WRITING"
        rw_locked = False
        return "; rw_mutex released"

    snap("Initial state: no readers or writers", None)

    counters = {"R": 0, "W": 0}
    events: list[tuple[int, str, str]] = []
    for kind, arrival in sequence:
        counters[kind] += 1
        events.append((arrival, kind, f"{kind}{counters[kind]}"))
    events.sort(key=lambda e: (e[0], 0 if e[1] == "R" else 1))   # stable: input order on ties

    for arrival, kind, eid in events:
        step_time += 1
        if kind == "R":
            if active_writers:
                waiting_readers.append(eid)
                snap(f"{eid} arrives (t={arrival}): a writer is active → WAITING", eid)
                continue
            read_count += 1
            rw_locked = True          # the first reader takes rw_mutex for the whole group
            active_readers.append(eid)
            snap(f"{eid} arrives (t={arrival}): read_count={read_count}, reading", eid)
        else:
            if rw_locked:
                waiting_writers.append(eid)
                snap(f"{eid} arrives (t={arrival}): rw_mutex locked → WAITING", eid)
                continue
            rw_locked = True
            active_writers.append(eid)
            snap(f"{eid} arrives (t={arrival}): rw_mutex free → WRITING", eid)

    # Every active operation finishes in turn; the loop also drains the waiters it admits.
    while active_readers or active_writers:
        step_time += 1
        if active_readers:
            rid = active_readers.pop(0)
            read_count -= 1
            extra = release() if read_count == 0 else ""
            snap(f"{rid} finishes reading (read_count={read_count}){extra}", rid)
        else:
            wid = active_writers.pop(0)
            snap_extra = release()
            snap(f"{wid} finishes writing{snap_extra}", wid)

    total_readers = sum(1 for k, _ in sequence if k == "R")
    total_writers = len(sequence) - total_readers
    max_concurrent_readers = max((len(s.active_readers) for s in steps), default=0)

    return SyncResult(
        algorithm="Readers-Writers (Readers Preference)",
        description=(
            f"Processed {len(sequence)} events: "
            f"{total_readers} readers, {total_writers} writers. "
            f"Max concurrent readers: {max_concurrent_readers}."
        ),
        steps=steps,
        metrics={
            "total_readers": total_readers,
            "total_writers": total_writers,
            "max_concurrent_readers": max_concurrent_readers,
        },
    )
