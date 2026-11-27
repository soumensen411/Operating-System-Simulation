"""Differential tests: each algorithm vs. a deliberately naive, independent oracle.

The oracles are written for clarity, not speed (e.g. CPU scheduling advances one time unit
at a time), and share no code with the implementations under test.
"""
import itertools
import random
from collections import deque

import pytest

from algorithms.bankers.safety import all_safe_sequences, check_safety, request_resources
from algorithms.cpu_scheduling.engine import simulate as cpu
from algorithms.disk import simulate_disk
from algorithms.memory.allocation import allocate
from algorithms.memory.page_replacement import simulate_pages
from core.models import Process


# ── CPU scheduling ──────────────────────────────────────────────────
def ref_cpu(procs, algo, q=None, preemptive=False):
    """Tick-by-tick reference. Ties: arrival, then input order (the engine's documented rule)."""
    order = {p.pid: i for i, p in enumerate(procs)}
    rem = {p.pid: p.burst for p in procs}
    done, t, cur = {}, 0, None
    queue, seen, used = deque(), set(), 0
    while len(done) < len(procs):
        if algo == "RR":
            for p in sorted(procs, key=lambda p: (p.arrival, order[p.pid])):
                if p.arrival <= t and p.pid not in seen:
                    queue.append(p.pid)
                    seen.add(p.pid)
            if cur is not None and used == q:
                queue.append(cur)
                cur = None
            if cur is None:
                if not queue:
                    t += 1
                    continue
                cur, used = queue.popleft(), 0
            used += 1
        else:
            avail = [p for p in procs if p.arrival <= t and rem[p.pid] > 0]
            if not avail:
                t += 1
                continue
            rechoose = cur is None or algo == "SRTF" or (algo == "Priority" and preemptive)
            if rechoose:
                key = {"FCFS": lambda p: (p.arrival, order[p.pid]),
                       "SJF": lambda p: (rem[p.pid], p.arrival, order[p.pid]),
                       "SRTF": lambda p: (rem[p.pid], p.arrival, order[p.pid]),
                       "Priority": lambda p: (p.priority, p.arrival, order[p.pid])}[algo]
                cur = min(avail, key=key).pid
        rem[cur] -= 1
        t += 1
        if rem[cur] == 0:
            done[cur] = t
            cur = None
    return done


def random_procs(rng, n, ties=True):
    return [Process(f"P{i}", rng.randint(0, 12), rng.randint(1, 9), rng.randint(0, 4 if ties else 99))
            for i in range(n)]


CASES = [("FCFS", {}), ("SJF", {}), ("SRTF", {}), ("Priority", {}),
         ("Priority", {"preemptive": True}), ("RR", {"quantum": 1}), ("RR", {"quantum": 3}),
         ("RR", {"quantum": 5})]


@pytest.mark.parametrize("algo,kw", CASES, ids=lambda x: str(x))
def test_cpu_matches_reference(algo, kw):
    rng = random.Random(hash(algo) & 0xFFFF)
    for _ in range(400):
        procs = random_procs(rng, rng.randint(1, 7))
        res = cpu(procs, algo, **kw)
        expected = ref_cpu(procs, algo, q=kw.get("quantum"), preemptive=kw.get("preemptive", False))
        got = {s.pid: s.completion for s in res.stats}
        assert got == expected, (procs, kw)
        by = {p.pid: p for p in procs}
        for s in res.stats:
            p = by[s.pid]
            assert s.turnaround == s.completion - p.arrival
            assert s.waiting == s.turnaround - p.burst
            assert s.response >= 0 and s.response <= s.waiting


@pytest.mark.parametrize("algo,kw", CASES, ids=lambda x: str(x))
def test_cpu_gantt_invariants(algo, kw):
    rng = random.Random(5)
    for _ in range(300):
        procs = random_procs(rng, rng.randint(1, 7))
        res = cpu(procs, algo, **kw)
        segs = res.segments
        assert all(s.end > s.start for s in segs)
        assert all(a.end == b.start for a, b in zip(segs, segs[1:])), "gap or overlap in Gantt"
        for p in procs:                                   # exactly `burst` units executed
            assert sum(s.end - s.start for s in segs if s.pid == p.pid) == p.burst
            assert all(s.start >= p.arrival for s in segs if s.pid == p.pid)
        first = min(p.arrival for p in procs)
        span = segs[-1].end - first
        busy = sum(p.burst for p in procs)
        assert res.metrics["cpu_utilization"] == pytest.approx(100.0 * busy / span)


