"""Boundary values, labels and metrics with hand-computed expectations.

These close gaps found by mutation testing: the logic was already covered by the differential
tests, but exact limits, names and numbers were not.
"""
import math

import pytest

from algorithms.bankers.safety import all_safe_sequences
from algorithms.cpu_scheduling.engine import simulate as cpu
from algorithms.disk import simulate_disk
from algorithms.filesystem.allocation import format_blocks, parse_ops, simulate_fs
from algorithms.memory.allocation import allocate
from algorithms.memory.paging import paging
from algorithms.memory.segmentation import segmentation
from algorithms.security import authentication as auth
from algorithms.security.access_matrix import run_requests
from algorithms.security.permissions import parse_mode
from algorithms.synchronization import critical_section, producer_consumer, readers_writers
from core.models import Process


# ── CPU ─────────────────────────────────────────────────────────────
def test_round_robin_requires_positive_quantum():
    p = [Process("A", 0, 3)]
    for q in (0, -1, None):
        with pytest.raises(ValueError, match="quantum"):
            cpu(p, "RR", quantum=q)
    assert cpu(p, "RR", quantum=1).stats[0].completion == 3


def test_algorithm_label_marks_preemptive_priority():
    p = [Process("A", 0, 3, 1)]
    assert cpu(p, "Priority").algorithm == "Priority"
    assert cpu(p, "Priority", preemptive=True).algorithm == "Priority(P)"


# ── Banker's ────────────────────────────────────────────────────────
def test_all_safe_sequences_honours_limit():
    zero = [[0], [0], [0]]
    assert len(all_safe_sequences(zero, zero, [0])) == 6          # 3! orderings
    assert len(all_safe_sequences(zero, zero, [0], limit=1)) == 1
    assert len(all_safe_sequences(zero, zero, [0], limit=2)) == 2


# ── Memory ──────────────────────────────────────────────────────────
def test_exact_fit_leaves_no_zero_size_hole():
    r = allocate([100], [("A", 100)], "First Fit")
    assert r.allocation == {"A": 0}
    assert all(b.size > 0 for b in r.steps[-1].layout)


def test_paging_translation_with_occupied_frames():
    # frames 0 and 2 are taken -> pages 0..3 land in frames 1, 3, 4, 5 (4 x 256 - 1000 = 24 waste)
    r = paging(1000, 256, 6, frozenset({0, 2}))
    assert r.page_table == {0: 1, 1: 3, 2: 4, 3: 5} and r.internal_fragmentation == 24
    assert (r.translate(0), r.translate(300), r.translate(999)) == (256, 812, 1511)
    for bad in (-1, 1000):
        with pytest.raises(ValueError, match="outside the process"):
            r.translate(bad)


def test_paging_rejects_bad_arguments():
    for args in ((0, 256, 4), (100, 0, 4), (100, 256, 0)):
        with pytest.raises(ValueError, match="positive"):
            paging(*args)
    with pytest.raises(ValueError, match="outside memory"):
        paging(100, 10, 4, frozenset({4}))
    with pytest.raises(ValueError, match="Not enough free frames"):
        paging(5000, 256, 4)
    assert paging(1024, 256, 4).num_pages == 4                    # exactly full is fine


def test_segment_offset_limits():
    r = segmentation(1000, [("code", 400)])
    assert r.translate("code", 0) == 0 and r.translate("code", 399) == 399
    for bad in (-1, 400):
        with pytest.raises(ValueError, match="Segmentation fault"):
            r.translate("code", bad)
    with pytest.raises(ValueError, match="not in memory"):
        r.translate("heap", 0)


# ── Disk ────────────────────────────────────────────────────────────
def test_disk_range_limits_are_exact():
    assert simulate_disk([0], 0, "FCFS", "right", 1).total_seek == 0     # one-track disk
    assert simulate_disk([199], 199, "SCAN", "left", 200).total_seek == 0
    with pytest.raises(ValueError, match="at least 1"):
        simulate_disk([0], 0, "FCFS", "right", 0)
    with pytest.raises(ValueError, match="Head position"):
        simulate_disk([0], 200, "FCFS", "right", 200)
    with pytest.raises(ValueError, match="Track 200"):
        simulate_disk([200], 0, "FCFS", "right", 200)


