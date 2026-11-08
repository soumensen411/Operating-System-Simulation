"""Resource allocation graph helpers (pure Python, no Qt).

Nodes are ("P", i) and ("R", j). Edges follow the textbook convention:
  holding  R_j -> P_i  when Allocation[i][j] > 0
  claiming P_i -> R_j  when Need[i][j] > 0
"""
from __future__ import annotations

Node = tuple[str, int]
Edge = tuple[str, int, int]          # ("hold" | "claim", process, resource)


def build_edges(alloc: list[list[int]], need: list[list[int]]) -> list[Edge]:
    edges: list[Edge] = []
    for i, (a_row, n_row) in enumerate(zip(alloc, need)):
        for j, (a, n) in enumerate(zip(a_row, n_row)):
            if a > 0:
                edges.append(("hold", i, j))
            if n > 0:
                edges.append(("claim", i, j))
    return edges


def find_cycle(alloc: list[list[int]], need: list[list[int]]) -> list[Node]:
    """Return one directed cycle as a node list (first node not repeated), or []."""
    adj: dict[Node, list[Node]] = {}
    for kind, i, j in build_edges(alloc, need):
        src, dst = (("R", j), ("P", i)) if kind == "hold" else (("P", i), ("R", j))
        adj.setdefault(src, []).append(dst)

    WHITE, GREY, BLACK = 0, 1, 2
    colour: dict[Node, int] = {}
    stack: list[Node] = []

    def dfs(u: Node) -> list[Node]:
        colour[u] = GREY
        stack.append(u)
        for v in adj.get(u, ()):
            c = colour.get(v, WHITE)
            if c == GREY:
                return stack[stack.index(v):]
            if c == WHITE:
                found = dfs(v)
                if found:
                    return found
        stack.pop()
        colour[u] = BLACK
        return []

    for node in sorted(adj):
        if colour.get(node, WHITE) == WHITE:
            found = dfs(node)
            if found:
                return found
    return []


def cycle_edges(cycle: list[Node]) -> set[Edge]:
    """Edges that make up the cycle, in the same ("hold"|"claim", i, j) form."""
    out: set[Edge] = set()
    for a, b in zip(cycle, cycle[1:] + cycle[:1]):
        if a[0] == "R" and b[0] == "P":
            out.add(("hold", b[1], a[1]))
        elif a[0] == "P" and b[0] == "R":
            out.add(("claim", a[1], b[1]))
    return out
