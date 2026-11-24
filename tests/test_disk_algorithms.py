"""Tests for disk scheduling algorithms."""
from __future__ import annotations

import pytest
from algorithms.disk import simulate_disk, ALGORITHMS
from algorithms.disk.fcfs import disk_fcfs
from algorithms.disk.sstf import disk_sstf
from algorithms.disk.scan import disk_scan
from algorithms.disk.look import disk_look
from core.models import DiskResult, DiskStep


# ── Shared fixture ────────────────────────────────────────────────────────

REQUESTS = [98, 183, 37, 122, 14, 124, 65, 67]
HEAD = 53
DISK_SIZE = 200


# ── Helper ────────────────────────────────────────────────────────────────

def _total_seek(head: int, sequence: list[int]) -> int:
    """Compute total seek distance from head through the sequence."""
    total = 0
    current = head
    for t in sequence:
        total += abs(current - t)
        current = t
    return total


# ── FCFS ──────────────────────────────────────────────────────────────────

class TestFCFS:
    def test_serves_in_request_order(self) -> None:
        result = disk_fcfs(REQUESTS, HEAD)
        assert result.sequence == REQUESTS

    def test_total_seek(self) -> None:
        result = disk_fcfs(REQUESTS, HEAD)
        expected = _total_seek(HEAD, REQUESTS)
        assert result.total_seek == expected

    def test_seek_distances_match_sequence(self) -> None:
        result = disk_fcfs(REQUESTS, HEAD)
        current = HEAD
        for dist, track in zip(result.seek_distances, result.sequence):
            assert dist == abs(current - track)
            current = track

    def test_step_count_matches_sequence(self) -> None:
        result = disk_fcfs(REQUESTS, HEAD)
        assert len(result.steps) == len(result.sequence)

    def test_avg_seek(self) -> None:
        result = disk_fcfs(REQUESTS, HEAD)
        assert result.avg_seek == pytest.approx(result.total_seek / len(REQUESTS))

    def test_algorithm_label(self) -> None:
        result = disk_fcfs(REQUESTS, HEAD)
        assert result.algorithm == "FCFS"


# ── SSTF ──────────────────────────────────────────────────────────────────

class TestSSTF:
    def test_picks_nearest_track(self) -> None:
        result = disk_sstf(REQUESTS, HEAD)
        # From head 53, nearest is 65 (distance 12).
        assert result.sequence[0] == 65

    def test_second_pick(self) -> None:
        result = disk_sstf(REQUESTS, HEAD)
        # From 65, nearest is 67 (distance 2).
        assert result.sequence[1] == 67

    def test_all_requests_served(self) -> None:
        result = disk_sstf(REQUESTS, HEAD)
        assert sorted(result.sequence) == sorted(REQUESTS)

    def test_total_seek(self) -> None:
        result = disk_sstf(REQUESTS, HEAD)
        assert result.total_seek == _total_seek(HEAD, result.sequence)

    def test_step_count_matches_sequence(self) -> None:
        result = disk_sstf(REQUESTS, HEAD)
        assert len(result.steps) == len(result.sequence)

    def test_tie_break_lower_track(self) -> None:
        """When two tracks are equidistant, pick the lower one."""
        result = disk_sstf([40, 60], 50)
        assert result.sequence[0] == 40   # both 10 away, 40 < 60


# ── SCAN ──────────────────────────────────────────────────────────────────

class TestSCAN:
    def test_goes_right_then_reverses(self) -> None:
        result = disk_scan(REQUESTS, HEAD, direction="right", disk_size=DISK_SIZE)
        # Should serve all requests >= head in ascending order,
        # visit boundary (199), then requests < head in descending order.
        right = sorted(t for t in REQUESTS if t >= HEAD)
        left = sorted((t for t in REQUESTS if t < HEAD), reverse=True)
        assert result.sequence == right + [DISK_SIZE - 1] + left

    def test_goes_left_then_reverses(self) -> None:
        result = disk_scan(REQUESTS, HEAD, direction="left", disk_size=DISK_SIZE)
        left = sorted((t for t in REQUESTS if t < HEAD), reverse=True)
        right = sorted(t for t in REQUESTS if t >= HEAD)
        assert result.sequence == left + [0] + right

    def test_total_seek_includes_boundary(self) -> None:
        result = disk_scan(REQUESTS, HEAD, direction="right", disk_size=DISK_SIZE)
        # Manually compute: head→right requests→199→left requests
        right = sorted(t for t in REQUESTS if t >= HEAD)
        left = sorted((t for t in REQUESTS if t < HEAD), reverse=True)
        full_path = right + [DISK_SIZE - 1] + left
        expected = _total_seek(HEAD, full_path)
        assert result.total_seek == expected

    def test_step_count_matches_sequence(self) -> None:
        result = disk_scan(REQUESTS, HEAD, direction="right", disk_size=DISK_SIZE)
        assert len(result.steps) == len(result.sequence)

    def test_all_requests_served(self) -> None:
        result = disk_scan(REQUESTS, HEAD, direction="right", disk_size=DISK_SIZE)
        # sequence includes the boundary; filter it out to check requests
        served = [t for t in result.sequence if t != DISK_SIZE - 1]
        assert sorted(served) == sorted(REQUESTS)

    def test_no_boundary_visit_if_all_one_side(self) -> None:
        """If all requests are on one side, no boundary reversal needed."""
        reqs = [60, 70, 80]
        result = disk_scan(reqs, 50, direction="right", disk_size=200)
        # All to the right, no left requests → no boundary visit.
        assert result.sequence == [60, 70, 80]
        assert result.total_seek == _total_seek(50, [60, 70, 80])


