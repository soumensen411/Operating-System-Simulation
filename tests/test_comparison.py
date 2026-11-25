import csv

from core.models import Process
from services.comparison_service import compare_cpu, compare_disk, compare_pages
from services.export_service import export_comparison

PROCS = [Process("P1", 0, 7, 2), Process("P2", 2, 4, 1), Process("P3", 4, 1, 3),
         Process("P4", 5, 4, 2)]


def test_cpu_comparison_ranks_srtf_best_for_waiting():
    c = compare_cpu(PROCS, quantum=2)
    assert [n for n, _ in c.rows] == ["FCFS", "SJF", "SRTF", "Priority", "Priority (P)", "RR"]
    assert c.best("avg_waiting") == {"SRTF"}


def test_page_comparison_optimal_never_loses():
    c = compare_pages([7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2], 3)
    assert c.best("faults") == {"Optimal"}
    assert dict(c.rows)["Optimal"]["faults"] == 7


def test_disk_comparison_matches_textbook():
    c = compare_disk([98, 183, 37, 122, 14, 124, 65, 67], 53, 200)
    totals = {n: v["total_seek"] for n, v in c.rows}
    assert totals["SSTF"] == 236 and totals["C-LOOK"] == 322 and totals["C-SCAN"] == 382
    assert c.best("total_seek") == {"SSTF"}


def test_csv_export(tmp_path):
    c = compare_disk([10, 20], 5, 50)
    path = export_comparison(tmp_path / "out.csv", c)
    rows = list(csv.reader(path.open()))
    assert rows[0] == ["Algorithm", "Total seek", "Avg seek per move"]
    assert len(rows) == 1 + len(c.rows)
