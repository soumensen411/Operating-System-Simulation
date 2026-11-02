from algorithms.disk import fcfs, look, scan, sstf


def test_disk_modules_are_importable() -> None:
    assert all((fcfs, look, scan, sstf))