# ── File system ─────────────────────────────────────────────────────
def test_fs_metrics_contiguous_first_fit():
    # a:0-2, b:3-4, delete a, c(4) cannot use the 3-block hole -> lands at 5-8
    ops = [("create", "a", 3), ("create", "b", 2), ("delete", "a", 0), ("create", "c", 4)]
    m = simulate_fs("Contiguous", 10, ops).metrics
    assert m["used_blocks"] == 6 and m["free_blocks"] == 4 and m["utilization"] == 60.0
    assert m["largest_free_run"] == 3 and m["external_fragmentation"] == 25.0   # 1 - 3/4
    assert m["failed_ops"] == 0 and m["overhead_blocks"] == 0


def test_fs_linked_read_counts_head_jumps():
    ops = [("create", "a", 2), ("create", "b", 2), ("create", "c", 2), ("delete", "b", 0),
           ("create", "d", 3), ("read", "d", 0)]
    r = simulate_fs("Linked", 8, ops)
    d = next(f for f in r.steps[-1].files if f.name == "d")
    assert d.blocks == (2, 3, 6) and d.extents == 2
    assert "Read 3 blocks with 1 head jump " in r.steps[-1].note        # 3 -> 6 is the only jump
    assert r.metrics["avg_head_jumps"] == 1.0
    assert r.metrics["used_blocks"] == 7 and r.metrics["utilization"] == 87.5
    assert r.metrics["external_fragmentation"] == 0.0                   # one free block, one run


def test_fs_indexed_overhead_and_read_path():
    r = simulate_fs("Indexed", 16, [("create", "f", 5), ("read", "f", 0)])
    f = r.steps[-1].files[0]
    assert len(f.index_blocks) == 2 and len(f.blocks) == 5               # ceil(5 / 4) index blocks
    assert r.metrics["overhead_blocks"] == 2 and r.metrics["used_blocks"] == 7
    assert "Read 7 blocks" in r.steps[-1].note


def test_fs_disk_size_limits_and_op_parsing():
    for n in (3, 257):
        with pytest.raises(ValueError, match="between 4 and 256"):
            simulate_fs("Linked", n, [])
    simulate_fs("Linked", 4, [])
    simulate_fs("Linked", 256, [])
    assert parse_ops("create a 1") == [("create", "a", 1)]
    for bad in ("create a 0", "create a x", "create a"):
        with pytest.raises(ValueError):
            parse_ops(bad)


def test_format_blocks():
    assert format_blocks([]) == "-" and format_blocks([3]) == "3"
    assert format_blocks([0, 1, 2, 5, 7, 8]) == "0-2, 5, 7-8"


# ── Security ────────────────────────────────────────────────────────
def test_charset_sizes():
    assert [auth.charset_size(s) for s in ("abc", "aA", "a1", "a ", "a!", "é")] == [
        26, 52, 36, 59, 59, 100]


def test_entropy_values():
    assert auth.entropy_bits("") == 0.0
    assert auth.entropy_bits("abc") == pytest.approx(3 * math.log2(26))
    assert auth.entropy_bits("password") == pytest.approx(math.log2(len(auth.COMMON)))


@pytest.mark.parametrize("bits,label", [
    (27.99, "Very weak"), (28, "Weak"), (35.99, "Weak"), (36, "Fair"), (59.99, "Fair"),
    (60, "Strong"), (79.99, "Strong"), (80, "Very strong")])
def test_strength_band_edges(bits, label):
    assert auth.strength(bits) == label


