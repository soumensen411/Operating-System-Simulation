"""Known-answer and regression tests from the algorithm audit.

Expected values are hand-computed (textbook examples), not taken from program output.
"""
import pytest

from algorithms.bankers.safety import check_safety, request_resources
from algorithms.cpu_scheduling.engine import simulate as cpu
from algorithms.disk import simulate_disk
from algorithms.filesystem.allocation import simulate_fs
from algorithms.filesystem.directory import build_tree
from algorithms.memory.allocation import allocate
from algorithms.memory.page_replacement import simulate_pages
from algorithms.memory.paging import paging
from algorithms.memory.segmentation import segmentation
from algorithms.security.authentication import crack_seconds, entropy_bits, format_duration
from algorithms.security.permissions import apply_umask, check_access, parse_mode
from algorithms.synchronization import (
    critical_section,
    producer_consumer,
    readers_writers,
    semaphore,
)
from core.models import Process


def P(*rows):
    return [Process(f"P{i + 1}", a, b) for i, (a, b) in enumerate(rows)]


# ── CPU scheduling ──────────────────────────────────────────────────
def test_fcfs_textbook():
    m = cpu(P((0, 24), (0, 3), (0, 3)), "FCFS").metrics
    assert (m["avg_waiting"], m["avg_turnaround"]) == (17.0, 27.0)


def test_rr_textbook_q4():
    m = cpu(P((0, 24), (0, 3), (0, 3)), "RR", quantum=4).metrics
    assert m["avg_waiting"] == pytest.approx(17 / 3)      # waits 6, 4, 7


def test_sjf_vs_srtf_textbook():
    procs = P((0, 8), (1, 4), (2, 9), (3, 5))
    assert cpu(procs, "SRTF").metrics["avg_waiting"] == 6.5
    assert cpu(procs, "SJF").metrics["avg_waiting"] == 7.75


def test_cpu_utilization_ignores_idle_before_first_arrival():
    # Regression: A arrives at t=5 and runs 5..10 => the CPU is 100% busy while work exists.
    assert cpu(P((5, 5)), "FCFS").metrics["cpu_utilization"] == 100.0


def test_cpu_utilization_counts_idle_between_jobs():
    # busy 2 + 2 over the span 0..7 => 4/7
    assert cpu(P((0, 2), (5, 2)), "FCFS").metrics["cpu_utilization"] == pytest.approx(400 / 7)


# ── Banker's ────────────────────────────────────────────────────────
ALLOC = [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]]
MAX = [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]]


def test_bankers_safe_sequence_textbook():
    r = check_safety(ALLOC, MAX, [3, 3, 2])
    assert r.safe and r.sequence == (1, 3, 4, 0, 2)
    assert r.need[0] == (7, 4, 3) and r.need[1] == (1, 2, 2)


def test_bankers_request_cases_textbook():
    ok = request_resources(ALLOC, MAX, [3, 3, 2], 1, [1, 0, 2])
    assert ok.granted and ok.available == [2, 3, 0]
    # Post-grant, available is (2,3,0): P4 asking (3,3,0) must wait.
    assert request_resources(ok.allocation, MAX, ok.available, 4, [3, 3, 0]).stage == "wait"
    # In the original state it fits the available vector but leaves (0,0,2): no need fits => unsafe.
    assert request_resources(ALLOC, MAX, [3, 3, 2], 4, [3, 3, 0]).stage == "unsafe"
    # After P1's grant, P0 asking (0,2,0) leaves an unsafe state.
    assert request_resources(ok.allocation, MAX, ok.available, 0, [0, 2, 0]).stage == "unsafe"
    # Asking for more than the declared need is invalid.
    assert request_resources(ALLOC, MAX, [3, 3, 2], 1, [9, 0, 0]).stage == "invalid"


# ── Memory ──────────────────────────────────────────────────────────
HOLES = [100, 500, 200, 300, 600]
PROCS = [("P1", 212), ("P2", 417), ("P3", 112), ("P4", 426)]


@pytest.mark.parametrize("strategy,expected", [
    ("First Fit", {"P1": 100, "P2": 1100, "P3": 312, "P4": None}),
    ("Best Fit", {"P1": 800, "P2": 100, "P3": 600, "P4": 1100}),
    ("Worst Fit", {"P1": 1100, "P2": 100, "P3": 1312, "P4": None}),
])
def test_allocation_strategies_textbook(strategy, expected):
    assert allocate(HOLES, PROCS, strategy).allocation == expected


def test_paging_fragmentation_and_mapping():
    r = paging(1000, 256, 8)            # 4 pages, 4*256-1000 = 24 bytes wasted
    assert r.num_pages == 4 and r.internal_fragmentation == 24
    assert r.page_table == {0: 0, 1: 1, 2: 2, 3: 3}


def test_segmentation_translate_and_limit():
    r = segmentation(1000, [("code", 400), ("data", 300)])
    base, limit = r.segment_table["data"]
    assert (base, limit) == (400, 300) and r.translate("data", 299) == 699
    with pytest.raises(ValueError, match="Segmentation fault"):
        r.translate("data", 300)


REFS = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]


def test_page_replacement_textbook_faults():
    assert [simulate_pages(REFS, 3, a).faults for a in ("FIFO", "LRU", "Optimal")] == [15, 12, 9]


def test_beladys_anomaly():
    s = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
    assert simulate_pages(s, 3, "FIFO").faults == 9
    assert simulate_pages(s, 4, "FIFO").faults == 10


# ── Disk ────────────────────────────────────────────────────────────
Q = [98, 183, 37, 122, 14, 124, 65, 67]


