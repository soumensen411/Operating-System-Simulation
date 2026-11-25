# Audit report

Scope: algorithms, playback, UI wiring, tests. Everything below was executed unless listed under "Not verified".

## Results
- `pytest`: 249 passed, three consecutive runs, exit 0 (baseline: 186 passed, 1 file uncollectable, random exit-time segfault).
- `python -m compileall`: OK. `ruff`: 112 -> 69 findings (E501 line length dominates; none introduced by this work).
- Headless smoke harness: ~200 clicks across all 12 pages at 900x650 / 1200x800 / 1600x950, including garbage input: 0 uncaught exceptions; CSV export wrote a valid file.
- New tests were run against the original code: 20 fail there (one group per bug below), 24 known-answer tests pass on both.

## Algorithm verification (hand-computed expected values)
| Area | Checked | Result |
|---|---|---|
| CPU | FCFS 17/27, RR q=4 5.67, SJF 7.75, SRTF 6.5, idle gaps | correct; utilization bug fixed |
| Banker's | safe sequence <P1,P3,P4,P0,P2>, grant / wait / unsafe / invalid requests, need matrix | correct |
| Memory | First/Best/Worst Fit placements, paging fragmentation + mapping, segment limit fault, FIFO/LRU/OPT = 15/12/9, Belady 9->10 | correct |
| Disk | FCFS 640, SSTF 236, SCAN 331, C-SCAN 382, LOOK 299, C-LOOK 322 | correct; head-equal and range bugs fixed |
| Sync | semaphore, producer-consumer, readers-writers, Peterson | 4 bugs fixed (scripted sequences, not real threads) |
| File system | contiguous/linked/indexed, tree | 2 bugs fixed |
| Security | umask, symbolic mode, POSIX class precedence, entropy | 1 bug fixed |

Conventions worth knowing (not bugs): SCAN/C-SCAN only travel to the disk edge when requests remain on the other side; C-SCAN counts the return jump in seek distance; the Banker's resource-allocation graph uses claim (Need) edges, so a cycle there is a warning, not proof of deadlock.

## Bugs fixed
1. `services/system_monitor.py`: unconditional `import winreg` stopped the whole app importing off Windows.
2. `algorithms/cpu_scheduling/engine.py`: CPU utilization 0% when the first arrival was after t=0 (idle subtracted twice).
3. `algorithms/disk/{scan,look,cscan,clook}.py` + new `common.py`: a request at the head position was served last when moving left (SCAN total 100 instead of 20).
4. `algorithms/disk/__init__.py`: out-of-range tracks, head, disk size, direction were accepted.
5. `algorithms/synchronization/readers_writers.py`: readers ran during an active writer; chained waiting writers never finished.
6. `producer_consumer.py`: blocked producers/consumers were dropped instead of resuming when the counterpart freed a slot/item.
7. `critical_section.py`: double-enter was reported as a mutual-exclusion violation; exit without enter silently accepted. Now raise `ValueError`.
8. `semaphore.py`: a blocked process could issue another operation.
9. `algorithms/filesystem/directory.py`: crash when a name was both file and directory.
10. `algorithms/filesystem/allocation.py`: full disk reported as "external fragmentation".
11. `algorithms/security/authentication.py`: `OverflowError` for passwords beyond ~1024 bits of entropy.
12. `ui/pages/disk_scheduling.py`, `synchronization.py`: playback controls never enabled (transport total never set).
13. `ui/components/spin_field.py`: 14px button padding clipped the - / + glyphs in every spin field.
14. `database/database.py` + `tests/conftest.py`: tests wrote to the real history DB; now isolated via `OSSIM_DB_PATH`.
15. `tests/conftest.py`: widgets outliving QApplication caused a random SIGSEGV/abort at pytest exit (~50% of runs).
16. `services/playback_controller.py`: `set_speed` hardened against 0 (UI slider could not reach it).

Also: Sync and Disk pages moved onto `PageShell` and the shared helpers; the disk head's maximum now follows the disk size. 22 other files changed only by import ordering (`ruff --fix`).

## Not verified / not done
- Light theme: not implemented (colors are module constants baked into stylesheets and painted widgets; needs a per-page refactor).
- Performance (memory, CPU, UI-thread blocking): not measured.
- Visual review covered Dashboard, CPU, Sync, Disk; Memory, Bankers screenshots captured but not reviewed; File System, Security, Comparison, Task Manager, Settings, About not reviewed visually.
- Task Manager process list and several counts are simulated (random jitter) and not labelled as such in the UI.
- Playback on Windows (fonts, DPI) untested: this environment has no Segoe UI.
- Leftovers: one-line stub files (`core/validation.py`, `core/exceptions.py`, `services/simulation_service.py`, `algorithms/bankers/request.py`, two visualization stubs), unused `database/schema.sql` (different table than the code), two entry points (`main.py` applies the theme, `app/application.py` does not).
- Semaphore/Peterson now reject impossible sequences with an error message; this is a behavior change.

## Provisional score (strict)
| Criterion | /max |
|---|---:|
| UI/UX | 12/20 |
| Algorithm correctness | 22/25 |
| Simulation and visualization | 11/15 |
| Functional completeness | 9/15 |
| Code quality | 6/10 |
| Performance and stability | 4/10 |
| Documentation and usability | 2/5 |
| **Total** | **66/100 (D+)** |

## Running
    pip install -r requirements-dev.txt
    python main.py
    QT_QPA_PLATFORM=offscreen python -m pytest   # omit the variable on a desktop
