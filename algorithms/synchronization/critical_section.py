"""Peterson's solution for the critical-section problem (2 processes).

Peterson's algorithm uses two shared variables:
- ``flag[i]`` — process *i* wants to enter the CS.
- ``turn``    — whose turn it is when both want in.

Mutual exclusion is guaranteed: at most one process is in the CS at any
time.
"""
from __future__ import annotations
from core.models import SyncStep, SyncResult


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
    mutual_exclusion_violations = 0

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
            # Peterson's entry protocol
            flag[i] = True
            turn = j  # give priority to the other process

            if flag[j] and turn == j:
                # The other process also wants in and it's their turn → wait
                if in_cs is not None:
                    # Other process is in CS — this one must wait
                    waiting.append(pid)
                    desc = (
                        f"{pid} wants CS: flag[{i}]=True, turn={j} → "
                        f"WAITING (flag[{j}]=True and turn={j})"
                    )
                else:
                    # Other process signaled intent but isn't in CS
                    # (e.g., it's also waiting) — we let this process in
                    in_cs = pid
                    desc = (
                        f"{pid} enters CS: flag[{i}]=True, turn={j} → "
                        f"condition not blocking (other not in CS)"
                    )
            else:
                # Condition (flag[j] && turn == j) is false → enter CS
                if in_cs is not None:
                    # Violation of mutual exclusion — shouldn't happen with
                    # correct usage, but we track it.
                    mutual_exclusion_violations += 1
                    waiting.append(pid)
                    desc = (
                        f"{pid} wants CS but {in_cs} is in CS → WAITING "
                        f"(mutual exclusion enforced)"
                    )
                else:
                    in_cs = pid
                    desc = (
                        f"{pid} enters CS: flag[{i}]=True, turn={j} → "
                        f"condition clear, entering CS"
                    )
        else:  # exit
            if in_cs == pid:
                flag[i] = False
                in_cs = None
                desc = f"{pid} exits CS: flag[{i}]=False"

                # Check if any waiting process can now enter
                if waiting:
                    next_pid = waiting.pop(0)
                    ni = pid_index(next_pid)
                    in_cs = next_pid
                    desc += f" → {next_pid} enters CS"
            else:
                # Process tries to exit but isn't in CS — possibly it was
                # waiting and wants to cancel, or a usage error.
                if pid in waiting:
                    waiting.remove(pid)
                flag[i] = False
                desc = f"{pid} exits (was not in CS): flag[{i}]=False"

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
            f"Mutual exclusion {'maintained' if mutual_exclusion_violations == 0 else 'VIOLATED'}."
        ),
        steps=steps,
        metrics={
            "total_entries": total_entries,
            "total_exits": total_exits,
            "mutual_exclusion_violations": mutual_exclusion_violations,
        },
    )
