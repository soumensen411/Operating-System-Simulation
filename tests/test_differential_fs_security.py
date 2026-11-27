"""Model-based tests for the file system and protection modules."""
import random

import pytest

from algorithms.filesystem.allocation import INDEX_CAPACITY, simulate_fs
from algorithms.security.access_matrix import run_requests
from algorithms.security.permissions import apply_umask, check_access


# ── File system ─────────────────────────────────────────────────────
def random_ops(rng, n):
    names = ["a", "b", "c", "d", "e"]
    ops = []
    for _ in range(n):
        k = rng.choice(["create", "create", "delete", "read"])
        ops.append((k, rng.choice(names), rng.randint(1, 9) if k == "create" else 0))
    return ops


@pytest.mark.parametrize("method", ["Contiguous", "Linked", "Indexed"])
def test_filesystem_matches_model(method):
    rng = random.Random(61)
    for _ in range(300):
        total = rng.randint(8, 40)
        ops = random_ops(rng, rng.randint(1, 14))
        res = simulate_fs(method, total, ops)
        live: dict[str, set[int]] = {}                    # model: name -> every block it holds
        used = set()
        for step, (kind, name, size) in zip(res.steps, ops):
            free = [b for b in range(total) if b not in used]
            if kind == "create":
                n_idx = -(-size // INDEX_CAPACITY) if method == "Indexed" else 0
                if name in live:
                    expect = False
                elif method == "Contiguous":
                    run = next((s for s in range(total - size + 1)
                                if all(b not in used for b in range(s, s + size))), None)
                    expect = run is not None
                else:
                    expect = size + n_idx <= len(free)
                assert step.ok == expect, (method, total, ops, step.op, step.note)
                if expect:
                    info = next(f for f in step.files if f.name == name)
                    assert len(info.blocks) == size and len(info.index_blocks) == n_idx
                    if method == "Contiguous":
                        assert list(info.blocks) == list(range(run, run + size))   # first fit
                    taken = set(info.blocks) | set(info.index_blocks)
                    assert not taken & used and len(taken) == size + n_idx
                    used |= taken
                    live[name] = taken
            elif kind == "delete":
                assert step.ok == (name in live)
                if name in live:
                    used -= live.pop(name)                        # data and index blocks
            else:
                assert step.ok == (name in live)
            # global invariants after every step
            owned = [b for b, o in enumerate(step.owners) if o is not None]
            assert set(owned) == used and {f.name for f in step.files} == set(live)
            for f in step.files:
                assert all(step.owners[b] == f.name for b in f.blocks + f.index_blocks)


# ── Access matrix ───────────────────────────────────────────────────
def test_access_matrix_matches_model():
    rng = random.Random(71)
    doms, objs = ["D1", "D2", "D3"], ["F1", "F2"]
    for _ in range(500):
        matrix = {(d, o): frozenset(rng.sample("rwxo", rng.randint(0, 3))) for d in doms for o in objs}
        reqs = []
        for _ in range(rng.randint(1, 12)):
            kind = rng.choice(["check", "grant", "revoke"])
            d, o, r = rng.choice(doms), rng.choice(objs), rng.choice("rwx")
            reqs.append((d, "check", r, o) if kind == "check" else (d, kind, r, o, rng.choice(doms)))
        res = run_requests(doms, objs, dict(matrix), reqs)
        model = dict(matrix)
        for step, req in zip(res.steps, reqs):
            d, kind, r, o = req[0], req[1], req[2], req[3]
            if kind == "check":
                assert step.granted == (r in model[(d, o)])
            elif "o" in model[(d, o)]:
                t = req[4]
                model[(t, o)] = model[(t, o)] | {r} if kind == "grant" else model[(t, o)] - {r}
                assert step.granted
            else:
                assert not step.granted
            shown = {(doms[i], objs[j]): frozenset(c.replace("-", "")) & set("rwxo")
                     for i, row in enumerate(step.matrix) for j, c in enumerate(row)}
            assert shown == {k: frozenset(v) for k, v in model.items()}


# ── POSIX ───────────────────────────────────────────────────────────
def test_posix_check_access_matches_model():
    rng = random.Random(81)
    for _ in range(3000):
        mode = rng.randrange(0o1000)
        owner, group = rng.randint(0, 3), rng.randint(10, 12)
        uid = rng.randint(0, 3)
        gids = rng.sample([10, 11, 12, 13], rng.randint(0, 3))
        right = rng.choice("rwx")
        bit = {"r": 4, "w": 2, "x": 1}[right]
        if uid == 0:
            expect = True if right != "x" else bool(mode & 0o111)
        elif uid == owner:
            expect = bool((mode >> 6) & bit)
        elif group in gids:
            expect = bool((mode >> 3) & bit)
        else:
            expect = bool(mode & bit)
        assert check_access(mode, owner, group, uid, gids, right)[0] == expect


def test_umask_is_base_and_not_mask():
    for base in (0o666, 0o777, 0o640):
        for mask in range(0o1000):
            assert apply_umask(base, mask) == base & ~mask & 0o777
