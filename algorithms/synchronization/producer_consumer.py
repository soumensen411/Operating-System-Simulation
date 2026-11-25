"""Bounded-buffer producer-consumer simulation with semaphores.

Models the classic producer-consumer problem using three semaphores:
- ``empty`` (initially buffer_size): counts available slots.
- ``full``  (initially 0): counts items in the buffer.
- ``mutex`` (binary) is implicit: this step-by-step model runs one operation at a time, so the
  buffer is never touched concurrently and no mutex state is shown.

The simulation is driven by a caller-supplied *sequence* of ``"P"``
(produce) and ``"C"`` (consume) operations.
"""
from __future__ import annotations

from collections import deque

from core.models import SyncResult, SyncStep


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
    blocked_prod: deque[str] = deque()   # blocked on empty == 0
    blocked_cons: deque[str] = deque()   # blocked on full == 0
    blocks = 0

    def snap(t: int, action: str, thread: str | None) -> None:
        steps.append(SyncStep(time=t, action=action, active_thread=thread,
                              buffer=tuple(buffer), buffer_size=buffer_size,
                              empty_sem=empty_sem, full_sem=full_sem))

    def produce(t: int, thread: str, resumed: bool = False) -> None:
        nonlocal empty_sem, full_sem, item_counter
        empty_sem -= 1
        item_counter += 1
        item = f"item-{item_counter}"
        buffer.append(item)
        full_sem += 1
        snap(t, f"{thread} {'resumed and ' if resumed else ''}produced {item} "
                f"-> buffer={list(buffer)}", thread)
        if blocked_cons:                      # an item now exists: wake the oldest consumer
            consume(t, blocked_cons.popleft(), resumed=True)

    def consume(t: int, thread: str, resumed: bool = False) -> None:
        nonlocal empty_sem, full_sem
        full_sem -= 1
        item = buffer.popleft()
        empty_sem += 1
        snap(t, f"{thread} {'resumed and ' if resumed else ''}consumed {item} "
                f"-> buffer={list(buffer)}", thread)
        if blocked_prod:                      # a slot is free: wake the oldest producer
            produce(t, blocked_prod.popleft(), resumed=True)

    snap(0, f"Initial state: buffer_size={buffer_size}", None)

    producer_id = consumer_id = 0
    for t, op in enumerate(sequence, start=1):
        if op == "P":
            producer_id += 1
            thread = f"Producer-{producer_id}"
            if empty_sem <= 0:
                blocks += 1
                blocked_prod.append(thread)
                snap(t, f"{thread} blocked: buffer full (empty=0)", thread)
            else:
                produce(t, thread)
        else:  # "C"
            consumer_id += 1
            thread = f"Consumer-{consumer_id}"
            if full_sem <= 0:
                blocks += 1
                blocked_cons.append(thread)
                snap(t, f"{thread} blocked: buffer empty (full=0)", thread)
            else:
                consume(t, thread)

    total_produced = sum(1 for s in steps if "produced" in s.action)
    total_consumed = sum(1 for s in steps if "consumed" in s.action)
    total_blocked = blocks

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
            "still_blocked": len(blocked_prod) + len(blocked_cons),
        },
    )
