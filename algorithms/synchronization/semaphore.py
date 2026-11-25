"""Counting semaphore simulation.

Simulates wait (P / down) and signal (V / up) operations on a counting
semaphore, producing step-by-step snapshots for playback.
"""
from __future__ import annotations

from collections import deque

from core.models import SyncResult, SyncStep


def simulate(initial_value: int,
             operations: list[tuple[str, str]]) -> SyncResult:
    """Run a counting-semaphore simulation.

    Parameters
    ----------
    initial_value : int
        Starting value of the semaphore (>= 0).
    operations : list[tuple[str, str]]
        Each entry is ``(process_id, "wait" | "signal")``.

    Returns
    -------
    SyncResult
        Algorithm name, description, and per-operation step snapshots.
    """
    if initial_value < 0:
        raise ValueError("Initial semaphore value must be >= 0.")
    if not operations:
        raise ValueError("At least one operation is required.")
    for pid, op in operations:
        if op not in ("wait", "signal"):
            raise ValueError(f"Unknown operation '{op}' for {pid}; use 'wait' or 'signal'.")

    value = initial_value
    blocked: deque[str] = deque()
    steps: list[SyncStep] = []

    # Record initial state
    steps.append(SyncStep(
        time=0,
        action=f"Initial state: semaphore = {value}",
        active_thread=None,
        semaphore_value=value,
        blocked_queue=tuple(blocked),
    ))

    for t, (pid, op) in enumerate(operations, start=1):
        if pid in blocked:
            raise ValueError(f"Step {t}: {pid} is blocked and cannot issue another operation "
                             "until a signal wakes it.")
        if op == "wait":
            value -= 1
            if value < 0:
                blocked.append(pid)
                action = f"{pid} calls wait → blocked (semaphore={value})"
            else:
                action = f"{pid} calls wait → proceeds (semaphore={value})"
        else:  # signal
            value += 1
            if blocked:
                woken = blocked.popleft()
                action = f"{pid} calls signal → wakes {woken} (semaphore={value})"
            else:
                action = f"{pid} calls signal (semaphore={value})"

        steps.append(SyncStep(
            time=t,
            action=action,
            active_thread=pid,
            semaphore_value=value,
            blocked_queue=tuple(blocked),
        ))

    total_waits = sum(1 for _, op in operations if op == "wait")
    total_signals = sum(1 for _, op in operations if op == "signal")
    total_blocks = sum(1 for s in steps if s.active_thread and "blocked" in s.action)

    return SyncResult(
        algorithm="Counting Semaphore",
        description=(
            f"Simulated {len(operations)} operations on a semaphore "
            f"(initial={initial_value}). "
            f"Waits: {total_waits}, Signals: {total_signals}, "
            f"Blocks: {total_blocks}."
        ),
        steps=steps,
        metrics={
            "initial_value": initial_value,
            "final_value": value,
            "total_waits": total_waits,
            "total_signals": total_signals,
            "total_blocks": total_blocks,
        },
    )
