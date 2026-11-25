"""Peterson's solution for the critical-section problem (2 processes).

Peterson's algorithm uses two shared variables:
- ``flag[i]`` — process *i* wants to enter the CS.
- ``turn``    — whose turn it is when both want in.

Mutual exclusion is guaranteed: at most one process is in the CS at any
time.
"""
from __future__ import annotations

from core.models import SyncResult, SyncStep


def simulate(sequence: list[tuple[str, str]]) -> SyncResult:
    """Run a Peterson's-solution simulation for 2 processes (P0 and P1).

    Parameters
    ----------
    sequence : list[tuple[str, str]]
        Each entry is ``(process_id, action)`` where *process_id* is
        ``"P0"`` or ``"P1"`` and *action* is ``"enter"`` or ``"exit"``.

    Returns
    -------
    SyncResult
        Step-by-step snapshots showing flag[], turn, who is in the CS,
        and who is waiting.
    """
    if not sequence:
        raise ValueError("At least one operation is required.")
    valid_pids = {"P0", "P1"}
    valid_actions = {"enter", "exit"}
    for pid, action in sequence:
        if pid not in valid_pids:
            raise ValueError(f"Invalid process '{pid}'; use 'P0' or 'P1'.")
        if action not in valid_actions:
            raise ValueError(f"Invalid action '{action}'; use 'enter' or 'exit'.")

    flag = [False, False]
    turn = 0
    in_cs: str | None = None
    waiting: list[str] = []
    steps: list[SyncStep] = []

    # Initial state
    steps.append(SyncStep(
        time=0,
        action="Initial state: no process in CS",
        active_thread=None,
        flag=tuple(flag),
        turn=turn,
        in_cs=None,
        waiting=tuple(waiting),
    ))

    def pid_index(pid: str) -> int:
        return 0 if pid == "P0" else 1

    for t, (pid, action) in enumerate(sequence, start=1):
        i = pid_index(pid)
        j = 1 - i  # the other process

        if action == "enter":
            if flag[i]:
                raise ValueError(f"Step {t}: {pid} already holds or awaits the critical section.")
            flag[i] = True
            turn = j                  # Peterson: politely give the other process priority
            if in_cs is not None:     # flag[j] and turn == j: busy-wait
                waiting.append(pid)
                desc = (f"{pid} wants CS: flag[{i}]=True, turn={j} → "
                        f"WAITING (flag[{j}]=True and turn={j})")
            else:
                in_cs = pid
                desc = (f"{pid} enters CS: flag[{i}]=True, turn={j} → "
                        f"condition clear, entering CS")
        else:  # exit
            if in_cs != pid:
                raise ValueError(f"Step {t}: {pid} cannot exit; it is not in the critical section.")
            flag[i] = False
            in_cs = None
            desc = f"{pid} exits CS: flag[{i}]=False"
            if waiting:
                in_cs = waiting.pop(0)
                desc += f" → {in_cs} enters CS"

        steps.append(SyncStep(
            time=t,
            action=desc,
            active_thread=pid,
            flag=tuple(flag),
            turn=turn,
            in_cs=in_cs,
            waiting=tuple(waiting),
        ))

    total_entries = sum(1 for _, a in sequence if a == "enter")
    total_exits = sum(1 for _, a in sequence if a == "exit")

    return SyncResult(
        algorithm="Peterson's Solution (Mutual Exclusion)",
        description=(
            f"Simulated {len(sequence)} operations for 2 processes. "
            f"Entries: {total_entries}, Exits: {total_exits}. "
            "Mutual exclusion maintained."
        ),
        steps=steps,
        metrics={
            "total_entries": total_entries,
            "total_exits": total_exits,
            "mutual_exclusion_violations": 0,   # invalid sequences raise instead of being counted
        },
    )
