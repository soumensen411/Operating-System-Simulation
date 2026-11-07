"""Tests for process synchronization algorithms."""
import pytest
from algorithms.synchronization import (
    critical_section,
    producer_consumer,
    readers_writers,
    semaphore,
)
from core.models import SyncResult, SyncStep


# ── Semaphore ───────────────────────────────────────────────────────

class TestSemaphore:
    def test_basic_decrement_increment(self):
        result = semaphore.simulate(2, [("P1", "wait"), ("P2", "wait"), ("P1", "signal")])
        assert isinstance(result, SyncResult)
        assert result.algorithm == "Counting Semaphore"
        # initial=2, wait→1, wait→0, signal→1
        values = [s.semaphore_value for s in result.steps]
        assert values == [2, 1, 0, 1]

    def test_blocking_when_zero(self):
        result = semaphore.simulate(1, [("P1", "wait"), ("P2", "wait")])
        # initial=1, wait→0, wait→-1 (P2 blocked)
        assert result.steps[-1].semaphore_value == -1
        assert "P2" in result.steps[-1].blocked_queue
        assert "blocked" in result.steps[-1].action

    def test_signal_wakes_blocked(self):
        result = semaphore.simulate(0, [("P1", "wait"), ("P2", "signal")])
        # initial=0, P1 wait→-1 (blocked), P2 signal→0 (wakes P1)
        assert result.steps[1].semaphore_value == -1
        assert "P1" in result.steps[1].blocked_queue
        assert result.steps[2].semaphore_value == 0
        assert result.steps[2].blocked_queue == ()
        assert "wakes P1" in result.steps[2].action

    def test_multiple_blocked_fifo(self):
        ops = [("P1", "wait"), ("P2", "wait"), ("P3", "wait"), ("P4", "signal")]
        result = semaphore.simulate(1, ops)
        # initial=1, P1 proceeds(0), P2 blocked(-1), P3 blocked(-2), P4 signal(-1) wakes P2
        assert result.steps[3].blocked_queue == ("P2", "P3")
        assert "wakes P2" in result.steps[4].action
        assert result.steps[4].blocked_queue == ("P3",)

    def test_invalid_initial_value(self):
        with pytest.raises(ValueError, match="Initial semaphore"):
            semaphore.simulate(-1, [("P1", "wait")])

    def test_invalid_operation(self):
        with pytest.raises(ValueError, match="Unknown operation"):
            semaphore.simulate(1, [("P1", "invalid")])

    def test_empty_operations(self):
        with pytest.raises(ValueError, match="At least one"):
            semaphore.simulate(1, [])

    def test_metrics(self):
        result = semaphore.simulate(2, [("P1", "wait"), ("P1", "signal"), ("P2", "wait")])
        assert result.metrics["total_waits"] == 2
        assert result.metrics["total_signals"] == 1
        assert result.metrics["initial_value"] == 2
        assert result.metrics["final_value"] == 1


# ── Producer-Consumer ──────────────────────────────────────────────

class TestProducerConsumer:
    def test_basic_produce_consume(self):
        result = producer_consumer.simulate(3, ["P", "P", "C"])
        assert isinstance(result, SyncResult)
        assert result.algorithm == "Producer-Consumer (Bounded Buffer)"
        # After 2 produces: buffer has 2 items; after 1 consume: 1 item
        assert len(result.steps[-1].buffer) == 1

    def test_buffer_fills_correctly(self):
        result = producer_consumer.simulate(2, ["P", "P"])
        # Buffer should be full
        assert len(result.steps[-1].buffer) == 2
        assert result.steps[-1].empty_sem == 0
        assert result.steps[-1].full_sem == 2

    def test_buffer_empties_correctly(self):
        result = producer_consumer.simulate(3, ["P", "P", "C", "C"])
        assert len(result.steps[-1].buffer) == 0
        assert result.steps[-1].empty_sem == 3
        assert result.steps[-1].full_sem == 0

    def test_producer_blocked_when_full(self):
        result = producer_consumer.simulate(1, ["P", "P"])
        # Second produce should be blocked
        assert "blocked" in result.steps[-1].action.lower()

    def test_consumer_blocked_when_empty(self):
        result = producer_consumer.simulate(2, ["C"])
        assert "blocked" in result.steps[-1].action.lower()

    def test_sequence_PPCpc(self):
        result = producer_consumer.simulate(2, ["P", "P", "C", "P", "C", "C"])
        # After: P(1), P(2), C(1), P(2), C(1), C(0)
        buffers = [len(s.buffer) for s in result.steps]
        assert buffers == [0, 1, 2, 1, 2, 1, 0]

    def test_invalid_buffer_size(self):
        with pytest.raises(ValueError, match="Buffer size"):
            producer_consumer.simulate(0, ["P"])

    def test_invalid_operation(self):
        with pytest.raises(ValueError, match="Unknown operation"):
            producer_consumer.simulate(3, ["X"])

    def test_metrics(self):
        result = producer_consumer.simulate(3, ["P", "P", "C"])
        assert result.metrics["total_produced"] == 2
        assert result.metrics["total_consumed"] == 1
        assert result.metrics["total_blocked"] == 0


