# Phase 2 - Progress Update

**Project:** SOC Lateral Movement & Attack Scope Analyzer
**Team:** Yusuf Yasser Said (22100809), Youssef Ahmed Saed (23101508)

## Status

A working version is finished in basic Python. All three examples from the
Phase 1 proposal give exactly the expected results.

| Phase 2 requirement | Where it is done | Status |
|---|---|---|
| Starting state, actions, goal | Start = compromised device; action = move along a connection (cost = edge weight); goal = target device (`search.py`) | Done |
| Use the selected AI approach | UCS for lowest-cost path, BFS for attack scope and comparison (`search.py`) | Done |
| Handle wrong inputs | Name normalising, unknown/empty names, start = target, bad network files (`network.py`, `main.py`) | Done |
| Handle repeated states | Visited set (BFS), explored set + stale queue entries skipped (UCS) | Done |
| Handle no solution | "No path found" message, no crash (PC-01 -> PC-05) | Done |
| Show clear results | Path, hops, total cost, states checked, runtime | Done |
| Test 3 normal + 1 difficult/invalid case | 16 tests in `tests.py` (record below) | Done |

## What was built

1. `network.py` - the network as a dictionary graph (11 devices, 12 connections),
   validation of device names and costs, loading networks from text files.
2. `search.py` - `bfs_reachable`, `bfs_path`, `ucs_path`. Each search returns the
   path, cost, number of hops, states checked and runtime.
3. `main.py` - console menu and a `--demo` mode.
4. `tests.py` - automatic test record.
5. Extra (started early for Phase 3): `compare.py` and the Tkinter GUI `gui.py`.

## Short test record (Phase 2 required cases)

| # | Case | Input | Expected | Result |
|---|---|---|---|---|
| 1 | Normal - direct connection | PC-01 -> PC-02 | Direct path, cost 3 | PC-01 -> PC-02, cost 3 - PASS |
| 2 | Normal - multiple paths | PC-01 -> DC-01 | BFS: via PC-02 (cost 9); UCS: via PC-03, PC-04 (cost 6) | Exactly as expected - PASS |
| 3 | Normal - attack scope | Start PC-01 | 8 devices reachable, PC-05/PC-06 not | 8 reachable, critical: DB-01, DC-01, FS-01 - PASS |
| 4 | Difficult - no path | PC-01 -> PC-05 | "No path found" | No path found, 9 states checked - PASS |
| 5 | Invalid - unknown device | `SERVER-99` | Error message, no crash | "Unknown target device ... Available: ..." - PASS |

Full record of all 16 tests: `results/test_results.md` (run `python tests.py`).

## Next steps (Phase 3)

* Compare BFS and UCS on more scenarios, including a 200-device network.
* Finish the GUI (bonus) and write the final report.