# ── Page replacement ────────────────────────────────────────────────
def ref_pages(refs, n, algo):
    frames, faults, fifo = [], 0, deque()
    last = {}
    for i, r in enumerate(refs):
        if r in frames:
            last[r] = i
            continue
        faults += 1
        if len(frames) < n:
            frames.append(r)
        else:
            if algo == "FIFO":
                victim = fifo.popleft()
            elif algo == "LRU":
                victim = min(frames, key=lambda f: last[f])
            else:   # Optimal: furthest next use, never-used-again first
                def nxt(f):
                    for j in range(i + 1, len(refs)):
                        if refs[j] == f:
                            return j
                    return float("inf")
                victim = max(frames, key=nxt)
            frames[frames.index(victim)] = r
            fifo.append(r)
            last[r] = i
            continue
        fifo.append(r)
        last[r] = i
    return faults


@pytest.mark.parametrize("algo", ["FIFO", "LRU", "Optimal"])
def test_page_replacement_matches_reference(algo):
    rng = random.Random(11)
    for _ in range(600):
        refs = [rng.randint(0, 7) for _ in range(rng.randint(1, 30))]
        n = rng.randint(1, 5)
        res = simulate_pages(refs, n, algo)
        assert res.faults == ref_pages(refs, n, algo), (refs, n)
        assert res.hits + res.faults == len(refs)
        for s in res.steps:                               # frames never exceed capacity/dup pages
            held = [f for f in s.frames if f is not None]
            assert len(held) == len(set(held)) <= n and s.page in held


def test_optimal_never_worse_than_fifo_or_lru():
    rng = random.Random(2)
    for _ in range(300):
        refs = [rng.randint(0, 9) for _ in range(rng.randint(1, 40))]
        n = rng.randint(1, 6)
        opt = simulate_pages(refs, n, "Optimal").faults
        assert opt <= simulate_pages(refs, n, "FIFO").faults
        assert opt <= simulate_pages(refs, n, "LRU").faults


# ── Contiguous memory allocation ────────────────────────────────────
def ref_alloc(holes, procs, strategy):
    layout, pos = [], 0
    for h in holes:
        layout.append([pos, h])
        pos += h
    out = {}
    for pid, size in procs:
        fits = [i for i, (_, s) in enumerate(layout) if s >= size]
        if not fits:
            out[pid] = None
            continue
        if strategy == "First Fit":
            i = fits[0]
        elif strategy == "Best Fit":
            i = min(fits, key=lambda k: (layout[k][1], k))
        else:
            i = max(fits, key=lambda k: (layout[k][1], -k))
        out[pid] = layout[i][0]
        layout[i][0] += size
        layout[i][1] -= size
    return out


@pytest.mark.parametrize("strategy", ["First Fit", "Best Fit", "Worst Fit"])
def test_allocation_matches_reference(strategy):
    rng = random.Random(21)
    for _ in range(500):
        holes = [rng.randint(1, 50) for _ in range(rng.randint(1, 7))]
        procs = [(f"P{i}", rng.randint(1, 45)) for i in range(rng.randint(1, 8))]
        assert allocate(holes, procs, strategy).allocation == ref_alloc(holes, procs, strategy)


# ── Banker's algorithm vs brute force over every ordering ───────────
def brute_safe_orders(alloc, maxm, avail):
    n, m = len(alloc), len(avail)
    need = [[maxm[i][j] - alloc[i][j] for j in range(m)] for i in range(n)]
    good = []
    for perm in itertools.permutations(range(n)):
        work, ok = list(avail), True
        for i in perm:
            if any(need[i][j] > work[j] for j in range(m)):
                ok = False
                break
            work = [work[j] + alloc[i][j] for j in range(m)]
        if ok:
            good.append(perm)
    return good


def random_state(rng):
    n, m = rng.randint(1, 5), rng.randint(1, 3)
    maxm = [[rng.randint(0, 6) for _ in range(m)] for _ in range(n)]
    alloc = [[rng.randint(0, maxm[i][j]) for j in range(m)] for i in range(n)]
    avail = [rng.randint(0, 5) for _ in range(m)]
    return alloc, maxm, avail