# ── Peterson's Solution (Critical Section) ─────────────────────────

class TestCriticalSection:
    def test_single_enter_exit(self):
        result = critical_section.simulate([("P0", "enter"), ("P0", "exit")])
        assert isinstance(result, SyncResult)
        assert result.algorithm == "Peterson's Solution (Mutual Exclusion)"
        # P0 enters CS, then exits
        assert result.steps[1].in_cs == "P0"
        assert result.steps[2].in_cs is None

    def test_mutual_exclusion(self):
        """When P0 is in CS and P1 tries to enter, P1 must wait."""
        seq = [("P0", "enter"), ("P1", "enter"), ("P0", "exit")]
        result = critical_section.simulate(seq)
        # After P0 enters: in_cs = P0
        assert result.steps[1].in_cs == "P0"
        # After P1 tries: P1 is waiting, P0 still in CS
        assert result.steps[2].in_cs == "P0"
        assert "P1" in result.steps[2].waiting
        # After P0 exits: P1 should enter
        assert result.steps[3].in_cs == "P1"
        assert result.steps[3].waiting == ()

    def test_no_contention(self):
        """P0 enters and exits, then P1 enters — no waiting."""
        seq = [("P0", "enter"), ("P0", "exit"), ("P1", "enter"), ("P1", "exit")]
        result = critical_section.simulate(seq)
        assert result.steps[1].in_cs == "P0"
        assert result.steps[2].in_cs is None
        assert result.steps[3].in_cs == "P1"
        assert result.steps[4].in_cs is None

    def test_flag_values(self):
        result = critical_section.simulate([("P0", "enter")])
        # After P0 enters, flag[0] should be True
        assert result.steps[1].flag[0] is True

    def test_p1_enters_first(self):
        result = critical_section.simulate([("P1", "enter"), ("P1", "exit")])
        assert result.steps[1].in_cs == "P1"
        assert result.steps[1].flag[1] is True
        assert result.steps[2].in_cs is None
        assert result.steps[2].flag[1] is False

    def test_invalid_process(self):
        with pytest.raises(ValueError, match="Invalid process"):
            critical_section.simulate([("P2", "enter")])

    def test_invalid_action(self):
        with pytest.raises(ValueError, match="Invalid action"):
            critical_section.simulate([("P0", "run")])

    def test_empty_sequence(self):
        with pytest.raises(ValueError, match="At least one"):
            critical_section.simulate([])

    def test_mutual_exclusion_metric(self):
        seq = [("P0", "enter"), ("P1", "enter"), ("P0", "exit"), ("P1", "exit")]
        result = critical_section.simulate(seq)
        assert result.metrics["mutual_exclusion_violations"] == 0


# ── Readers-Writers ────────────────────────────────────────────────

class TestReadersWriters:
    def test_single_reader(self):
        result = readers_writers.simulate([("R", 0)])
        assert isinstance(result, SyncResult)
        assert result.algorithm == "Readers-Writers (Readers Preference)"
        assert result.metrics["total_readers"] == 1

    def test_concurrent_readers(self):
        """Multiple readers at the same time should all be active."""
        result = readers_writers.simulate([("R", 0), ("R", 1), ("R", 2)])
        # Find the step with maximum active readers
        max_readers = max(len(s.active_readers) for s in result.steps)
        assert max_readers == 3  # all 3 readers should be concurrent

    def test_writer_exclusive(self):
        result = readers_writers.simulate([("W", 0)])
        assert result.metrics["total_writers"] == 1
        # The writer should have been active
        writer_steps = [s for s in result.steps if s.active_writers]
        assert len(writer_steps) > 0

    def test_writer_waits_for_readers(self):
        """A writer arriving while readers are active should wait."""
        result = readers_writers.simulate([("R", 0), ("W", 1)])
        # The writer should be waiting while readers are active
        waiting_steps = [s for s in result.steps if s.waiting]
        assert len(waiting_steps) > 0

    def test_readers_preference_allows_concurrent_reads(self):
        """Two readers arriving should both be active simultaneously."""
        result = readers_writers.simulate([("R", 0), ("R", 0)])
        # Both readers should be in active_readers at some step
        max_readers = max(len(s.active_readers) for s in result.steps)
        assert max_readers >= 2

    def test_invalid_kind(self):
        with pytest.raises(ValueError, match="Unknown event kind"):
            readers_writers.simulate([("X", 0)])

    def test_empty_sequence(self):
        with pytest.raises(ValueError, match="At least one"):
            readers_writers.simulate([])

    def test_metrics(self):
        result = readers_writers.simulate([("R", 0), ("R", 1), ("W", 2)])
        assert result.metrics["total_readers"] == 2
        assert result.metrics["total_writers"] == 1
        assert result.metrics["max_concurrent_readers"] >= 2
