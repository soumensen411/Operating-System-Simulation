from algorithms.bankers.rag import build_edges, cycle_edges, find_cycle


def test_two_by_two_cycle():
    alloc, need = [[1, 0], [0, 1]], [[0, 1], [1, 0]]
    cyc = find_cycle(alloc, need)
    assert len(cyc) == 4
    assert cycle_edges(cyc) == {("hold", 0, 0), ("claim", 0, 1), ("hold", 1, 1), ("claim", 1, 0)}


def test_no_cycle_when_one_process_is_not_waiting():
    alloc, need = [[1, 0], [0, 1]], [[0, 1], [0, 0]]       # P2 needs nothing more
    assert find_cycle(alloc, need) == []


def test_three_process_cycle_found_among_other_edges():
    alloc = [[1, 0, 0], [0, 1, 0], [0, 0, 1], [0, 0, 0]]
    need = [[0, 1, 0], [0, 0, 1], [1, 0, 0], [1, 0, 0]]     # P3 waits on R1 but holds nothing
    cyc = find_cycle(alloc, need)
    assert {n for n in cyc if n[0] == "P"} == {("P", 0), ("P", 1), ("P", 2)}


def test_build_edges_counts():
    assert len(build_edges([[1, 0], [0, 1]], [[0, 1], [1, 0]])) == 4
