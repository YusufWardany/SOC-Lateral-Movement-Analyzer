# Test Results - SOC Lateral Movement Analyzer

Passed **16 / 16** tests.

| ID | Category | Test | Expected | Actual | Result |
|---|---|---|---|---|---|
| T1 | Normal | Direct connection PC-01 -> PC-02 | PC-01 -> PC-02, cost 3 | PC-01 -> PC-02, cost 3 | PASS |
| T2 | Normal | Multiple paths PC-01 -> DC-01 (BFS) | PC-01 -> PC-02 -> DC-01, cost 9 | PC-01 -> PC-02 -> DC-01, cost 9 | PASS |
| T3 | Normal | Multiple paths PC-01 -> DC-01 (UCS) | PC-01 -> PC-03 -> PC-04 -> DC-01, cost 6 | PC-01 -> PC-03 -> PC-04 -> DC-01, cost 6 | PASS |
| T4 | Normal | Attack scope from PC-01 | 8 reachable, PC-05/PC-06 not reachable | 8 reachable, PC-05 in scope: False | PASS |
| T5 | Normal | Network loaded from file PC-10 -> DC-02 (UCS) | cost 11 | PC-10 -> PC-11 -> PC-13 -> FS-02 -> DC-02, cost 11 | PASS |
| T6 | Difficult | No path PC-01 -> PC-05 (separate segment) | No path found (no crash) | No path found, states checked 9 | PASS |
| T7 | Difficult | Repeated states in a network with loops | search ends, repeated states skipped | skipped 3, checked 5 | PASS |
| T8 | Difficult | UCS optimal for ALL 110 device pairs | UCS cost = brute-force minimum | all pairs match | PASS |
| T9 | Difficult | Large network (200 devices) PC-001 -> DC-01 | both find a path, UCS cost <= BFS cost | BFS cost 20 / UCS cost 13 (56 states) | PASS |
| T10 | Difficult | Start equals target | path of length 0 | PC-01, length 0 | PASS |
| T11 | Invalid | Unknown device name 'SERVER-99' | clear error message | Unknown target device: 'SERVER-99'. Available... | PASS |
| T12 | Invalid | Empty input | error: please enter a name | Please enter a start device name. | PASS |
| T13 | Invalid | Lower case / missing dash 'pc01' | accepted as PC-01 | PC-01 | PASS |
| T14 | Invalid | Network file with negative cost | load rejected with line number | Line 3: Cost must be greater than 0 (PC-02 - DC-01). | PASS |
| T15 | Invalid | Network file that does not exist | error, program keeps running | Cannot open file: /home/claude/LMP_SOC/networks/missing.txt | PASS |
| T16 | Invalid | Self-connection and non-numeric cost | both rejected | rejected / rejected | PASS |