def test_bankers_safety_matches_brute_force():
    rng = random.Random(31)
    for _ in range(500):
        alloc, maxm, avail = random_state(rng)
        good = brute_safe_orders(alloc, maxm, avail)
        res = check_safety(alloc, maxm, avail)
        assert res.safe == bool(good), (alloc, maxm, avail)
        if res.safe:
            assert tuple(res.sequence) in good          # the sequence it reports really is safe
        assert {tuple(s) for s in all_safe_sequences(alloc, maxm, avail)} == set(good)


def test_bankers_request_matches_definition():
    rng = random.Random(41)
    for _ in range(500):
        alloc, maxm, avail = random_state(rng)
        n, m = len(alloc), len(avail)
        i = rng.randrange(n)
        req = [rng.randint(0, 3) for _ in range(m)]
        need = [maxm[i][j] - alloc[i][j] for j in range(m)]
        res = request_resources(alloc, maxm, avail, i, req)
        if any(req[j] > need[j] for j in range(m)):
            expected = "invalid"
        elif any(req[j] > avail[j] for j in range(m)):
            expected = "wait"
        else:
            a2 = [row[:] for row in alloc]
            a2[i] = [a2[i][j] + req[j] for j in range(m)]
            v2 = [avail[j] - req[j] for j in range(m)]
            expected = "granted" if brute_safe_orders(a2, maxm, v2) else "unsafe"
        assert res.stage == expected, (alloc, maxm, avail, i, req)
        if expected != "granted":
            assert res.allocation == alloc and res.available == avail   # state untouched


# ── Disk scheduling ─────────────────────────────────────────────────
def ref_disk(reqs, head, algo, direction, size):
    """Explicit path walk. Returns total seek, or None when SSTF has an equidistant tie."""
    pos, total, pending = head, 0, list(reqs)

    def go(to):
        nonlocal pos, total
        total += abs(pos - to)
        pos = to
    if algo == "FCFS":
        for r in reqs:
            go(r)
    elif algo == "SSTF":
        while pending:
            d = sorted(abs(pos - r) for r in set(pending))
            if len(d) > 1 and d[0] == d[1]:
                return None
            r = min(pending, key=lambda r: abs(pos - r))
            pending.remove(r)
            go(r)
    else:
        lo, hi = 0, size - 1
        below = sorted((r for r in reqs if r <= pos) if direction == "left" else (r for r in reqs if r < pos))
        above = sorted((r for r in reqs if r > pos) if direction == "left" else (r for r in reqs if r >= pos))
        if direction == "left":
            first, second = below[::-1], above
        else:
            first, second = above, below[::-1]
        if algo == "SCAN":
            for r in first:
                go(r)
            if second:
                go(lo if direction == "left" else hi)
                for r in second:
                    go(r)
        elif algo == "LOOK":
            for r in first:
                go(r)
            for r in second:
                go(r)
        elif algo == "C-SCAN":
            for r in first:
                go(r)
            if second:
                go(lo if direction == "left" else hi)
                go(hi if direction == "left" else lo)
                for r in (above[::-1] if direction == "left" else below):
                    go(r)
        else:   # C-LOOK
            for r in first:
                go(r)
            if second:
                for r in (above[::-1] if direction == "left" else below):
                    go(r)
    return total


@pytest.mark.parametrize("algo", ["FCFS", "SSTF", "SCAN", "C-SCAN", "LOOK", "C-LOOK"])
def test_disk_matches_reference(algo):
    rng = random.Random(51)
    compared = 0
    for _ in range(800):
        size = rng.randint(10, 60)
        reqs = [rng.randrange(size) for _ in range(rng.randint(1, 9))]
        head = rng.randrange(size)
        direction = rng.choice(["left", "right"])
        expected = ref_disk(reqs, head, algo, direction, size)
        if expected is None:
            continue
        compared += 1
        res = simulate_disk(reqs, head, algo, direction, size)
        assert res.total_seek == expected, (reqs, head, direction, size)
        assert res.total_seek == sum(res.seek_distances)
        for r in set(reqs):                               # every request is actually visited
            assert r in res.sequence
    assert compared > 400
