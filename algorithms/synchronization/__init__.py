"""Process synchronization simulations.

Exports
-------
- ``semaphore``         – Counting semaphore wait/signal simulation
- ``producer_consumer`` – Bounded-buffer producer-consumer with semaphores
- ``readers_writers``   – Readers-Writers problem (readers preference)
- ``critical_section``  – Peterson's solution for mutual exclusion (2 processes)
"""
from algorithms.synchronization import (
    critical_section,
    producer_consumer,
    readers_writers,
    semaphore,
)

__all__ = [
    "critical_section",
    "producer_consumer",
    "readers_writers",
    "semaphore",
]
