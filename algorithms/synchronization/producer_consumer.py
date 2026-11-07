"""Bounded-buffer producer-consumer simulation with semaphores.

Models the classic producer-consumer problem using three semaphores:
- ``empty`` (initially buffer_size): counts available slots.
- ``full``  (initially 0): counts items in the buffer.
- ``mutex`` (binary, initially 1): guards the buffer itself.

The simulation is driven by a caller-supplied *sequence* of ``"P"``
(produce) and ``"C"`` (consume) operations.
"""
from __future__ import annotations
from collections import deque
from core.models import SyncStep, SyncResult


def simulate(buffer_size: int,
             sequence: list[str]) -> SyncResult:
    """Run a bounded-buffer producer-consumer simulation.

    Parameters
    ----------
    buffer_size : int
        Maximum number of items the buffer can hold (> 0).
    sequence : list[str]
        Ordered list of ``"P"`` (produce) or ``"C"`` (consume) operations.

    Returns
    -------
    SyncResult
        Step-by-step snapshots showing buffer contents, semaphore values,
        and which thread is active.
    """
    if buffer_size <= 0:
        raise ValueError("Buffer size must be > 0.")
    if not sequence:
        raise ValueError("At least one operation is required.")
    for s in sequence:
        if s not in ("P", "C"):
            raise ValueError(f"Unknown operation '{s}'; use 'P' or 'C'.")

    buffer: deque[str] = deque()
    empty_sem = buffer_size   # available slots
    full_sem = 0              # items ready
    steps: list[SyncStep] = []
    item_counter = 0
    blocked_ops: list[str] = []

    # Initial state
    steps.append(SyncStep(
        time=0,
        action=f"Initial state: buffer_size={buffer_size}",
        active_thread=None,
        buffer=tuple(buffer),
        buffer_size=buffer_size,
        empty_sem=empty_sem,
        full_sem=full_sem,
    ))

    producer_id = 0
    consumer_id = 0
    for t, op in enumerate(sequence, start=1):
        if op == "P":
            producer_id += 1
            thread = f"Producer-{producer_id}"
            if empty_sem <= 0:
                # Producer blocked — buffer full
                blocked_ops.append(thread)
                steps.append(SyncStep(
                    time=t,
                    action=f"{thread} blocked: buffer full (empty=0)",
                    active_thread=thread,
                    buffer=tuple(buffer),
                    buffer_size=buffer_size,
                    empty_sem=empty_sem,
                    full_sem=full_sem,
                ))
            else:
                empty_sem -= 1
                item_counter += 1
                item = f"item-{item_counter}"
                buffer.append(item)
                full_sem += 1
                steps.append(SyncStep(
                    time=t,
                    action=f"{thread} produced {item} → buffer={list(buffer)}",
                    active_thread=thread,
                    buffer=tuple(buffer),
                    buffer_size=buffer_size,
                    empty_sem=empty_sem,
                    full_sem=full_sem,
                ))
        else:  # "C"
            consumer_id += 1
            thread = f"Consumer-{consumer_id}"
            if full_sem <= 0:
                # Consumer blocked — buffer empty
                blocked_ops.append(thread)
                steps.append(SyncStep(
                    time=t,
                    action=f"{thread} blocked: buffer empty (full=0)",
                    active_thread=thread,
                    buffer=tuple(buffer),
                    buffer_size=buffer_size,
                    empty_sem=empty_sem,
                    full_sem=full_sem,
                ))
            else:
                full_sem -= 1
                item = buffer.popleft()
                empty_sem += 1
                steps.append(SyncStep(
                    time=t,
                    action=f"{thread} consumed {item} → buffer={list(buffer)}",
                    active_thread=thread,
                    buffer=tuple(buffer),
                    buffer_size=buffer_size,
                    empty_sem=empty_sem,
                    full_sem=full_sem,
                ))

    total_produced = sum(1 for s in steps if "produced" in s.action)
    total_consumed = sum(1 for s in steps if "consumed" in s.action)
    total_blocked = len(blocked_ops)

    return SyncResult(
        algorithm="Producer-Consumer (Bounded Buffer)",
        description=(
            f"Buffer size {buffer_size}, sequence length {len(sequence)}. "
            f"Produced: {total_produced}, Consumed: {total_consumed}, "
            f"Blocked: {total_blocked}."
        ),
        steps=steps,
        metrics={
            "buffer_size": buffer_size,
            "total_produced": total_produced,
            "total_consumed": total_consumed,
            "total_blocked": total_blocked,
            "final_buffer_count": len(buffer),
        },
    )
