import pytest

from algorithms.memory.allocation import allocate
from algorithms.memory.page_replacement import simulate_pages
from algorithms.memory.paging import paging
from algorithms.memory.segmentation import segmentation

HOLES = [100, 500, 200, 300, 600]
PROCS = [("P1", 212), ("P2", 417), ("P3", 112), ("P4", 426)]
REFS = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]


def test_first_fit():
    r = allocate(HOLES, PROCS, "First Fit")
    assert r.allocation == {"P1": 100, "P2": 1100, "P3": 312, "P4": None}


def test_best_fit():
    r = allocate(HOLES, PROCS, "Best Fit")
    assert r.allocation == {"P1": 800, "P2": 100, "P3": 600, "P4": 1100}
    assert r.utilization == pytest.approx(100 * 1167 / 1700)


def test_worst_fit():
    r = allocate(HOLES, PROCS, "Worst Fit")
    assert r.allocation == {"P1": 1100, "P2": 100, "P3": 1312, "P4": None}


def test_allocation_layout_covers_memory():
    r = allocate(HOLES, PROCS, "First Fit")
    assert sum(b.size for b in r.layout) == 1700
    assert r.free_total + sum(b.size for b in r.layout if b.pid) == 1700


@pytest.mark.parametrize("holes,procs", [([], [("A", 1)]), ([0], []), ([5], [("A", 0)]),
                                         ([5], [("A", 1), ("A", 2)])])
def test_allocation_invalid(holes, procs):
    with pytest.raises(ValueError):
        allocate(holes, procs, "First Fit")


def test_paging_and_translation():
    r = paging(13, 4, 8, frozenset({1, 2}))
    assert r.page_table == {0: 0, 1: 3, 2: 4, 3: 5}
    assert r.internal_fragmentation == 3
    assert r.translate(10) == 18 and r.translate(12) == 20
    assert r.frame_table[1] == "other" and r.frame_table[6] is None
    assert r.utilization == pytest.approx(100 * 6 / 8)
    with pytest.raises(ValueError):
        r.translate(13)


def test_paging_not_enough_frames():
    with pytest.raises(ValueError, match="Not enough free frames"):
        paging(100, 4, 8)


def test_segmentation():
    r = segmentation(1000, [("code", 400), ("data", 300), ("stack", 200)])
    assert r.segment_table == {"code": (0, 400), "data": (400, 300), "stack": (700, 200)}
    assert r.translate("data", 120) == 520
    with pytest.raises(ValueError, match="Segmentation fault"):
        r.translate("data", 300)
    big = segmentation(500, [("a", 400), ("b", 300)])
    assert big.unplaced == ("b",)


@pytest.mark.parametrize("algo,faults", [("FIFO", 15), ("LRU", 12), ("Optimal", 9)])
def test_textbook_fault_counts(algo, faults):
    r = simulate_pages(REFS, 3, algo)
    assert r.faults == faults and r.hits == 20 - faults
    assert r.hit_ratio == pytest.approx((20 - faults) / 20)


def test_fifo_steps():
    r = simulate_pages(REFS, 3, "FIFO")
    assert r.steps[0].frames == (7, None, None)
    assert r.steps[3].replaced == 7 and r.steps[3].frames == (2, 0, 1)
    assert r.steps[4].hit


def test_belady_anomaly_fifo():
    seq = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
    assert simulate_pages(seq, 3, "FIFO").faults == 9
    assert simulate_pages(seq, 4, "FIFO").faults == 10


def test_repeated_references_and_single_frame():
    r = simulate_pages([5, 5, 5], 2, "LRU")
    assert (r.faults, r.hits) == (1, 2)
    assert simulate_pages([1, 2, 1, 2], 1, "FIFO").faults == 4


@pytest.mark.parametrize("refs,frames", [([], 3), ([1], 0), ([-1], 2)])
def test_page_replacement_invalid(refs, frames):
    with pytest.raises(ValueError):
        simulate_pages(refs, frames, "FIFO")