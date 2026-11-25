import pytest

from algorithms.cpu_scheduling.engine import simulate
from core.models import Process

P = Process


def segs(r):
    return [(s.pid, s.start, s.end) for s in r.segments]


def test_fcfs_with_idle_gap():
    # P1 0/3, P2 10/2: idle 3..10
    r = simulate([P("P1", 0, 3), P("P2", 10, 2)], "FCFS")
    assert segs(r) == [("P1", 0, 3), (None, 3, 10), ("P2", 10, 12)]
    assert r.metrics["avg_waiting"] == 0
    assert r.metrics["cpu_utilization"] == pytest.approx(100 * 5 / 12)


def test_fcfs_basic():
    # P1 0/24, P2 0/3, P3 0/3 -> waits 0,24,27 -> avg 17
    r = simulate([P("P1", 0, 24), P("P2", 0, 3), P("P3", 0, 3)], "FCFS")
    assert r.metrics["avg_waiting"] == 17
    assert r.metrics["avg_turnaround"] == pytest.approx((24 + 27 + 30) / 3)


PROCS = [P("P1", 0, 7), P("P2", 2, 4), P("P3", 4, 1), P("P4", 5, 4)]


def test_sjf_nonpreemptive():
    r = simulate(PROCS, "SJF")
    assert segs(r) == [("P1", 0, 7), ("P3", 7, 8), ("P2", 8, 12), ("P4", 12, 16)]
    assert r.metrics["avg_waiting"] == 4


def test_srtf_preemptive():
    r = simulate(PROCS, "SRTF")
    assert segs(r) == [("P1", 0, 2), ("P2", 2, 4), ("P3", 4, 5), ("P2", 5, 7),
                       ("P4", 7, 11), ("P1", 11, 16)]
    assert r.metrics["avg_waiting"] == 3
    assert r.metrics["avg_turnaround"] == 7


def test_priority_nonpreemptive():
    # P1 0/10 pr3, P2 0/1 pr1, P3 0/2 pr4, P4 0/1 pr5, P5 0/5 pr2
    ps = [P("P1", 0, 10, 3), P("P2", 0, 1, 1), P("P3", 0, 2, 4),
          P("P4", 0, 1, 5), P("P5", 0, 5, 2)]
    r = simulate(ps, "Priority")
    assert [s.pid for s in r.segments] == ["P2", "P5", "P1", "P3", "P4"]
    assert r.metrics["avg_waiting"] == 8.2


def test_priority_preemptive():
    ps = [P("A", 0, 5, 3), P("B", 1, 2, 1)]
    r = simulate(ps, "Priority", preemptive=True)
    assert segs(r) == [("A", 0, 1), ("B", 1, 3), ("A", 3, 7)]


def test_round_robin_textbook():
    # P1 0/24, P2 0/3, P3 0/3, q=4 -> waits 6,4,7 -> avg 17/3
    r = simulate([P("P1", 0, 24), P("P2", 0, 3), P("P3", 0, 3)], "RR", quantum=4)
    # assert segs(r)[:4] == [("P1", 0, 4), ("P2", 4, 7), ("P3", 7, 10), ("P1", 10, 14)]
    assert segs(r) == [("P1", 0, 4), ("P2", 4, 7), ("P3", 7, 10), ("P1", 10, 30)]
    assert r.metrics["avg_waiting"] == pytest.approx(17 / 3)


def test_round_robin_arrival_at_quantum_expiry():
    # B arrives at t=2 when A's quantum ends; B must queue ahead of A.
    r = simulate([P("A", 0, 4), P("B", 2, 2)], "RR", quantum=2)
    assert segs(r) == [("A", 0, 2), ("B", 2, 4), ("A", 4, 6)]


def test_response_time_and_context_switch_flag():
    r = simulate([P("A", 0, 4), P("B", 0, 2)], "RR", quantum=2)
    assert {s.pid: s.response for s in r.stats} == {"A": 0, "B": 2}
    assert [st.context_switch for st in r.steps][:2] == [False, True]


@pytest.mark.parametrize("bad", [
    [],
    [P("A", 0, 0)],
    [P("A", -1, 3)],
    [P("A", 0, 3), P("A", 1, 2)],
])
def test_invalid_input(bad):
    with pytest.raises(ValueError):
        simulate(bad, "FCFS")


def test_rr_requires_quantum():
    with pytest.raises(ValueError):
        simulate([P("A", 0, 3)], "RR")