# ── LOOK ──────────────────────────────────────────────────────────────────

class TestLOOK:
    def test_reverses_at_last_request_right(self) -> None:
        result = disk_look(REQUESTS, HEAD, direction="right", disk_size=DISK_SIZE)
        right = sorted(t for t in REQUESTS if t >= HEAD)
        left = sorted((t for t in REQUESTS if t < HEAD), reverse=True)
        assert result.sequence == right + left

    def test_reverses_at_last_request_left(self) -> None:
        result = disk_look(REQUESTS, HEAD, direction="left", disk_size=DISK_SIZE)
        left = sorted((t for t in REQUESTS if t < HEAD), reverse=True)
        right = sorted(t for t in REQUESTS if t >= HEAD)
        assert result.sequence == left + right

    def test_total_seek_no_boundary(self) -> None:
        """LOOK should NOT include boundary in its total seek (unlike SCAN)."""
        result = disk_look(REQUESTS, HEAD, direction="right", disk_size=DISK_SIZE)
        # Manually compute: head → rightmost request → leftmost request (no boundary).
        right = sorted(t for t in REQUESTS if t >= HEAD)
        left = sorted((t for t in REQUESTS if t < HEAD), reverse=True)
        expected = _total_seek(HEAD, right + left)
        assert result.total_seek == expected

    def test_look_less_seek_than_scan(self) -> None:
        """LOOK should have ≤ total seek compared to SCAN for same input."""
        scan = disk_scan(REQUESTS, HEAD, direction="right", disk_size=DISK_SIZE)
        look = disk_look(REQUESTS, HEAD, direction="right", disk_size=DISK_SIZE)
        assert look.total_seek <= scan.total_seek

    def test_step_count_matches_sequence(self) -> None:
        result = disk_look(REQUESTS, HEAD, direction="right", disk_size=DISK_SIZE)
        assert len(result.steps) == len(result.sequence)

    def test_all_requests_served(self) -> None:
        result = disk_look(REQUESTS, HEAD, direction="right", disk_size=DISK_SIZE)
        assert sorted(result.sequence) == sorted(REQUESTS)


# ── DiskStep structure ────────────────────────────────────────────────────

class TestStepStructure:
    """Verify the DiskStep dataclass contents for any algorithm."""

    @pytest.mark.parametrize("algo", ALGORITHMS)
    def test_first_step_head_is_initial(self, algo: str) -> None:
        result = simulate_disk(REQUESTS, HEAD, algo, disk_size=DISK_SIZE)
        assert result.steps[0].head_pos == HEAD

    @pytest.mark.parametrize("algo", ALGORITHMS)
    def test_last_step_served_has_all(self, algo: str) -> None:
        result = simulate_disk(REQUESTS, HEAD, algo, disk_size=DISK_SIZE)
        assert sorted(result.steps[-1].served) == sorted(REQUESTS)

    @pytest.mark.parametrize("algo", ALGORITHMS)
    def test_last_step_pending_is_empty(self, algo: str) -> None:
        result = simulate_disk(REQUESTS, HEAD, algo, disk_size=DISK_SIZE)
        assert result.steps[-1].pending == []

    @pytest.mark.parametrize("algo", ALGORITHMS)
    def test_result_is_dataclass(self, algo: str) -> None:
        result = simulate_disk(REQUESTS, HEAD, algo, disk_size=DISK_SIZE)
        assert isinstance(result, DiskResult)


# ── Dispatcher ────────────────────────────────────────────────────────────

class TestSimulateDisk:
    def test_unknown_algorithm_raises(self) -> None:
        with pytest.raises(ValueError, match="Unknown algorithm"):
            simulate_disk(REQUESTS, HEAD, "NOPE")

    def test_empty_requests_raises(self) -> None:
        with pytest.raises(ValueError, match="At least one request"):
            simulate_disk([], HEAD, "FCFS")

    @pytest.mark.parametrize("algo", ALGORITHMS)
    def test_single_request(self, algo: str) -> None:
        result = simulate_disk([100], HEAD, algo, disk_size=DISK_SIZE)
        assert result.sequence == [100]
        assert result.total_seek == abs(HEAD - 100)
        assert len(result.steps) == 1


# ── C-SCAN and C-LOOK ─────────────────────────────────────────────────────

class TestCircular:
    def test_cscan_textbook_total(self) -> None:
        r = simulate_disk(REQUESTS, HEAD, "C-SCAN", disk_size=DISK_SIZE)
        assert r.sequence == [65, 67, 98, 122, 124, 183, 199, 0, 14, 37]
        assert r.total_seek == 382

    def test_clook_textbook_total(self) -> None:
        r = simulate_disk(REQUESTS, HEAD, "C-LOOK", disk_size=DISK_SIZE)
        assert r.sequence == [65, 67, 98, 122, 124, 183, 14, 37]
        assert r.total_seek == 322

    @pytest.mark.parametrize("algo", ["C-SCAN", "C-LOOK"])
    @pytest.mark.parametrize("direction", ["right", "left"])
    def test_every_request_is_served_once(self, algo: str, direction: str) -> None:
        r = simulate_disk(REQUESTS, HEAD, algo, direction=direction, disk_size=DISK_SIZE)
        assert sorted(t for t in r.sequence if t in REQUESTS) == sorted(REQUESTS)
        assert r.total_seek == sum(r.seek_distances)
