import pytest

from algorithms.filesystem import METHODS, build_tree, parse_ops, simulate_fs

OPS = "create /a 3; create /b 4; create /c 2; delete /b; create /d 5; read /d"


def test_parse_ops_validates():
    assert parse_ops("create a 2\nread a") == [("create", "a", 2), ("read", "a", 0)]
    for bad in ("", "make a 2", "create a", "create a x", "delete", "read a b"):
        with pytest.raises(ValueError):
            parse_ops(bad)


def test_contiguous_hits_external_fragmentation():
    res = simulate_fs("Contiguous", 8, parse_ops("create a 3; create b 3; delete a; create c 4"))
    assert not res.steps[-1].ok
    assert "external fragmentation" in res.steps[-1].note
    assert res.metrics["failed_ops"] == 1


def test_linked_uses_scattered_blocks():
    res = simulate_fs("Linked", 8, parse_ops("create a 3; create b 3; delete a; create c 4"))
    assert res.steps[-1].ok
    assert res.steps[-1].files[-1].extents == 2


def test_indexed_costs_index_blocks():
    res = simulate_fs("Indexed", 16, parse_ops("create a 5"))
    info = res.steps[-1].files[0]
    assert len(info.index_blocks) == 2 and len(info.blocks) == 5
    assert res.metrics["overhead_blocks"] == 2


@pytest.mark.parametrize("method", METHODS)
def test_delete_frees_everything(method):
    res = simulate_fs(method, 16, parse_ops("create a 5; delete a"))
    assert all(o is None for o in res.steps[-1].owners)
    assert res.metrics["free_blocks"] == 16


@pytest.mark.parametrize("method", METHODS)
def test_errors_do_not_change_the_disk(method):
    res = simulate_fs(method, 16, parse_ops("create a 2; create a 2; delete z; read z"))
    assert [s.ok for s in res.steps] == [True, False, False, False]
    assert res.steps[0].owners == res.steps[-1].owners


def test_disk_size_bounds():
    with pytest.raises(ValueError):
        simulate_fs("Linked", 2, parse_ops("create a 1"))


def test_tree_nests_paths():
    rows = build_tree(["/home/ann/a.txt", "notes.txt"])
    assert (3, "a.txt", False) in rows and (1, "notes.txt", False) in rows