@pytest.mark.parametrize("algo,total", [("FCFS", 640), ("SSTF", 236), ("SCAN", 331),
                                         ("C-SCAN", 382), ("LOOK", 299), ("C-LOOK", 322)])
def test_disk_textbook_totals(algo, total):
    assert simulate_disk(Q, 53, algo, "right", 200).total_seek == total


@pytest.mark.parametrize("algo", ["SCAN", "C-SCAN", "LOOK", "C-LOOK"])
def test_disk_request_at_head_is_served_first_going_left(algo):
    # Regression: it used to wait for a full sweep and return (SCAN total was 100).
    r = simulate_disk([50, 30], 50, algo, "left", 100)
    assert r.sequence[:2] == [50, 30] and r.total_seek == 20


def test_disk_rejects_out_of_range_input():
    for args in (([250], 50), ([-1], 50), ([10], 999)):
        with pytest.raises(ValueError, match="outside the disk"):
            simulate_disk(args[0], args[1], "FCFS", "right", 200)
    with pytest.raises(ValueError, match="Direction"):
        simulate_disk([10], 5, "SCAN", "up", 200)


def test_disk_duplicates_cost_nothing_extra():
    assert simulate_disk([10, 10, 10], 10, "FCFS", "right", 50).total_seek == 0


# ── Synchronization ─────────────────────────────────────────────────
def test_rw_reader_waits_while_writer_active():
    r = readers_writers.simulate([("W", 0), ("R", 1)])
    for s in r.steps:                      # exclusion must hold at every step
        assert not (s.active_readers and s.active_writers)
    assert r.steps[2].waiting == ("R1",)


def test_rw_all_chained_writers_finish():
    # Regression: W2 and W3 were left active forever.
    last = readers_writers.simulate([("W", 0), ("W", 1), ("W", 2)]).steps[-1]
    assert last.active_writers == () and last.rw_mutex_locked is False


def test_rw_waiting_reader_admitted_after_writer():
    r = readers_writers.simulate([("W", 0), ("R", 1), ("R", 2)])
    assert any(s.active_readers == ("R1", "R2") for s in r.steps)
    assert r.steps[-1].active_readers == ()


def test_rw_never_violates_exclusion_on_random_mixes():
    import random
    rng = random.Random(7)
    for _ in range(200):
        seq = [(rng.choice("RW"), rng.randint(0, 4)) for _ in range(rng.randint(1, 8))]
        r = readers_writers.simulate(seq)
        assert all(len(s.active_writers) <= 1 and not (s.active_writers and s.active_readers)
                   for s in r.steps)
        assert r.steps[-1].active_readers == () and r.steps[-1].active_writers == ()


def test_producer_blocked_resumes_when_consumer_frees_slot():
    r = producer_consumer.simulate(1, ["P", "P", "C", "C"])
    assert r.metrics["total_produced"] == 2 and r.metrics["total_consumed"] == 2
    assert r.metrics["still_blocked"] == 0 and r.steps[-1].buffer == ()


def test_consumer_blocked_resumes_when_item_arrives():
    r = producer_consumer.simulate(2, ["C", "P"])
    assert r.metrics["total_consumed"] == 1 and r.steps[-1].buffer == ()


def test_producer_consumer_buffer_never_exceeds_capacity():
    import random
    rng = random.Random(3)
    for _ in range(200):
        n = rng.randint(1, 4)
        r = producer_consumer.simulate(n, [rng.choice("PC") for _ in range(rng.randint(1, 12))])
        assert all(0 <= len(s.buffer) <= n and s.empty_sem + s.full_sem == n for s in r.steps)


def test_peterson_rejects_invalid_sequences():
    with pytest.raises(ValueError, match="already holds or awaits"):
        critical_section.simulate([("P0", "enter"), ("P0", "enter")])
    with pytest.raises(ValueError, match="not in the critical section"):
        critical_section.simulate([("P0", "exit")])


def test_semaphore_blocked_process_cannot_act():
    with pytest.raises(ValueError, match="is blocked"):
        semaphore.simulate(0, [("A", "wait"), ("A", "wait")])


# ── File system ─────────────────────────────────────────────────────
def test_tree_handles_name_used_as_file_and_directory():
    # Regression: AttributeError on '/a/b' followed by '/a/b/c'.
    for names in (["/a/b", "/a/b/c"], ["/a/b/c", "/a/b"]):
        rows = build_tree(names)
        assert (2, "b/", True) in rows and (3, "c", False) in rows and (2, "b", False) in rows


def test_contiguous_full_disk_is_not_called_fragmentation():
    r = simulate_fs("Contiguous", 8, [("create", "a", 8), ("create", "b", 1)])
    assert "Not enough free space" in r.steps[-1].note


# ── Security ────────────────────────────────────────────────────────
def test_very_long_password_does_not_overflow():
    # Regression: 2.0 ** bits raised OverflowError beyond ~1024 bits.
    assert format_duration(crack_seconds(entropy_bits("Aa1!" * 60), 1e10)) == "over a billion years"


def test_umask_and_symbolic_mode():
    assert apply_umask(0o666, 0o022) == 0o644 and apply_umask(0o777, 0o027) == 0o750
    assert parse_mode("rwxr-xr--") == 0o754


def test_posix_owner_class_wins_over_group():
    # 0o040: owner has no rights even though the group has read => owner is denied.
    assert check_access(0o040, 1000, 100, 1000, [100], "r")[0] is False
    assert check_access(0o040, 1000, 100, 2000, [100], "r")[0] is True


# ── Test isolation ──────────────────────────────────────────────────
def test_suite_never_uses_the_real_history_database():
    # Regression: running pytest used to write into data/os_simulator.db (the user's real history).
    from database.database import DB_PATH
    assert "ossim-test-" in str(DB_PATH)
