from algorithms.synchronization import (
    critical_section,
    producer_consumer,
    readers_writers,
    semaphore,
)


def test_synchronization_modules_are_importable() -> None:
    assert all((critical_section, producer_consumer, readers_writers, semaphore))
