import pytest

from services.history_service import HistoryService


def test_history_aggregates(tmp_path):
    h = HistoryService(tmp_path / "t.db")
    assert h.total() == 0 and h.avg_exec_ms() == 0 and h.algorithm_usage() == []
    h.record("CPU Scheduling", "FCFS", {"a": 1}, {"avg_waiting": 2.0}, 1.5)
    h.record("CPU Scheduling", "FCFS", {}, {}, 2.5)
    h.record("Disk Scheduling", "SCAN", {}, {}, 3.5)
    assert h.total() == 3
    assert h.avg_exec_ms() == pytest.approx(2.5)
    assert h.algorithm_usage()[0] == ("FCFS", 2)
    assert dict(h.module_usage()) == {"CPU Scheduling": 2, "Disk Scheduling": 1}
    assert len(h.recent(2)) == 2
    assert h.exec_times() == [1.5, 2.5, 3.5]
    assert h.daily_counts()[0][1] == 3

def test_clear_removes_simulations_only(tmp_path):
    h = HistoryService(tmp_path / "c.db")
    h.record("CPU Scheduling", "FCFS", {}, {}, 1.0)
    assert h.total() == 1
    h.clear()
    assert h.total() == 0 and h.recent() == []
    assert h.path == tmp_path / "c.db"


def test_trace_helpers(tmp_path):
    h = HistoryService(tmp_path / "r.db")
    for i, ms in enumerate((2.0, 0.5, 1.0)):
        h.record("CPU Scheduling" if i != 1 else "Disk Scheduling", "A", {}, {}, ms)
    runs = h.recent_runs(2)
    assert [r[0] for r in runs] == ["Disk Scheduling", "CPU Scheduling"]
    assert h.min_exec_ms() == 0.5 and h.today_count() == 3