def test_crack_time_and_duration_text():
    assert auth.crack_seconds(1, 4) == pytest.approx(0.25) and auth.crack_seconds(11, 1) == 1024
    assert auth.crack_seconds(0, 1) == 1.0
    year = 31_557_600
    cases = {0.5: "under a second", 1: "1 second", 59: "59 seconds", 60: "1 minute",
             3600: "1 hour", 86_400: "1 day", year: "1 year", 2 * year: "2 years",
             5e8 * year: "500,000,000 years", 1e9 * year: "over a billion years"}
    for secs, text in cases.items():
        assert auth.format_duration(secs) == text, secs


def test_hash_verify_round_trip():
    salt, digest = auth.hash_password("s3cret", bytes(16), iterations=10)
    assert auth.verify_password("s3cret", salt, digest, iterations=10)
    assert not auth.verify_password("S3cret", salt, digest, iterations=10)


def test_parse_mode_forms_and_errors():
    assert parse_mode("755") == 0o755 and parse_mode("0644") == 0o644
    assert parse_mode("rwxr-xr--") == 0o754 and parse_mode("---------") == 0
    for bad in ("888", "75", "75555", "rwx", "wrxr-xr--", ""):
        with pytest.raises(ValueError):
            parse_mode(bad)
    with pytest.raises(ValueError, match="position 1"):
        parse_mode("wrxr-xr--")


def test_access_matrix_messages():
    m = {("D1", "F1"): frozenset("o")}
    r = run_requests(["D1", "D2"], ["F1"], m, [("D1", "grant", "r", "F1", "D2"),
                                               ("D1", "revoke", "r", "F1", "D2")])
    assert [s.reason for s in r.steps] == ["D1 gave r to D2 on F1", "D1 removed r from D2 on F1"]
    assert r.metrics["matrix_changes"] == 2


# ── Synchronization ─────────────────────────────────────────────────
def test_peterson_metrics_count_entries_and_exits():
    # asymmetric on purpose: 2 entries but only 1 exit, so swapped counters would be caught
    r = critical_section.simulate([("P0", "enter"), ("P0", "exit"), ("P1", "enter")])
    assert r.metrics["total_entries"] == 2 and r.metrics["total_exits"] == 1


def test_producer_consumer_reports_operations_left_blocked():
    r = producer_consumer.simulate(1, ["P", "P", "P"])
    assert r.metrics["total_blocked"] == 2 and r.metrics["still_blocked"] == 2
    assert r.metrics["total_produced"] == 1


def test_readers_go_first_when_arrival_times_tie():
    r = readers_writers.simulate([("W", 0), ("R", 0)])
    assert r.steps[1].active_thread == "R1" and r.steps[2].active_thread == "W1"


def test_disk_error_messages_name_the_valid_range():
    with pytest.raises(ValueError, match=r"0 to 199"):
        simulate_disk([5], 200, "FCFS", "right", 200)
    with pytest.raises(ValueError, match=r"0 to 199"):
        simulate_disk([200], 5, "FCFS", "right", 200)


def test_contiguous_failure_message_distinguishes_full_from_fragmented():
    # 6 blocks: a0-1 b2 c3-4 d5; deleting a and c leaves 4 free blocks in two runs of 2.
    ops = [("create", "a", 2), ("create", "b", 1), ("create", "c", 2), ("create", "d", 1),
           ("delete", "a", 0), ("delete", "c", 0), ("create", "e", 4), ("create", "f", 5)]
    r = simulate_fs("Contiguous", 6, ops)
    assert not r.steps[6].ok and "external fragmentation" in r.steps[6].note   # 4 free, no run
    assert not r.steps[7].ok and "Not enough free space" in r.steps[7].note    # 5 > 4 free


def test_fs_allocation_notes_describe_extents():
    ops = [("create", "a", 2), ("create", "b", 2), ("delete", "a", 0), ("create", "c", 3)]
    assert "as one extent" in simulate_fs("Contiguous", 8, ops[:2]).steps[0].note
    note = simulate_fs("Linked", 8, ops).steps[-1].note        # blocks 0-1 and 4: two extents
    assert "split over 2 extents" in note and "as one extent" not in note
